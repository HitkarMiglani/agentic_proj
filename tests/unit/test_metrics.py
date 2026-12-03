import pytest

from engine.metrics import dcg_at_k, ndcg_at_k, recall_at_k, wilson_interval


def test_dcg_and_ndcg_hand_computed() -> None:
    # F-23 hand-computed case:
    # relevances = [3, 2, 3, 0, 1, 2], K = 3
    # rel_1 = 3: (2^3 - 1) / log2(2) = 7.0 / 1.0 = 7.0
    # rel_2 = 2: (2^2 - 1) / log2(3) = 3.0 / 1.584962500721156 = 1.8927892607143721
    # rel_3 = 3: (2^3 - 1) / log2(4) = 7.0 / 2.0 = 3.5
    # DCG@3 = 7.0 + 1.8927892607143721 + 3.5 = 12.392789260714372
    # Ideal order: [3, 3, 2, 2, 1, 0]
    # ideal_1 = 3: 7.0
    # ideal_2 = 3: 7.0 / log2(3) = 4.416508275000201
    # ideal_3 = 2: 3.0 / 2.0 = 1.5
    # IDCG@3 = 7.0 + 4.416508275000201 + 1.5 = 12.916508275000201
    # NDCG@3 = 12.392789260714372 / 12.916508275000201 = 0.95945351...
    rels = [3.0, 2.0, 3.0, 0.0, 1.0, 2.0]
    dcg = dcg_at_k(rels, k=3)
    assert dcg == pytest.approx(12.39278926, abs=1e-6)
    ndcg = ndcg_at_k(rels, k=3)
    assert ndcg == pytest.approx(0.95945351, abs=1e-6)


def test_ndcg_edge_cases() -> None:
    # Perfect ranking gives 1.0
    assert ndcg_at_k([3, 2, 1, 0], k=4) == pytest.approx(1.0)
    # Empty or zero relevance gives 0.0
    assert ndcg_at_k([], k=8) == 0.0
    assert ndcg_at_k([0, 0, 0], k=8) == 0.0
    assert ndcg_at_k([3, 2], k=0) == 0.0


def test_recall_at_k_hand_computed() -> None:
    # 4 relevant facts (rel >= 1.0), top 3 contains 2 relevant facts
    rels = [2.0, 0.0, 1.0, 0.0, 3.0, 1.0]
    # top 3: [2.0, 0.0, 1.0] -> 2 hits out of 4 relevant facts -> 0.5
    assert recall_at_k(rels, total_relevant=4, k=3, min_relevant=1.0) == pytest.approx(0.5)
    # top 5: [2.0, 0.0, 1.0, 0.0, 3.0] -> 3 hits out of 4 -> 0.75
    assert recall_at_k(rels, total_relevant=4, k=5, min_relevant=1.0) == pytest.approx(0.75)
    # total_relevant = 0
    assert recall_at_k(rels, total_relevant=0, k=5) == 1.0


def test_wilson_interval_hand_computed() -> None:
    # F-24 hand-computed case:
    # wins = 35, n = 50, z = 1.96
    # p_hat = 35 / 50 = 0.70
    # CI center = 0.685734, margin = 0.123236
    # lower = 0.562498, upper = 0.808970
    p_hat, (lower, upper) = wilson_interval(wins=35, n=50, z=1.96)
    assert p_hat == pytest.approx(0.70)
    assert lower == pytest.approx(0.562498, abs=1e-4)
    assert upper == pytest.approx(0.808970, abs=1e-4)
    assert lower > 0.5  # Gate criterion: Wilson lower bound > 0.5


def test_wilson_interval_edge_cases() -> None:
    assert wilson_interval(0, 0) == (0.0, (0.0, 0.0))
    p_hat, (lower, upper) = wilson_interval(10, 10)
    assert p_hat == 1.0
    assert 0.0 <= lower <= upper <= 1.0
