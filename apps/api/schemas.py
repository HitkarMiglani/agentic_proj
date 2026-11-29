from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class SignupIn(In):
    email: str = Field(pattern=EMAIL_PATTERN, max_length=200)
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(default="", max_length=120)


class LoginIn(In):
    email: str = Field(max_length=200)
    password: str = Field(max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class ProfilePatch(In):
    name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=60)
    headline: str | None = Field(default=None, max_length=200)
    location: str | None = Field(default=None, max_length=120)


class CandidateOut(Out):
    id: int
    name: str
    email: str
    phone: str
    headline: str
    location: str


class EducationIn(In):
    institution: str = Field(min_length=1, max_length=200)
    degree: str = Field(min_length=1, max_length=200)
    period: str = Field(default="", max_length=60)
    details: str = Field(default="", max_length=300)


class EducationOut(EducationIn, Out):
    id: int


class GroupIn(In):
    kind: Literal["project", "role"]
    title: str = Field(min_length=1, max_length=200)
    org: str = Field(default="", max_length=200)
    period: str = Field(default="", max_length=60)


class GroupOut(GroupIn, Out):
    id: int


class FactIn(In):
    group_id: int
    action_verb: str = Field(min_length=1, max_length=40)
    what: str = Field(min_length=1, max_length=300)
    how: str = Field(default="", max_length=300)
    tools: list[str] = Field(default_factory=list, max_length=15)
    metric_text: str = Field(default="", max_length=200)


class FactPatch(In):
    action_verb: str | None = Field(default=None, min_length=1, max_length=40)
    what: str | None = Field(default=None, min_length=1, max_length=300)
    how: str | None = Field(default=None, max_length=300)
    tools: list[str] | None = Field(default=None, max_length=15)
    metric_text: str | None = Field(default=None, max_length=200)


class FactOut(Out):
    id: int
    group_id: int
    action_verb: str
    what: str
    how: str
    tools: list[str]
    metric_text: str
    canonical_text: str
    indexed: bool


class TagOut(BaseModel):
    skill_id: int
    name: str
    confirmed: bool


class TagConfirm(In):
    skill_ids: list[int]


class SkillIn(In):
    name: str = Field(min_length=1, max_length=80)


class SkillOut(BaseModel):
    id: int
    name: str
    group: str


class SectionItemIn(In):
    section: Literal["publication", "certificate", "achievement"]
    text: str = Field(min_length=1, max_length=300)


class SectionItemOut(SectionItemIn, Out):
    id: int
    indexed: bool


class JobIn(In):
    raw_text: str = Field(min_length=20, max_length=20000)


class JobOut(Out):
    id: int
    family: str
    seniority: str
    parsed: dict[str, object]


class ResumeIn(In):
    pins: list[int] = Field(default_factory=list)
    excludes: list[int] = Field(default_factory=list)


class JobSummary(Out):
    id: int
    title: str
    family: str
    seniority: str
    created_at: datetime


class ResumeSummary(Out):
    id: int
    version: int
    coverage: float
    created_at: datetime


class ResumeOut(Out):
    id: int
    job_id: int
    version: int
    coverage: float
    snapshot: dict[str, object]
