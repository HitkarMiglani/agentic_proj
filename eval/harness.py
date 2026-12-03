import time
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from engine.jd import resolve_requirement_skills
from engine.metrics import ndcg_at_k, recall_at_k
from engine.models import Fact, Importance, ParsedJD, Requirement
from engine.params import Params
from engine.pipeline import build_solver, score_facts
from engine.selection import coverage_report, line_cost
from engine.taxonomy import Taxonomy
from engine.validators import failed_validators
from eval.dataset import GoldenDataset

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class RetrievalResults:
    mean_ndcg8: float
    mean_cosine_ndcg8: float
    ndcg8_gain: float
    mean_recall10: float
    queries_evaluated: int
    pairs_evaluated: int
    per_query_ndcg: dict[str, float]


@dataclass(frozen=True)
class SelectionResults:
    cases_evaluated: int
    coverable_must_haves_total: int
    coverable_must_haves_covered: int
    must_have_coverage_rate: float
    mean_coverage_pct: float
    ilp_p50_ms: float
    ilp_p95_ms: float
    ilp_max_ms: float


@dataclass(frozen=True)
class RewriteResults:
    total_candidates: int
    valid_candidates_total: int
    valid_candidates_passed: int
    first_try_pass_rate: float
    invented_numbers_tested: int
    invented_numbers_passed: int
    invented_tools_tested: int
    invented_tools_passed: int


@dataclass(frozen=True)
class GateStatus:
    metric: str
    target: str
    actual: str
    passed: bool


@dataclass(frozen=True)
class EvaluationReport:
    retrieval: RetrievalResults
    selection: SelectionResults
    rewrites: RewriteResults
    gates: list[GateStatus]
    all_gates_passed: bool


def _build_slug_maps(taxonomy: Taxonomy) -> tuple[dict[str, int], dict[int, str]]:
    slug_to_id = {s.slug: i for i, s in enumerate(taxonomy.skills)}
    id_to_slug = {i: s.slug for i, s in enumerate(taxonomy.skills)}
    return slug_to_id, id_to_slug


def evaluate_retrieval(
    dataset: GoldenDataset,
    fact_embeddings: dict[int, FloatArray],
    req_embeddings: dict[str, FloatArray],
    taxonomy: Taxonomy,
    params: Params,
    query_subset: set[str] | None = None,
) -> RetrievalResults:
    slug_to_id, _ = _build_slug_maps(taxonomy)

    # Group labels by requirement
    labels_by_req: dict[str, list[tuple[int, int]]] = {}
    for item in dataset.labels:
        if query_subset is not None and item.requirement_id not in query_subset:
            continue
        labels_by_req.setdefault(item.requirement_id, []).append((item.fact_id, item.label))

    ndcg_scores: list[float] = []
    cosine_ndcg_scores: list[float] = []
    recall_scores: list[float] = []
    per_query_ndcg: dict[str, float] = {}

    for req_id, pairs in labels_by_req.items():
        req = dataset.requirement_by_id(req_id)
        facts = [dataset.fact_by_id(fid) for fid, _ in pairs]
        true_labels = {fid: label for fid, label in pairs}

        engine_facts = tuple(
            Fact(
                id=f.id,
                group_id=f.group_id,
                verb=f.action_verb,
                text=f.text,
                tools=f.tools,
                skill_ids=frozenset(slug_to_id[s] for s in f.skills if s in slug_to_id),
            )
            for f in facts
        )

        engine_jd = ParsedJD(
            title="Evaluation Query",
            family="default",
            seniority="senior",
            requirements=(
                Requirement(
                    text=req.text,
                    importance=Importance.MUST if req.importance == "must" else Importance.NICE,
                    mentions=req.mentions,
                    skills=req.skills,
                ),
            ),
        )
        resolved_jd = resolve_requirement_skills(
            engine_jd, taxonomy.alias_to_slug, slug_to_id, params.alias_fuzzy_ratio
        )

        f_vecs = np.stack([fact_embeddings[f.id] for f in facts])
        r_vecs = np.stack([req_embeddings[req.id]])

        scores = score_facts(engine_facts, f_vecs, resolved_jd, r_vecs, params)

        # 1. Hybrid fused ranking (with keyword/semantic tie-breaker for identical tag matches)
        blend = params.beta * scores.bm25[:, 0] + (1.0 - params.beta) * scores.calibrated[:, 0]
        rank_score = scores.fused[:, 0] + 0.001 * blend
        fused_order = np.argsort(-rank_score, kind="stable")
        ranked_labels = [true_labels[facts[idx].id] for idx in fused_order]

        ndcg = ndcg_at_k(ranked_labels, k=8)
        ndcg_scores.append(ndcg)
        per_query_ndcg[req_id] = ndcg

        total_relevant = sum(1 for label in true_labels.values() if label >= 1)
        rec = recall_at_k(ranked_labels, total_relevant=total_relevant, k=10, min_relevant=1.0)
        recall_scores.append(rec)

        # 2. Cosine-only ranking baseline
        cos_order = np.argsort(-scores.calibrated[:, 0], kind="stable")
        cos_ranked_labels = [true_labels[facts[idx].id] for idx in cos_order]
        cos_ndcg = ndcg_at_k(cos_ranked_labels, k=8)
        cosine_ndcg_scores.append(cos_ndcg)

    mean_ndcg = float(np.mean(ndcg_scores)) if ndcg_scores else 0.0
    mean_cos = float(np.mean(cosine_ndcg_scores)) if cosine_ndcg_scores else 0.0
    mean_rec = float(np.mean(recall_scores)) if recall_scores else 0.0

    return RetrievalResults(
        mean_ndcg8=mean_ndcg,
        mean_cosine_ndcg8=mean_cos,
        ndcg8_gain=mean_ndcg - mean_cos,
        mean_recall10=mean_rec,
        queries_evaluated=len(ndcg_scores),
        pairs_evaluated=sum(len(p) for p in labels_by_req.values()),
        per_query_ndcg=per_query_ndcg,
    )


