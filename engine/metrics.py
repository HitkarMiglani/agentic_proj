import math
from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


def dcg_at_k(relevances: Sequence[float] | NDArray[np.float64], k: int = 8) -> float:
    """Discounted Cumulative Gain at rank K."""
    if k <= 0:
        return 0.0
    top = relevances[:k]
    if len(top) == 0:
        return 0.0
    gains = np.array([float(2.0**float(r) - 1.0) for r in top], dtype=np.float64)
    discounts = np.log2(np.arange(2, len(top) + 2, dtype=np.float64))
    return float(np.sum(gains / discounts))


def ndcg_at_k(relevances: Sequence[float] | NDArray[np.float64], k: int = 8) -> float:
    """F-23: DCG@K = sum_{i=1..K} (2^{rel_i} - 1) / log2(i + 1); NDCG@K = DCG@K / IDCG@K."""
    actual_dcg = dcg_at_k(relevances, k)
    if actual_dcg <= 0.0:
        return 0.0
    ideal = sorted((float(r) for r in relevances), reverse=True)
    ideal_dcg = dcg_at_k(ideal, k)
    if ideal_dcg <= 0.0:
        return 0.0
    return float(actual_dcg / ideal_dcg)


def recall_at_k(
    relevances: Sequence[float] | NDArray[np.float64],
    total_relevant: int,
    k: int = 10,
    min_relevant: float = 1.0,
) -> float:
    """Recall@K: fraction of relevant items (rel >= min_rel) retrieved in the top K positions."""
    if total_relevant <= 0:
        return 1.0
    if k <= 0:
        return 0.0
    top = relevances[:k]
    hits = sum(1 for r in top if float(r) >= min_relevant)
    return float(min(1.0, hits / total_relevant))


def wilson_interval(wins: int, n: int, z: float = 1.96) -> tuple[float, tuple[float, float]]:
    """F-24: p_hat = wins / n; CI = [p_hat + z^2/2n +- z*sqrt(p_hat(1-p_hat)/n + z^2/4n^2)] / (1 + z^2/n)."""
    if n <= 0:
        return 0.0, (0.0, 0.0)
    p_hat = float(wins) / float(n)
    denom = 1.0 + (z * z) / float(n)
    center = (p_hat + (z * z) / (2.0 * float(n))) / denom
    variance_term = (p_hat * (1.0 - p_hat)) / float(n) + (z * z) / (4.0 * float(n) * float(n))
    margin = (z * math.sqrt(max(0.0, variance_term))) / denom
    lower = max(0.0, center - margin)
    upper = min(1.0, center + margin)
    return p_hat, (lower, upper)
