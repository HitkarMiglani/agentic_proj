from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Importance(StrEnum):
    MUST = "must"
    NICE = "nice"


class Requirement(Frozen):
    text: str
    importance: Importance
    mentions: int = Field(default=1, ge=1)
    skills: tuple[str, ...] = ()
    skill_ids: tuple[int, ...] = ()


class ParsedJD(Frozen):
    """Also the typed LLM output contract for JD extraction."""

    title: str
    family: str
    seniority: str
    requirements: tuple[Requirement, ...] = Field(min_length=1)


class Fact(Frozen):
    id: int
    group_id: int
    verb: str
    text: str
    tools: tuple[str, ...]
    skill_ids: frozenset[int]


class Group(Frozen):
    id: int
    kind: str
    title: str
    org: str
    period: str


class SectionItem(Frozen):
    id: int
    section: str
    text: str
    skill_ids: frozenset[int] = frozenset()


class Education(Frozen):
    institution: str
    degree: str
    period: str
    details: str = ""


class Header(Frozen):
    name: str
    email: str
    phone: str
    headline: str
    location: str
