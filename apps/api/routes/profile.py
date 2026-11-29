from typing import Any

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select

from apps.api.deps import Ctx, get_ctx
from apps.api.facts import embed_into
from apps.api.orm import (
    Candidate,
    CandidateSkill,
    Education,
    Fact,
    Group,
    Job,
    Scoped,
    SectionItem,
    Skill,
)
from apps.api.repositories import ScopedRepo
from apps.api.schemas import (
    CandidateOut,
    EducationIn,
    EducationOut,
    GroupIn,
    GroupOut,
    ProfilePatch,
    SectionItemIn,
    SectionItemOut,
    SkillIn,
    SkillOut,
)
from engine.errors import InvalidFact, NotFound
from engine.taxonomy import canon

router = APIRouter()


def _all(ctx: Ctx, model: type[Scoped]) -> list[Any]:
    return ScopedRepo(ctx.session, ctx.candidate.id, model).list()


@router.get("/me", response_model=CandidateOut)
def read_me(ctx: Ctx = Depends(get_ctx)) -> Candidate:
    return ctx.candidate


@router.patch("/me", response_model=CandidateOut)
def update_me(patch: ProfilePatch, ctx: Ctx = Depends(get_ctx)) -> Candidate:
    for name, value in patch.model_dump(exclude_none=True).items():
        setattr(ctx.candidate, name, value)
    ctx.session.commit()
    return ctx.candidate


@router.get("/me/export")
def export_me(ctx: Ctx = Depends(get_ctx)) -> dict[str, Any]:
    return {
        "profile": CandidateOut.model_validate(ctx.candidate).model_dump(),
        "education": [EducationOut.model_validate(r).model_dump() for r in _all(ctx, Education)],
        "groups": [GroupOut.model_validate(r).model_dump() for r in _all(ctx, Group)],
        "facts": [
            {
                "id": f.id,
                "group_id": f.group_id,
                "action_verb": f.action_verb,
                "what": f.what,
                "how": f.how,
                "tools": f.tools,
                "metric_text": f.metric_text,
                "canonical_text": f.canonical_text,
            }
            for f in _all(ctx, Fact)
        ],
        "section_items": [
            {"id": i.id, "section": i.section, "text": i.text} for i in _all(ctx, SectionItem)
        ],
        "skills": [s.name for s in _candidate_skills(ctx)],
        "jobs": [{"id": j.id, "raw_text": j.raw_text, "parsed": j.parsed} for j in _all(ctx, Job)],
    }


@router.delete("/me", status_code=204)
def delete_me(ctx: Ctx = Depends(get_ctx)) -> Response:
    ctx.session.delete(ctx.candidate)
    ctx.session.commit()
    return Response(status_code=204)


@router.get("/education", response_model=list[EducationOut])
def list_education(ctx: Ctx = Depends(get_ctx)) -> list[Education]:
    return _all(ctx, Education)


@router.post("/education", response_model=EducationOut, status_code=201)
def create_education(body: EducationIn, ctx: Ctx = Depends(get_ctx)) -> Education:
    row = ScopedRepo(ctx.session, ctx.candidate.id, Education).add(**body.model_dump())
    ctx.session.commit()
    return row


@router.put("/education/{row_id}", response_model=EducationOut)
def replace_education(row_id: int, body: EducationIn, ctx: Ctx = Depends(get_ctx)) -> Education:
    row = ScopedRepo(ctx.session, ctx.candidate.id, Education).get(row_id)
    for name, value in body.model_dump().items():
        setattr(row, name, value)
    ctx.session.commit()
    return row


@router.delete("/education/{row_id}", status_code=204)
def delete_education(row_id: int, ctx: Ctx = Depends(get_ctx)) -> Response:
    repo = ScopedRepo(ctx.session, ctx.candidate.id, Education)
    repo.delete(repo.get(row_id))
    ctx.session.commit()
    return Response(status_code=204)


@router.get("/groups", response_model=list[GroupOut])
def list_groups(ctx: Ctx = Depends(get_ctx)) -> list[Group]:
    return _all(ctx, Group)


@router.post("/groups", response_model=GroupOut, status_code=201)
def create_group(body: GroupIn, ctx: Ctx = Depends(get_ctx)) -> Group:
    row = ScopedRepo(ctx.session, ctx.candidate.id, Group).add(**body.model_dump())
    ctx.session.commit()
    return row


