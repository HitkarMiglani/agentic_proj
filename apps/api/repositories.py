from typing import Any

from sqlalchemy import ColumnElement, select
from sqlalchemy.orm import Session

from apps.api.orm import Scoped
from engine.errors import NotFound


class ScopedRepo[T: Scoped]:
    """Every query is filtered by candidate_id; row-level security is the second guard."""

    def __init__(self, session: Session, candidate_id: int, model: type[T]) -> None:
        self._session = session
        self._candidate_id = candidate_id
        self._model: Any = model

    def get(self, row_id: int) -> T:
        row: T | None = self._session.scalar(
            select(self._model).where(
                self._model.id == row_id, self._model.candidate_id == self._candidate_id
            )
        )
        if row is None:
            raise NotFound(f"{self._model.__tablename__} {row_id} not found")
        return row

    def list(self, *conditions: ColumnElement[bool]) -> list[T]:
        statement = (
            select(self._model)
            .where(self._model.candidate_id == self._candidate_id, *conditions)
            .order_by(self._model.id)
        )
        return list(self._session.scalars(statement))

    def add(self, **values: object) -> T:
        row: T = self._model(candidate_id=self._candidate_id, **values)
        self._session.add(row)
        self._session.flush()
        return row

    def delete(self, row: T) -> None:
        self._session.delete(row)
        self._session.flush()
