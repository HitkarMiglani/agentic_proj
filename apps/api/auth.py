from datetime import UTC, datetime, timedelta

import jwt

from engine.errors import Unauthorized


def issue_token(subject: str, secret: str, algorithm: str, ttl_minutes: int) -> str:
    if not secret:
        raise Unauthorized("Authentication is not configured")
    expires = datetime.now(UTC) + timedelta(minutes=ttl_minutes)
    return jwt.encode({"sub": subject, "exp": expires}, secret, algorithm=algorithm)


def verify_token(token: str, secret: str, algorithm: str) -> str:
    """Returns the `sub` claim of a valid, unexpired token."""
    if not secret:
        raise Unauthorized("Authentication is not configured")
    try:
        claims = jwt.decode(
            token, secret, algorithms=[algorithm], options={"require": ["sub", "exp"]}
        )
    except jwt.PyJWTError as error:
        raise Unauthorized("Invalid or expired token") from error
    return str(claims["sub"])
