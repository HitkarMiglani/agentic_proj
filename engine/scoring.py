from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray
from rank_bm25 import BM25Okapi

FloatArray = NDArray[np.float64]


def cosine_matrix(left: FloatArray, right: FloatArray) -> FloatArray:
    """F-01: pairwise cosine; zero vectors give 0."""
    left_norm = np.linalg.norm(left, axis=1, keepdims=True)
    right_norm = np.linalg.norm(right, axis=1, keepdims=True)
    safe_left = np.divide(left, left_norm, out=np.zeros_like(left), where=left_norm > 0)
    safe_right = np.divide(right, right_norm, out=np.zeros_like(right), where=right_norm > 0)
    return safe_left @ safe_right.T


def calibrated_cosine(cosine: FloatArray, c0: float) -> FloatArray:
    """F-06: max(0, (cos - c0) / (1 - c0))."""
    return np.maximum(0.0, (cosine - c0) / (1.0 - c0))


def normalised_bm25(
    fact_tokens: Sequence[Sequence[str]],
    query_tokens: Sequence[Sequence[str]],
    k1: float,
    b: float,
) -> FloatArray:
    """F-07 + F-08: Okapi BM25 per requirement, divided by the column maximum (0 if none)."""
    scores = np.zeros((len(fact_tokens), len(query_tokens)), dtype=np.float64)
    if not any(fact_tokens):
        return scores
    index = BM25Okapi([list(t) or [""] for t in fact_tokens], k1=k1, b=b)
    for k, query in enumerate(query_tokens):
        if query:
            scores[:, k] = np.maximum(index.get_scores(list(query)), 0.0)
    maxima = scores.max(axis=0, keepdims=True)
    return np.divide(scores, maxima, out=np.zeros_like(scores), where=maxima > 0)


def tag_match(
    fact_skill_ids: Sequence[frozenset[int]], requirement_skill_ids: Sequence[tuple[int, ...]]
) -> FloatArray:
    """F-09: 1 if any of the requirement's skills is a confirmed tag of the fact."""
    return np.array(
        [
            [1.0 if set(req) & facts else 0.0 for req in requirement_skill_ids]
            for facts in fact_skill_ids
        ],
        dtype=np.float64,
    ).reshape(len(fact_skill_ids), len(requirement_skill_ids))


def fused_score(
    tag: FloatArray, bm25: FloatArray, calibrated: FloatArray, beta: float
) -> FloatArray:
    """F-10: max(T, beta*BM + (1-beta)*calibrated cosine)."""
    return np.maximum(tag, beta * bm25 + (1.0 - beta) * calibrated)


def coverage_indicator(scores: FloatArray, theta: float) -> NDArray[np.bool_]:
    """F-11: a_jk = 1 if s_jk >= theta."""
    return scores >= theta


def fact_relevance(scores: FloatArray, weights: FloatArray) -> FloatArray:
    """F-12: R_j = sum_k w_k * s_jk."""
    return scores @ weights


def duplicate_pairs(embeddings: FloatArray, threshold: float) -> tuple[tuple[int, int], ...]:
    """F-01 applied to fact pairs: row-index pairs i < j with cosine >= threshold."""
    cosine = cosine_matrix(embeddings, embeddings)
    rows, cols = np.nonzero(np.triu(cosine >= threshold, k=1))
    return tuple(zip(rows.tolist(), cols.tolist(), strict=True))
