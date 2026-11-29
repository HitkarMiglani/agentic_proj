import numpy as np
import structlog
from sqlalchemy import delete, select

from apps.api.deps import Ctx
from apps.api.orm import Fact, FactSkill, Group, SectionItem, Skill
from apps.api.repositories import ScopedRepo
from apps.api.schemas import FactIn, FactPatch, TagOut
from engine.errors import InvalidFact
from engine.taxonomy import propose_slugs
from engine.text import fact_text

log = structlog.get_logger()


def embed_into(row: Fact | SectionItem, ctx: Ctx, text: str) -> None:
    """Stores the 384-d vector, or leaves indexed=False when the embedder fails."""
    try:
        vector = ctx.services.embedder.embed([text])[0]
    except Exception:
        log.warning("embedding_failed", entity=type(row).__name__)
        row.embedding = None
        row.indexed = False
        return
    row.embedding = np.asarray(vector, dtype=float).tolist()
    row.indexed = True


def _propose_tags(ctx: Ctx, fact: Fact) -> None:
    taxonomy = ctx.services.taxonomy
    slugs, _unresolved = propose_slugs(
        fact.tools,
        f"{fact.what} {fact.how}",
        taxonomy.alias_to_slug,
        ctx.services.params.alias_fuzzy_ratio,
    )
    skill_ids = {
        s.slug: s.id for s in ctx.session.scalars(select(Skill).where(Skill.slug.in_(slugs)))
    }
    existing = set(
        ctx.session.scalars(select(FactSkill.skill_id).where(FactSkill.fact_id == fact.id))
    )
    for slug in sorted(slugs):
        if skill_ids[slug] not in existing:
            ctx.session.add(
                FactSkill(
                    fact_id=fact.id,
                    skill_id=skill_ids[slug],
                    candidate_id=ctx.candidate.id,
                    confirmed=False,
                )
            )


def _apply(ctx: Ctx, fact: Fact) -> None:
    ctx.services.taxonomy.verb_strength(fact.action_verb)
    fact.action_verb = fact.action_verb.lower()
    fact.canonical_text = fact_text(
        fact.action_verb, fact.what, fact.how, fact.tools, fact.metric_text
    )
    embed_into(fact, ctx, fact.canonical_text)
    ctx.session.flush()
    _propose_tags(ctx, fact)


def create_fact(ctx: Ctx, payload: FactIn) -> Fact:
    ScopedRepo(ctx.session, ctx.candidate.id, Group).get(payload.group_id)
    ctx.services.taxonomy.verb_strength(payload.action_verb)
    fact = ScopedRepo(ctx.session, ctx.candidate.id, Fact).add(
        **payload.model_dump(), canonical_text=""
    )
    _apply(ctx, fact)
    ctx.session.commit()
    return fact


def update_fact(ctx: Ctx, fact_id: int, patch: FactPatch) -> Fact:
    fact = ScopedRepo(ctx.session, ctx.candidate.id, Fact).get(fact_id)
    for name, value in patch.model_dump(exclude_none=True).items():
        setattr(fact, name, value)
    _apply(ctx, fact)
    ctx.session.commit()
    return fact


def list_tags(ctx: Ctx, fact_id: int) -> list[TagOut]:
    ScopedRepo(ctx.session, ctx.candidate.id, Fact).get(fact_id)
    rows = ctx.session.execute(
        select(FactSkill.skill_id, Skill.name, FactSkill.confirmed)
        .join(Skill, Skill.id == FactSkill.skill_id)
        .where(FactSkill.fact_id == fact_id, FactSkill.candidate_id == ctx.candidate.id)
        .order_by(Skill.name)
    )
    return [TagOut(skill_id=r[0], name=r[1], confirmed=r[2]) for r in rows]


def confirm_tags(ctx: Ctx, fact_id: int, skill_ids: list[int]) -> list[TagOut]:
    proposed = {t.skill_id for t in list_tags(ctx, fact_id)}
    unknown = set(skill_ids) - proposed
    if unknown:
        raise InvalidFact(f"Skills {sorted(unknown)} were never proposed for this fact")
    ctx.session.execute(
        delete(FactSkill).where(
            FactSkill.fact_id == fact_id,
            FactSkill.candidate_id == ctx.candidate.id,
            FactSkill.skill_id.not_in(skill_ids),
            FactSkill.confirmed.is_(False),
        )
    )
    for tag in ctx.session.scalars(
        select(FactSkill).where(
            FactSkill.fact_id == fact_id,
            FactSkill.candidate_id == ctx.candidate.id,
            FactSkill.skill_id.in_(skill_ids),
        )
    ):
        tag.confirmed = True
    ctx.session.commit()
    return list_tags(ctx, fact_id)
