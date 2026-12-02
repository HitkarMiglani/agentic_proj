import asyncio
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import numpy as np
import structlog
from numpy.typing import NDArray
from sqlalchemy import func, select
from starlette.concurrency import run_in_threadpool

from apps.api import orm
from apps.api.deps import Ctx
from apps.api.llm import RewriteRequest
from apps.api.profile import Profile, load_profile
from apps.api.renderer import RenderOutput
from apps.api.repositories import ScopedRepo
from apps.api.snapshot import build_snapshot, coverage_section, recoverable
from engine.errors import InvalidFact, LLMUnavailable, NotFound
from engine.jd import resolve_requirement_skills
from engine.layout import RenderResult, fit_to_page
from engine.models import Fact, ParsedJD
from engine.params import Params
from engine.pipeline import Scores, build_solver, score_facts
from engine.selection import (
    coverage_report,
    line_budget,
    line_cost,
    ordered_skills,
    skills_line_count,
    top_k_items,
    top_k_line_count,
)
from engine.validators import choose_bullet, failed_validators

log = structlog.get_logger()
IntArray = NDArray[np.int64]


@contextmanager
def phase(name: str, **counts: int) -> Iterator[None]:
    """One log event per pipeline phase: name, duration and counts only, never content."""
    started = time.perf_counter()
    yield
    log.info("phase", phase=name, ms=round((time.perf_counter() - started) * 1000, 1), **counts)


def _capitalize(text: str) -> str:
    return text[:1].upper() + text[1:]


def _signal(scores: Scores, j: int, k: int, beta: float) -> str:
    if scores.tag[j, k] >= 1.0:
        return "tag"
    return (
        "keyword" if beta * scores.bm25[j, k] >= (1 - beta) * scores.calibrated[j, k] else "meaning"
    )


@dataclass(frozen=True)
class RewriteOutcome:
    text: str
    source: str  # "rewritten" or "original"
    first_try_valid: bool


def _rewrite_request(
    profile: Profile, jd: ParsedJD, scores: Scores, params: Params, j: int, lines: int
) -> RewriteRequest:
    preferred = tuple(
        dict.fromkeys(
            s for k, r in enumerate(jd.requirements) if scores.covers[j, k] for s in r.skills
        )
    )
    return RewriteRequest(
        profile.facts[j].text,
        lines * params.chars_per_line,
        preferred,
        params.rewrite_candidates,
        params.rewrite_temperature,
    )


def _choose_rewrite(
    ctx: Ctx,
    profile: Profile,
    j: int,
    lines: int,
    request: RewriteRequest,
    raw_candidates: Sequence[str],
) -> RewriteOutcome:
    services = ctx.services
    params = services.params
    fact: Fact = profile.facts[j]
    fallback = _capitalize(fact.text)
    candidates = [c.strip() for c in raw_candidates][: params.rewrite_candidates]
    tagged = {profile.slug_of_id[i] for i in fact.skill_ids}
    passing = [
        not failed_validators(
            c,
            fact_text=fact.text,
            fact_verb=fact.verb,
            tagged_slugs=tagged,
            lines=lines,
            taxonomy=services.taxonomy,
            params=params,
        )
        for c in candidates
    ]
    text = choose_bullet(candidates, passing, request.preferred_terms, fallback)
    return RewriteOutcome(text, "original" if text == fallback else "rewritten", any(passing))


def _bullet_record(
    ctx: Ctx,
    profile: Profile,
    jd: ParsedJD,
    scores: Scores,
    j: int,
    outcome: RewriteOutcome,
    lines: int,
) -> dict[str, Any]:
    params = ctx.services.params
    fact = profile.facts[j]
    failed = failed_validators(
        outcome.text,
        fact_text=fact.text,
        fact_verb=fact.verb,
        tagged_slugs={profile.slug_of_id[i] for i in fact.skill_ids},
        lines=lines,
        taxonomy=ctx.services.taxonomy,
        params=params,
    )
    best = int(np.argmax(scores.fused[j]))
    return {
        "text": outcome.text,
        "original": _capitalize(fact.text),
        "source": outcome.source,
        "validators": {v: v not in failed for v in ("V1", "V2", "V3", "V4")},
        "covers": [
            {"requirement": jd.requirements[k].text, "signal": _signal(scores, j, k, params.beta)}
            for k in range(len(jd.requirements))
            if scores.covers[j, k]
        ],
        "closest_requirement": {
            "requirement": jd.requirements[best].text,
            "signal": _signal(scores, j, best, params.beta),
        },
    }


def _resolve_jd(ctx: Ctx, job: orm.Job, profile: Profile) -> ParsedJD:
    jd = ParsedJD.model_validate({k: v for k, v in job.parsed.items() if k != "weights"})
    return resolve_requirement_skills(
        jd,
        ctx.services.taxonomy.alias_to_slug,
        profile.id_by_slug,
        ctx.services.params.alias_fuzzy_ratio,
    )


