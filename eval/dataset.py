from pathlib import Path
from typing import Literal

import numpy as np
import yaml
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict

from apps.api.embeddings import EmbeddingProvider

EVAL_DIR = Path(__file__).resolve().parent
GOLDEN_DIR = EVAL_DIR / "golden"

FloatArray = NDArray[np.float64]


class GoldenFact(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    profile_id: str
    group_id: int
    action_verb: str
    what: str
    how: str
    tools: tuple[str, ...]
    metric_text: str
    skills: tuple[str, ...]
    text: str


class GoldenGroup(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    profile_id: str
    kind: str
    title: str
    org: str
    period: str


class GoldenProfile(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    email: str
    headline: str
    family: str
    groups: tuple[GoldenGroup, ...]
    facts: tuple[GoldenFact, ...]


class GoldenRequirement(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    jd_id: str
    text: str
    importance: Literal["must", "nice"]
    mentions: int
    skills: tuple[str, ...]


class GoldenJD(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    title: str
    company: str
    family: str
    seniority: str
    requirements: tuple[GoldenRequirement, ...]


class RelevanceLabel(BaseModel):
    model_config = ConfigDict(frozen=True)

    fact_id: int
    requirement_id: str
    annotator_1: int
    annotator_2: int
    label: int
    note: str = ""


class GoldenRewriteCandidate(BaseModel):
    model_config = ConfigDict(frozen=True)

    text: str
    is_valid: bool
    seeded_violation: str = ""  # e.g., "invented_number", "invented_tool", "weak_verb", "length"


class GoldenRewriteCase(BaseModel):
    model_config = ConfigDict(frozen=True)

    fact_id: int
    fact_text: str
    fact_verb: str
    tools: tuple[str, ...]
    lines: int
    candidates: tuple[GoldenRewriteCandidate, ...]


class GoldenDataset(BaseModel):
    model_config = ConfigDict(frozen=True)

    profiles: tuple[GoldenProfile, ...]
    jobs: tuple[GoldenJD, ...]
    labels: tuple[RelevanceLabel, ...]
    rewrites: tuple[GoldenRewriteCase, ...]

    def fact_by_id(self, fact_id: int) -> GoldenFact:
        for p in self.profiles:
            for f in p.facts:
                if f.id == fact_id:
                    return f
        raise KeyError(f"Fact {fact_id} not found")

    def requirement_by_id(self, req_id: str) -> GoldenRequirement:
        for j in self.jobs:
            for r in j.requirements:
                if r.id == req_id:
                    return r
        raise KeyError(f"Requirement {req_id} not found")

    def job_by_id(self, job_id: str) -> GoldenJD:
        for j in self.jobs:
            if j.id == job_id:
                return j
        raise KeyError(f"Job {job_id} not found")

    def profile_by_id(self, profile_id: str) -> GoldenProfile:
        for p in self.profiles:
            if p.id == profile_id:
                return p
        raise KeyError(f"Profile {profile_id} not found")


def load_golden_dataset(directory: Path = GOLDEN_DIR) -> GoldenDataset:
    profiles_raw = yaml.safe_load((directory / "profiles.yaml").read_text(encoding="utf-8"))
    jobs_raw = yaml.safe_load((directory / "jobs.yaml").read_text(encoding="utf-8"))
    labels_raw = yaml.safe_load((directory / "labels.yaml").read_text(encoding="utf-8"))
    rewrites_raw = yaml.safe_load((directory / "rewrites.yaml").read_text(encoding="utf-8"))

    profiles = tuple(GoldenProfile.model_validate(p) for p in profiles_raw["profiles"])
    jobs = tuple(GoldenJD.model_validate(j) for j in jobs_raw["jobs"])
    labels = tuple(RelevanceLabel.model_validate(item) for item in labels_raw["labels"])
    rewrites = tuple(GoldenRewriteCase.model_validate(r) for r in rewrites_raw["rewrites"])

    return GoldenDataset(profiles=profiles, jobs=jobs, labels=labels, rewrites=rewrites)


def load_or_compute_embeddings(
    dataset: GoldenDataset,
    embedder: EmbeddingProvider | None = None,
    directory: Path = GOLDEN_DIR,
    force_recompute: bool = False,
) -> tuple[dict[int, FloatArray], dict[str, FloatArray]]:
    """Loads precomputed MiniLM embeddings or computes and persists them if missing."""
    cache_file = directory / "embeddings.npz"
    if cache_file.exists() and not force_recompute:
        data = np.load(cache_file)
        fact_embs = {int(k.split("_")[1]): data[k] for k in data.files if k.startswith("fact_")}
        req_embs = {k[4:]: data[k] for k in data.files if k.startswith("req_")}
        return fact_embs, req_embs

    if embedder is None:
        from apps.api.embeddings import MiniLMEmbedder

        embedder = MiniLMEmbedder("sentence-transformers/all-MiniLM-L6-v2")

    facts = [f for p in dataset.profiles for f in p.facts]
    fact_texts = [f.text for f in facts]
    fact_vectors = embedder.embed(fact_texts)
    fact_embs = {f.id: fact_vectors[i] for i, f in enumerate(facts)}

    reqs = [r for j in dataset.jobs for r in j.requirements]
    req_texts = [" ".join((r.text, *r.skills)) for r in reqs]
    req_vectors = embedder.embed(req_texts)
    req_embs = {r.id: req_vectors[i] for i, r in enumerate(reqs)}

    # Save to npz cache
    np_dict = {f"fact_{fid}": vec for fid, vec in fact_embs.items()}
    np_dict.update({f"req_{rid}": vec for rid, vec in req_embs.items()})
    np.savez_compressed(cache_file, **np_dict)

    return fact_embs, req_embs