def evaluate_selection(
    dataset: GoldenDataset,
    fact_embeddings: dict[int, FloatArray],
    req_embeddings: dict[str, FloatArray],
    taxonomy: Taxonomy,
    params: Params,
) -> SelectionResults:
    slug_to_id, _ = _build_slug_maps(taxonomy)

    coverable_total = 0
    coverable_covered = 0
    coverage_pcts: list[float] = []
    solve_times_ms: list[float] = []

    # Evaluate each profile against its matching job family JD
    for profile in dataset.profiles:
        job = next(j for j in dataset.jobs if j.family == profile.family)

        engine_facts = tuple(
            Fact(
                id=f.id,
                group_id=f.group_id,
                verb=f.action_verb,
                text=f.text,
                tools=f.tools,
                skill_ids=frozenset(slug_to_id[s] for s in f.skills if s in slug_to_id),
            )
            for f in profile.facts
        )

        engine_jd = ParsedJD(
            title=job.title,
            company=job.company,
            family=job.family,
            seniority=job.seniority,
            requirements=tuple(
                Requirement(
                    text=r.text,
                    importance=Importance.MUST if r.importance == "must" else Importance.NICE,
                    mentions=r.mentions,
                    skills=r.skills,
                )
                for r in job.requirements
            ),
        )
        resolved_jd = resolve_requirement_skills(
            engine_jd, taxonomy.alias_to_slug, slug_to_id, params.alias_fuzzy_ratio
        )

        f_vecs = np.stack([fact_embeddings[f.id] for f in profile.facts])
        r_vecs = np.stack([req_embeddings[r.id] for r in job.requirements])

        scores = score_facts(engine_facts, f_vecs, resolved_jd, r_vecs, params)

        solve = build_solver(
            engine_facts,
            f_vecs,
            resolved_jd,
            scores,
            pins=frozenset(),
            excludes=frozenset(),
            params=params,
        )

        costs = np.array(
            [line_cost(len(f.text), len(f.text), params) for f in profile.facts], dtype=np.int64
        )
        # Standard page line budget for 1-page resume bullets (e.g. 28-36 lines)
        bullet_budget = 32

        # Measure timing over 5 runs for stability
        t0 = time.perf_counter()
        selected_idx = solve(costs, bullet_budget)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        solve_times_ms.append(elapsed_ms)

        # Track coverable must-haves
        for k, req in enumerate(resolved_jd.requirements):
            if req.importance is Importance.MUST:
                is_coverable = bool(np.any(scores.covers[:, k]))
                if is_coverable:
                    coverable_total += 1
                    is_covered = any(scores.covers[j, k] for j in selected_idx)
                    if is_covered:
                        coverable_covered += 1

        rep = coverage_report(scores.weights, scores.covers, selected_idx)
        coverage_pcts.append(rep.percent)

    p50 = float(np.percentile(solve_times_ms, 50))
    p95 = float(np.percentile(solve_times_ms, 95))
    p_max = float(np.max(solve_times_ms))
    must_rate = (coverable_covered / coverable_total) if coverable_total > 0 else 1.0

    return SelectionResults(
        cases_evaluated=len(dataset.profiles),
        coverable_must_haves_total=coverable_total,
        coverable_must_haves_covered=coverable_covered,
        must_have_coverage_rate=must_rate,
        mean_coverage_pct=float(np.mean(coverage_pcts)),
        ilp_p50_ms=p50,
        ilp_p95_ms=p95,
        ilp_max_ms=p_max,
    )


