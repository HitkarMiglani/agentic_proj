from collections.abc import Iterator
from dataclasses import dataclass

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import Engine, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from apps.api.auth import verify_token
from apps.api.db import open_session
from apps.api.embeddings import EmbeddingProvider
from apps.api.llm import LLMClient
from apps.api.orm import Candidate
from apps.api.renderer import PdfRenderer
from apps.api.settings import Settings
from engine.errors import Unauthorized
from engine.params import Params
from engine.taxonomy import Taxonomy

_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Services:
    settings: Settings
    engine: Engine
    taxonomy: Taxonomy
    params: Params
    embedder: EmbeddingProvider
    llm: LLMClient
    renderer: PdfRenderer


@dataclass(frozen=True)
class Ctx:
    session: Session
    candidate: Candidate
    services: Services


def get_services(request: Request) -> Services:
    services: Services = request.app.state.services
    return services


def get_ctx(
    services: Services = Depends(get_services),
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> Iterator[Ctx]:
    if credentials is None:
        raise Unauthorized("Missing bearer token")
    subject = verify_token(
        credentials.credentials, services.settings.jwt_secret, services.settings.jwt_algorithm
    )
    with open_session(services.engine) as bootstrap:
        bootstrap.execute(insert(Candidate).values(subject=subject).on_conflict_do_nothing())
        bootstrap.commit()
        candidate = bootstrap.scalars(select(Candidate).where(Candidate.subject == subject)).one()
        candidate_id = candidate.id
    with open_session(services.engine, candidate_id) as session:
        yield Ctx(session, session.get_one(Candidate, candidate_id), services)
