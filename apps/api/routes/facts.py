from fastapi import APIRouter, Depends, Query, Response

from apps.api import facts as service
from apps.api.deps import Ctx, get_ctx
from apps.api.orm import Fact
from apps.api.repositories import ScopedRepo
from apps.api.schemas import FactIn, FactOut, FactPatch, TagConfirm, TagOut

router = APIRouter(prefix="/facts")


@router.post("", response_model=FactOut, status_code=201)
def create_fact(body: FactIn, ctx: Ctx = Depends(get_ctx)) -> Fact:
    return service.create_fact(ctx, body)


@router.get("", response_model=list[FactOut])
def list_facts(
    group_id: int | None = Query(default=None), ctx: Ctx = Depends(get_ctx)
) -> list[Fact]:
    conditions = [Fact.group_id == group_id] if group_id is not None else []
    return ScopedRepo(ctx.session, ctx.candidate.id, Fact).list(*conditions)


@router.get("/{fact_id}", response_model=FactOut)
def read_fact(fact_id: int, ctx: Ctx = Depends(get_ctx)) -> Fact:
    return ScopedRepo(ctx.session, ctx.candidate.id, Fact).get(fact_id)


@router.patch("/{fact_id}", response_model=FactOut)
def update_fact(fact_id: int, body: FactPatch, ctx: Ctx = Depends(get_ctx)) -> Fact:
    return service.update_fact(ctx, fact_id, body)


@router.delete("/{fact_id}", status_code=204)
def delete_fact(fact_id: int, ctx: Ctx = Depends(get_ctx)) -> Response:
    repo = ScopedRepo(ctx.session, ctx.candidate.id, Fact)
    repo.delete(repo.get(fact_id))
    ctx.session.commit()
    return Response(status_code=204)


@router.get("/{fact_id}/tags", response_model=list[TagOut])
def read_tags(fact_id: int, ctx: Ctx = Depends(get_ctx)) -> list[TagOut]:
    return service.list_tags(ctx, fact_id)


@router.post("/{fact_id}/tags/confirm", response_model=list[TagOut])
def confirm_tags(fact_id: int, body: TagConfirm, ctx: Ctx = Depends(get_ctx)) -> list[TagOut]:
    return service.confirm_tags(ctx, fact_id, body.skill_ids)
