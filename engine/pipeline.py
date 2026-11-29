from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from engine.ilp import IlpInput, solve_selection
from engine.layout import Solve
from engine.models import Fact, Importance, ParsedJD
from engine.params import Params
from engine.scoring import (
    calibrated_cosine,
    cosine_matrix,
    coverage_indicator,
    duplicate_pairs,
    fact_relevance,
    fused_score,
    normalised_bm25,
    tag_match,
)
from engine.text import tokenize
from engine.weights import base_weights, normalised_weights

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class Scores:
    weights: FloatArray
    tag: FloatArray
    bm25: FloatArray
    calibrated: FloatArray
    fused: FloatArray
    covers: NDArray[np.bool_]
    relevance: FloatArray


def canonical_facts(facts: Sequence[Fact]) -> tuple[Fact, ...]:
    """Fixed (group_id, id) order so matrices never depend on input or query order."""
    return tuple(sorted(facts, key=lambda f: (f.group_id, f.id)))


def score_facts(
    facts: tuple[Fact, ...],
    fact_embeddings: FloatArray,
    jd: ParsedJD,
    requirement_embeddings: FloatArray,
    params: Params,
) -> Scores:
    """F-04..F-12 for facts already sorted by (group_id, id)."""
    weights = normalised_weights(base_weights(jd.requirements, params))
    calibrated = calibrated_cosine(
        cosine_matrix(fact_embeddings, requirement_embeddings), params.c0
    )
    queries = [tokenize(" ".join((r.text, *r.skills))) for r in jd.requirements]
    bm25 = normalised_bm25(
        [tokenize(f.text) for f in facts], queries, params.bm25_k1, params.bm25_b
    )
    tag = tag_match([f.skill_ids for f in facts], [r.skill_ids for r in jd.requirements])
    fused = fused_score(tag, bm25, calibrated, params.beta)
    return Scores(
        weights=weights,
        tag=tag,
        bm25=bm25,
        calibrated=calibrated,
        fused=fused,
        covers=coverage_indicator(fused, params.theta),
        relevance=fact_relevance(fused, weights),
    )


def build_solver(
    facts: tuple[Fact, ...],
    fact_embeddings: FloatArray,
    jd: ParsedJD,
    scores: Scores,
    pins: frozenset[int],
    excludes: frozenset[int],
    params: Params,
) -> Solve:
    """Returns solve(line_costs, budget) -> selected fact indices; all other inputs are fixed."""
    group_ids = sorted({f.group_id for f in facts})
    group_index = {g: i for i, g in enumerate(group_ids)}
    group_of = np.array([group_index[f.group_id] for f in facts], dtype=np.int64)
    header_cost = np.full(len(group_ids), params.group_header_lines, dtype=np.int64)
    must = np.array([r.importance is Importance.MUST for r in jd.requirements])
    pairs = duplicate_pairs(fact_embeddings, params.duplicate_threshold) if len(facts) else ()

    def solve(line_costs: NDArray[np.int64], budget: int) -> tuple[int, ...]:
        return solve_selection(
            IlpInput(
                weights=scores.weights,
                must=must,
                covers=scores.covers,
                relevance=scores.relevance,
                line_cost=line_costs,
                group_of=group_of,
                header_cost=header_cost,
                duplicate_pairs=pairs,
                pins=pins,
                excludes=excludes,
                budget=budget,
                max_per_group=params.bullets_per_group,
                max_groups=params.g_max,
                epsilon=params.epsilon,
                mu=params.mu,
            )
        )

    return solve