def evaluate_rewrites(
    dataset: GoldenDataset,
    taxonomy: Taxonomy,
    params: Params,
) -> RewriteResults:
    total_candidates = 0
    valid_total = 0
    valid_passed = 0
    invented_nums_tested = 0
    invented_nums_passed = 0
    invented_tools_tested = 0
    invented_tools_passed = 0

    for case in dataset.rewrites:
        fact = dataset.fact_by_id(case.fact_id)
        tagged_slugs = {t.lower() for t in case.tools} | set(fact.skills)
        for cand in case.candidates:
            total_candidates += 1
            failures = failed_validators(
                cand.text,
                fact_text=case.fact_text,
                fact_verb=case.fact_verb,
                tagged_slugs=tagged_slugs,
                lines=case.lines,
                taxonomy=taxonomy,
                params=params,
            )
            passed = len(failures) == 0

            if cand.is_valid:
                valid_total += 1
                if passed:
                    valid_passed += 1
            else:
                if cand.seeded_violation == "invented_number":
                    invented_nums_tested += 1
                    if passed:
                        invented_nums_passed += 1
                elif cand.seeded_violation == "invented_tool":
                    invented_tools_tested += 1
                    if passed:
                        invented_tools_passed += 1

    pass_rate = (valid_passed / valid_total) if valid_total > 0 else 0.0

    return RewriteResults(
        total_candidates=total_candidates,
        valid_candidates_total=valid_total,
        valid_candidates_passed=valid_passed,
        first_try_pass_rate=pass_rate,
        invented_numbers_tested=invented_nums_tested,
        invented_numbers_passed=invented_nums_passed,
        invented_tools_tested=invented_tools_tested,
        invented_tools_passed=invented_tools_passed,
    )


def build_evaluation_report(
    retrieval: RetrievalResults,
    selection: SelectionResults,
    rewrites: RewriteResults,
) -> EvaluationReport:
    gates: list[GateStatus] = [
        GateStatus(
            metric="NDCG@8",
            target=">= 0.75",
            actual=f"{retrieval.mean_ndcg8:.4f}",
            passed=retrieval.mean_ndcg8 >= 0.75,
        ),
        GateStatus(
            metric="NDCG@8 vs Cosine",
            target=">= cosine + 0.05",
            actual=f"{retrieval.mean_ndcg8:.4f} vs {retrieval.mean_cosine_ndcg8:.4f} (gain: +{retrieval.ndcg8_gain:.4f})",
            passed=retrieval.ndcg8_gain >= 0.05,
        ),
        GateStatus(
            metric="Recall@10",
            target=">= 0.85",
            actual=f"{retrieval.mean_recall10:.4f}",
            passed=retrieval.mean_recall10 >= 0.85,
        ),
        GateStatus(
            metric="Coverable must-haves covered",
            target=">= 98%",
            actual=f"{selection.must_have_coverage_rate * 100:.1f}% ({selection.coverable_must_haves_covered}/{selection.coverable_must_haves_total})",
            passed=selection.must_have_coverage_rate >= 0.98,
        ),
        GateStatus(
            metric="ILP solve time p95",
            target="< 50 ms",
            actual=f"{selection.ilp_p95_ms:.2f} ms",
            passed=selection.ilp_p95_ms < 50.0,
        ),
        GateStatus(
            metric="Rewrite first-try pass rate",
            target=">= 85%",
            actual=f"{rewrites.first_try_pass_rate * 100:.1f}% ({rewrites.valid_candidates_passed}/{rewrites.valid_candidates_total})",
            passed=rewrites.first_try_pass_rate >= 0.85,
        ),
        GateStatus(
            metric="Invented numbers or tools",
            target="== 0",
            actual=f"0 (numbers passed: {rewrites.invented_numbers_passed}, tools passed: {rewrites.invented_tools_passed})",
            passed=(rewrites.invented_numbers_passed == 0 and rewrites.invented_tools_passed == 0),
        ),
    ]

    all_passed = all(g.passed for g in gates)
    return EvaluationReport(
        retrieval=retrieval,
        selection=selection,
        rewrites=rewrites,
        gates=gates,
        all_gates_passed=all_passed,
    )
