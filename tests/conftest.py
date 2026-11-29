from pathlib import Path

import numpy as np
import pytest
import yaml

from apps.api.params_loader import load_params
from engine.models import Fact, Importance, ParsedJD, Requirement
from engine.params import Params
from engine.taxonomy import SkillEntry, Taxonomy

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def params() -> Params:
    return load_params()


@pytest.fixture(scope="session")
def taxonomy() -> Taxonomy:
    raw = yaml.safe_load((ROOT / "taxonomy" / "skills.yaml").read_text(encoding="utf-8"))
    verbs = yaml.safe_load((ROOT / "taxonomy" / "verbs.yaml").read_text(encoding="utf-8"))["verbs"]
    families = yaml.safe_load((ROOT / "taxonomy" / "families.yaml").read_text(encoding="utf-8"))
    return Taxonomy(
        skills=tuple(
            SkillEntry(s["slug"], s["name"], s["group"], tuple(s["aliases"])) for s in raw["skills"]
        ),
        verbs={v: strength for strength, words in verbs.items() for v in words},
        family_group_order={f: tuple(g) for f, g in families["families"].items()},
    )


def make_requirement(
    text: str, importance: Importance = Importance.MUST, **kw: object
) -> Requirement:
    return Requirement(text=text, importance=importance, **kw)  # type: ignore[arg-type]


def make_jd(*requirements: Requirement) -> ParsedJD:
    return ParsedJD(title="t", family="backend", seniority="mid", requirements=requirements)


def make_fact(
    fact_id: int, group_id: int, text: str, skill_ids: frozenset[int] = frozenset()
) -> Fact:
    return Fact(
        id=fact_id,
        group_id=group_id,
        verb="built",
        text=text,
        tools=(),
        skill_ids=skill_ids,
    )


def unit(*values: float) -> np.ndarray:
    vector = np.array(values, dtype=np.float64)
    return vector / np.linalg.norm(vector)