async def generate_resume(ctx: Ctx, job_id: int, pins: set[int], excludes: set[int]) -> orm.Resume:
    services = ctx.services
    params = services.params
    job = await run_in_threadpool(lambda: _get_job(ctx, job_id))
    with phase("load"):
        profile = await run_in_threadpool(load_profile, ctx)
    if not profile.facts:
        raise InvalidFact("Add at least one fact before generating a resume")
    index_of = {f.id: i for i, f in enumerate(profile.facts)}
    unknown = (pins | excludes) - set(index_of)
    if unknown:
        raise NotFound(f"facts {sorted(unknown)} not found")
    jd = _resolve_jd(ctx, job, profile)

    with phase("score", facts=len(profile.facts), requirements=len(jd.requirements)):
        requirement_vectors = await run_in_threadpool(
            services.embedder.embed, [" ".join((r.text, *r.skills)) for r in jd.requirements]
        )
        scores = score_facts(
            profile.facts, profile.fact_embeddings, jd, requirement_vectors, params
        )

    with phase("skills_topk"):
        skill_lines = ordered_skills(
            profile.candidate_slugs,
            jd.requirements,
            scores.weights,
            jd.family,
            services.taxonomy,
            profile.slug_of_id,
        )
        item_facts = tuple(
            Fact(id=i.id, group_id=0, verb="", text=i.text, tools=(), skill_ids=frozenset())
            for i in profile.items
        )
        item_relevance = (
            score_facts(
                item_facts, profile.item_embeddings, jd, requirement_vectors, params
            ).relevance
            if item_facts
            else np.zeros(0)
        )
        k_by_section = {
            "publication": params.topk_publications,
            "certificate": params.topk_certificates,
            "achievement": params.topk_achievements,
        }
        top_items = {
            section: top_k_items(profile.items, item_relevance, section, k, params.topk_min_score)
            for section, k in k_by_section.items()
        }
        chosen_items = [i for items in top_items.values() for i in items]
        static_lines = (
            params.header_lines
            + 2 * params.section_heading_lines
            + (
                params.section_heading_lines + len(profile.education) * params.education_lines_each
                if profile.education
                else 0
            )
        )
        budget = line_budget(
            params.lines_per_page,
            static_lines,
            skills_line_count(skill_lines, params),
            top_k_line_count(chosen_items, params),
        )

    costs: IntArray = np.array(
        [line_cost(len(f.text), len(f.text), params) for f in profile.facts], dtype=np.int64
    )
    solve = build_solver(
        profile.facts,
        profile.fact_embeddings,
        jd,
        scores,
        frozenset(index_of[p] for p in pins),
        frozenset(index_of[e] for e in excludes),
        params,
    )
    with phase("ilp", budget=budget):
        first_selection = await run_in_threadpool(solve, costs, budget)

    with phase("rewrite", bullets=len(first_selection)):
        requests = [
            _rewrite_request(profile, jd, scores, params, j, int(costs[j])) for j in first_selection
        ]
        try:
            candidate_lists = await services.llm.rewrite_bullets(requests)
        except LLMUnavailable:
            candidate_lists = [[] for _ in requests]
        outcomes = {
            j: _choose_rewrite(ctx, profile, j, int(costs[j]), request, candidates)
            for j, request, candidates in zip(
                first_selection, requests, candidate_lists, strict=True
            )
        }

    def bullets_for(selection: tuple[int, ...]) -> dict[int, dict[str, Any]]:
        records = {}
        for j in selection:
            outcome = outcomes.get(j) or RewriteOutcome(
                _capitalize(profile.facts[j].text), "original", False
            )
            records[j] = _bullet_record(ctx, profile, jd, scores, j, outcome, int(costs[j]))
        return records

    rendered: dict[str, Any] = {}

    def render(selection: tuple[int, ...]) -> RenderResult:
        snapshot = build_snapshot(
            profile, selection, bullets_for(selection), skill_lines, top_items
        )
        output: RenderOutput = services.renderer.render(snapshot)
        rendered.update(selection=selection, snapshot=snapshot, output=output)
        return RenderResult(
            pages=output.pages,
            measured_lines={j: output.bullet_lines.get(profile.facts[j].id, 1) for j in selection},
        )

    with phase("fit"):
        fit = await asyncio.to_thread(
            fit_to_page,
            solve,
            render,
            costs,
            budget,
            scores.relevance,
            frozenset(index_of[p] for p in pins),
            params,
        )
        if rendered.get("selection") != fit.selection:
            await asyncio.to_thread(render, fit.selection)
    if fit.pages != 1:
        raise InvalidFact("The resume could not be fitted on one page")

    snapshot: dict[str, Any] = rendered["snapshot"]
    output = rendered["output"]
    report = coverage_report(scores.weights, scores.covers, fit.selection)
    requirements = [
        {"text": r.text, "importance": r.importance.value, "weight": round(float(w), 4)}
        for r, w in zip(jd.requirements, scores.weights, strict=True)
    ]
    snapshot.update(
        requirements=requirements,
        coverage=coverage_section(report, requirements),
        fit={"iterations": fit.iterations, "dropped": [profile.facts[j].id for j in fit.dropped]},
        ats_text_recoverable=recoverable(snapshot, output.text),
        generator={
            "params_version": params.version,
            "embedding_model": services.settings.embedding_model,
            "llm_model": services.settings.llm_model,
        },
        pins=sorted(pins),
        excludes=sorted(excludes),
    )
    return await run_in_threadpool(
        _persist, ctx, job, snapshot, output.pdf, report.percent, params.model_dump(mode="json")
    )


def _get_job(ctx: Ctx, job_id: int) -> orm.Job:
    return ScopedRepo(ctx.session, ctx.candidate.id, orm.Job).get(job_id)


def _persist(
    ctx: Ctx,
    job: orm.Job,
    snapshot: dict[str, Any],
    pdf: bytes,
    coverage: float,
    params: dict[str, Any],
) -> orm.Resume:
    version = (
        ctx.session.scalar(
            select(func.coalesce(func.max(orm.Resume.version), 0)).where(
                orm.Resume.job_id == job.id, orm.Resume.candidate_id == ctx.candidate.id
            )
        )
        or 0
    ) + 1
    resume = orm.Resume(
        candidate_id=ctx.candidate.id,
        job_id=job.id,
        version=version,
        snapshot=snapshot,
        pdf=pdf,
        coverage=coverage,
        params=params,
    )
    ctx.session.add(resume)
    ctx.session.commit()
    return resume
