from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from apps.api.auth import issue_token
from apps.api.db import open_session
from apps.api.deps import Services, get_services
from apps.api.orm import Candidate
from apps.api.passwords import hash_password, verify_password
from apps.api.schemas import LoginIn, SignupIn, TokenOut
from engine.errors import Conflict, Unauthorized

router = APIRouter(prefix="/auth")


def _token(services: Services, subject: str) -> TokenOut:
    settings = services.settings
    token = issue_token(
        subject, settings.jwt_secret, settings.jwt_algorithm, settings.token_ttl_minutes
    )
    return TokenOut(access_token=token)


@router.post("/signup", response_model=TokenOut, status_code=201)
def signup(body: SignupIn, services: Services = Depends(get_services)) -> TokenOut:
    email = body.email.lower()
    subject = f"local:{email}"
    candidate = Candidate(
        subject=subject,
        login_email=email,
        password_hash=hash_password(body.password),
        name=body.name,
        email=email,
    )
    with open_session(services.engine) as session:
        session.add(candidate)
        try:
            session.commit()
        except IntegrityError as error:
            raise Conflict("An account with this email already exists. Sign in instead.") from error
    return _token(services, subject)


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, services: Services = Depends(get_services)) -> TokenOut:
    email = body.email.lower()
    with open_session(services.engine) as session:
        candidate = session.scalar(select(Candidate).where(Candidate.login_email == email))
        stored = candidate.password_hash if candidate else None
        subject = candidate.subject if candidate else ""
    if not verify_password(body.password, stored):
        raise Unauthorized("Email or password is not correct.")
    return _token(services, subject)
