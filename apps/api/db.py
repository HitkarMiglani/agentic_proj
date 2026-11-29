from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import Any

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker


def make_engine(url: str) -> Engine:
    return create_engine(url, pool_pre_ping=True)


@event.listens_for(Session, "after_begin")
def _apply_candidate_scope(session: Session, _transaction: Any, connection: Any) -> None:
    """Row-level security reads app.candidate_id; re-set it on every transaction."""
    candidate_id = session.info.get("candidate_id")
    if candidate_id is not None:
        connection.execute(
            text("SELECT set_config('app.candidate_id', :cid, true)"), {"cid": str(candidate_id)}
        )


@contextmanager
def open_session(engine: Engine, candidate_id: int | None = None) -> Iterator[Session]:
    factory = sessionmaker(engine, expire_on_commit=False)
    with factory(info={"candidate_id": candidate_id}) as session:
        yield session


def run_statements(engine: Engine, statements: Sequence[str]) -> None:
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))
