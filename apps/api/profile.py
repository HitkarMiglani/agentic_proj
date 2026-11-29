from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from sqlalchemy import select

from apps.api import orm
from apps.api.deps import Ctx
from apps.api.facts import embed_into
from apps.api.repositories import ScopedRepo
from engine import models
from engine.pipeline import canonical_facts

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class Profile:
    header: models.Header
    education: tuple[models.Education, ...]
    groups: tuple[models.Group, ...]
    facts: tuple[models.Fact, ...]
    fact_embeddings: FloatArray
    items: tuple[models.SectionItem, ...]
    item_embeddings: FloatArray
    candidate_slugs: dict[str, int]  # skill slug -> number of facts using it
    slug_of_id: dict[int, str]
    id_by_slug: dict[str, int]


def _vector(row: orm.Fact | orm.SectionItem, ctx: Ctx, text: str) -> FloatArray:
    if row.embedding is None:
        embed_into(row, ctx, text)
    if row.embedding is None:
        return np.zeros(384)
    return np.asarray(row.embedding, dtype=np.float64)


def _repo[T: orm.Scoped](ctx: Ctx, model: type[T]) -> ScopedRepo[T]:
    return ScopedRepo(ctx.session, ctx.candidate.id, model)


def load_profile(ctx: Ctx) -> Profile:
    skills = list(ctx.session.scalars(select(orm.Skill)))
    slug_of_id = {s.id: s.slug for s in skills}
    confirmed: dict[int, set[int]] = {}
    for tag in ctx.session.scalars(
        select(orm.FactSkill).where(
            orm.FactSkill.candidate_id == ctx.candidate.id, orm.FactSkill.confirmed.is_(True)
        )
    ):
        confirmed.setdefault(tag.fact_id, set()).add(tag.skill_id)

    fact_rows = _repo(ctx, orm.Fact).list()
    facts = canonical_facts(
        [
            models.Fact(
                id=f.id,
                group_id=f.group_id,
                verb=f.action_verb,
                text=f.canonical_text,
                tools=tuple(f.tools),
                skill_ids=frozenset(confirmed.get(f.id, set())),
            )
            for f in fact_rows
        ]
    )
    by_id = {f.id: f for f in fact_rows}
    fact_vectors = [_vector(by_id[f.id], ctx, f.text) for f in facts]

    item_rows = _repo(ctx, orm.SectionItem).list()
    items = tuple(models.SectionItem(id=i.id, section=i.section, text=i.text) for i in item_rows)

    counts: dict[str, int] = {}
    for skill_ids in confirmed.values():
        for skill_id in skill_ids:
            counts[slug_of_id[skill_id]] = counts.get(slug_of_id[skill_id], 0) + 1
    for declared in ctx.session.scalars(
        select(orm.CandidateSkill.skill_id).where(
            orm.CandidateSkill.candidate_id == ctx.candidate.id
        )
    ):
        counts.setdefault(slug_of_id[declared], 0)

    candidate = ctx.candidate
    return Profile(
        header=models.Header(
            name=candidate.name,
            email=candidate.email,
            phone=candidate.phone,
            headline=candidate.headline,
            location=candidate.location,
        ),
        education=tuple(
            models.Education(
                institution=e.institution, degree=e.degree, period=e.period, details=e.details
            )
            for e in _repo(ctx, orm.Education).list()
        ),
        groups=tuple(
            models.Group(id=g.id, kind=g.kind, title=g.title, org=g.org, period=g.period)
            for g in _repo(ctx, orm.Group).list()
        ),
        facts=facts,
        fact_embeddings=np.array(fact_vectors).reshape(len(facts), 384),
        items=items,
        item_embeddings=np.array([_vector(i, ctx, i.text) for i in item_rows]).reshape(
            len(items), 384
        ),
        candidate_slugs=counts,
        slug_of_id=slug_of_id,
        id_by_slug={slug: skill_id for skill_id, slug in slug_of_id.items()},
    )