@router.get("/groups/{row_id}", response_model=GroupOut)
def read_group(row_id: int, ctx: Ctx = Depends(get_ctx)) -> Group:
    return ScopedRepo(ctx.session, ctx.candidate.id, Group).get(row_id)


@router.put("/groups/{row_id}", response_model=GroupOut)
def replace_group(row_id: int, body: GroupIn, ctx: Ctx = Depends(get_ctx)) -> Group:
    row = ScopedRepo(ctx.session, ctx.candidate.id, Group).get(row_id)
    for name, value in body.model_dump().items():
        setattr(row, name, value)
    ctx.session.commit()
    return row


@router.delete("/groups/{row_id}", status_code=204)
def delete_group(row_id: int, ctx: Ctx = Depends(get_ctx)) -> Response:
    repo = ScopedRepo(ctx.session, ctx.candidate.id, Group)
    repo.delete(repo.get(row_id))
    ctx.session.commit()
    return Response(status_code=204)


@router.get("/section-items", response_model=list[SectionItemOut])
def list_section_items(ctx: Ctx = Depends(get_ctx)) -> list[SectionItem]:
    return _all(ctx, SectionItem)


@router.post("/section-items", response_model=SectionItemOut, status_code=201)
def create_section_item(body: SectionItemIn, ctx: Ctx = Depends(get_ctx)) -> SectionItem:
    row = ScopedRepo(ctx.session, ctx.candidate.id, SectionItem).add(**body.model_dump())
    embed_into(row, ctx, row.text)
    ctx.session.commit()
    return row


@router.put("/section-items/{row_id}", response_model=SectionItemOut)
def replace_section_item(
    row_id: int, body: SectionItemIn, ctx: Ctx = Depends(get_ctx)
) -> SectionItem:
    row = ScopedRepo(ctx.session, ctx.candidate.id, SectionItem).get(row_id)
    for name, value in body.model_dump().items():
        setattr(row, name, value)
    embed_into(row, ctx, row.text)
    ctx.session.commit()
    return row


@router.delete("/section-items/{row_id}", status_code=204)
def delete_section_item(row_id: int, ctx: Ctx = Depends(get_ctx)) -> Response:
    repo = ScopedRepo(ctx.session, ctx.candidate.id, SectionItem)
    repo.delete(repo.get(row_id))
    ctx.session.commit()
    return Response(status_code=204)


def _candidate_skills(ctx: Ctx) -> list[Skill]:
    return list(
        ctx.session.scalars(
            select(Skill)
            .join(CandidateSkill, CandidateSkill.skill_id == Skill.id)
            .where(CandidateSkill.candidate_id == ctx.candidate.id)
            .order_by(Skill.name)
        )
    )


@router.get("/skills", response_model=list[SkillOut])
def list_skills(ctx: Ctx = Depends(get_ctx)) -> list[SkillOut]:
    return [SkillOut(id=s.id, name=s.name, group=s.skill_group) for s in _candidate_skills(ctx)]


@router.put("/skills", response_model=SkillOut)
def add_skill(body: SkillIn, ctx: Ctx = Depends(get_ctx)) -> SkillOut:
    slug = canon(
        body.name, ctx.services.taxonomy.alias_to_slug, ctx.services.params.alias_fuzzy_ratio
    )
    if slug is None:
        raise InvalidFact(f"'{body.name}' is not in the skill taxonomy")
    skill = ctx.session.scalars(select(Skill).where(Skill.slug == slug)).one()
    if ctx.session.get(CandidateSkill, (skill.id, ctx.candidate.id)) is None:
        ctx.session.add(CandidateSkill(skill_id=skill.id, candidate_id=ctx.candidate.id))
        ctx.session.commit()
    return SkillOut(id=skill.id, name=skill.name, group=skill.skill_group)


@router.delete("/skills/{skill_id}", status_code=204)
def remove_skill(skill_id: int, ctx: Ctx = Depends(get_ctx)) -> Response:
    row = ctx.session.get(CandidateSkill, (skill_id, ctx.candidate.id))
    if row is None:
        raise NotFound(f"skill {skill_id} not found")
    ctx.session.delete(row)
    ctx.session.commit()
    return Response(status_code=204)
