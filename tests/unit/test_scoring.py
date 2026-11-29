import numpy as np
import pytest

from engine.models import Importance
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
from engine.taxonomy import canon
from engine.text import fact_text
from engine.weights import base_weights, normalised_weights
from tests.conftest import make_requirement, unit


def test_weights_example_from_plan(params) -> None:  # F-04, F-05
    reqs = (
        make_requirement("a"),
        make_requirement("b", mentions=3),
        make_requirement("c", Importance.NICE),
    )
    w = normalised_weights(base_weights(reqs, params))
    assert w.tolist() == pytest.approx([0.3636, 0.4545, 0.1818], abs=1e-4)
    assert w.sum() == pytest.approx(1.0)


def test_calibrated_cosine_clamps_below_baseline() -> None:  # F-06
    out = calibrated_cosine(np.array([0.1, 0.2, 0.6, 1.0]), c0=0.2)
    assert out.tolist() == pytest.approx([0.0, 0.0, 0.5, 1.0])


def test_cosine_matrix_handles_zero_vector() -> None:  # F-01
    out = cosine_matrix(np.array([[1.0, 0.0], [0.0, 0.0]]), np.array([[1.0, 1.0]]))
    assert out[:, 0].tolist() == pytest.approx([2**-0.5, 0.0])


def test_bm25_requirement_matching_nothing_is_zero_without_error() -> None:  # F-08
    facts = [["python", "api"], ["docker", "deploy"], ["sql", "reports"]]
    out = normalised_bm25(facts, [["haskell"]], k1=1.5, b=0.75)
    assert out.tolist() == [[0.0], [0.0], [0.0]]


def test_bm25_column_normalised_to_one() -> None:  # F-07, F-08
    facts = [
        ["python", "python", "api"],
        ["python", "a", "b", "c", "d"],
        ["docker", "deploy"],
        ["sql", "reports"],
        ["react", "ui"],
        ["go", "cli"],
    ]
    out = normalised_bm25(facts, [["python"]], k1=1.5, b=0.75)
    assert out[0, 0] == pytest.approx(1.0)
    assert 0.0 < out[1, 0] < 1.0
    assert out[2:, 0].tolist() == [0.0, 0.0, 0.0, 0.0]


def test_bm25_with_no_facts_returns_empty_matrix() -> None:
    assert normalised_bm25([], [["python"]], 1.5, 0.75).shape == (0, 1)


def test_tag_match_and_fusion() -> None:  # F-09, F-10
    tag = tag_match([frozenset({1}), frozenset()], [(1,), (2,)])
    assert tag.tolist() == [[1.0, 0.0], [0.0, 0.0]]
    bm25 = np.array([[0.0, 1.0], [0.5, 0.0]])
    cal = np.array([[0.0, 0.5], [1.0, 0.0]])
    fused = fused_score(tag, bm25, cal, beta=0.4)
    assert fused.ravel().tolist() == pytest.approx([1.0, 0.7, 0.8, 0.0])


def test_coverage_indicator_and_relevance() -> None:  # F-11, F-12
    s = np.array([[0.5, 0.49], [0.2, 1.0]])
    assert coverage_indicator(s, 0.5).tolist() == [[True, False], [False, True]]
    assert fact_relevance(s, np.array([0.75, 0.25])).tolist() == pytest.approx([0.4975, 0.4])


def test_duplicate_pair_at_095_is_reported_and_distinct_pair_is_not() -> None:
    a = unit(1.0, 0.0)
    near = unit(np.cos(np.arccos(0.95)), np.sin(np.arccos(0.95)))
    far = unit(0.0, 1.0)
    assert duplicate_pairs(np.stack([a, near, far]), 0.92) == ((0, 1),)


def test_canon_resolves_alias_and_typo_and_rejects_unknown(taxonomy, params) -> None:  # F-03
    table = taxonomy.alias_to_slug
    assert canon("k8s", table, params.alias_fuzzy_ratio) == "kubernetes"
    assert canon("Kubernets", table, params.alias_fuzzy_ratio) == "kubernetes"
    assert canon("Kuberentes", table, params.alias_fuzzy_ratio) is None  # ratio 90 < 92
    assert canon("haskell", table, params.alias_fuzzy_ratio) is None


def test_fact_text_follows_f02() -> None:
    assert fact_text("built", "an API", "with caching", ["Redis"], "p95 -40%") == (
        "built an API with caching using Redis. p95 -40%"
    )
    assert fact_text("led", "a migration", "", [], "") == "led a migration."
