import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from engine.errors import InfeasibleSelection
from engine.ilp import IlpInput, solve_selection
from engine.layout import RenderResult, fit_to_page
from engine.models import SectionItem
from engine.pipeline import build_solver, canonical_facts, score_facts
from engine.selection import (
    DROPPED,
    NO_FACT,
    coverage_report,
    line_budget,
    line_cost,
    ordered_skills,
    top_k_items,
)
from tests.conftest import make_fact, make_jd, make_requirement, unit


def spec(**over: object) -> IlpInput:
    base = {
        "weights": np.array([0.6, 0.4]),
        "must": np.array([False, False]),
        "covers": np.array([[True, False], [False, True], [True, False]]),
        "relevance": np.array([0.5, 0.4, 0.6]),
        "line_cost": np.array([1, 1, 1], dtype=np.int64),
        "group_of": np.array([0, 0, 1], dtype=np.int64),
        "header_cost": np.array([1, 1], dtype=np.int64),
        "duplicate_pairs": (),
        "pins": frozenset(),
        "excludes": frozenset(),
        "budget": 10,
        "max_per_group": 4,
        "max_groups": 6,
        "epsilon": 0.01,
        "mu": 2.0,
    }
    base.update(over)
    return IlpInput(**base)  # type: ignore[arg-type]


def test_line_cost_caps_at_two_and_rounds_up(params) -> None:  # F-13
    assert line_cost(50, 50, params) == 1
    assert line_cost(95, 20, params) == 2  # ceil(95*1.1/100)
    assert line_cost(400, 10, params) == 2


def test_line_budget_matches_hand_calculation() -> None:  # F-14
    assert line_budget(56, 10, 4, 3) == 39


def test_coverage_of_two_covered_requirements_is_75_percent() -> None:  # F-16
    weights = np.array([0.45, 0.30, 0.25])
    covers = np.array([[True, True, False], [False, False, True]])
    report = coverage_report(weights, covers, selected=[0])
    assert report.percent == 75.0
    assert [(g.requirement_index, g.reason) for g in report.gaps] == [(2, DROPPED)]
    assert coverage_report(weights, np.array([[True, True, False]]), [0]).gaps[0].reason == NO_FACT


def test_skills_ordered_by_family_demand_count_then_name(taxonomy) -> None:  # F-20
    reqs = (make_requirement("Go", skill_ids=(2,)), make_requirement("Python", skill_ids=(1,)))
    lines = ordered_skills(
        {"python": 1, "go": 1, "java": 5, "docker": 1},
        reqs,
        np.array([0.3, 0.7]),
        "backend",
        taxonomy,
        {1: "python", 2: "go"},
    )
    assert [(ln.group, ln.names) for ln in lines] == [
        ("languages", ("Python", "Go", "Java")),
        ("devops", ("Docker",)),
    ]


def test_top_k_respects_k_minimum_score_and_section() -> None:  # F-21
    items = [
        SectionItem(id=1, section="publication", text="a"),
        SectionItem(id=2, section="publication", text="b"),
        SectionItem(id=3, section="publication", text="c"),
        SectionItem(id=4, section="certificate", text="d"),
    ]
    picked = top_k_items(items, np.array([0.5, 0.9, 0.1, 1.0]), "publication", 2, 0.2)
    assert [i.id for i in picked] == [2, 1]


def test_ilp_picks_the_bullets_that_cover_requirements() -> None:
    assert solve_selection(spec(budget=2, header_cost=np.array([0, 0], dtype=np.int64))) == (1, 2)


def test_ilp_pin_and_exclude_are_honoured() -> None:
    assert 0 in solve_selection(spec(pins=frozenset({0})))
    assert 2 not in solve_selection(spec(excludes=frozenset({2})))


def test_ilp_duplicate_pair_never_selected_together() -> None:
    out = solve_selection(spec(duplicate_pairs=((0, 2),), pins=frozenset({0})))
    assert not {0, 2} <= set(out)


def test_ilp_infeasible_pins_give_clear_message() -> None:
    with pytest.raises(InfeasibleSelection, match="Pinned bullets need 3 lines but only 2"):
        solve_selection(
            spec(budget=2, pins=frozenset({0, 1}), header_cost=np.array([1, 1], dtype=np.int64))
        )
    with pytest.raises(InfeasibleSelection, match="both pinned and excluded"):
        solve_selection(spec(pins=frozenset({0}), excludes=frozenset({0})))


def test_ilp_must_have_penalty_forces_coverage_over_relevance() -> None:
    covers = np.array([[True, False], [False, True]])
    out = solve_selection(
        spec(
            weights=np.array([0.1, 0.9]),
            must=np.array([True, False]),
            covers=covers,
            relevance=np.array([0.0, 1.0]),
            line_cost=np.array([1, 1], dtype=np.int64),
            group_of=np.array([0, 0], dtype=np.int64),
            header_cost=np.array([1], dtype=np.int64),
            budget=2,
            mu=2.0,
        )
    )
    assert out == (0, 1) or out == (0,) or out == (1,)
    assert 0 in out  # uncovered must-have costs mu=2.0, more than the 0.9 it would free


@st.composite
def ilp_cases(draw: st.DrawFn) -> IlpInput:
    n_facts = draw(st.integers(2, 10))
    n_reqs = draw(st.integers(1, 5))
    n_groups = draw(st.integers(1, 4))
    covers = np.array(
        draw(
            st.lists(
                st.lists(st.booleans(), min_size=n_reqs, max_size=n_reqs),
                min_size=n_facts,
                max_size=n_facts,
            )
        )
    )
    raw = np.array(draw(st.lists(st.floats(0.1, 1.0), min_size=n_reqs, max_size=n_reqs)))
    pairs = draw(
        st.sets(
            st.tuples(st.integers(0, n_facts - 1), st.integers(0, n_facts - 1)).filter(
                lambda p: p[0] < p[1]
            ),
            max_size=3,
        )
    )
    return IlpInput(
        weights=raw / raw.sum(),
        must=np.array(draw(st.lists(st.booleans(), min_size=n_reqs, max_size=n_reqs))),
        covers=covers,
        relevance=np.array(draw(st.lists(st.floats(0, 1), min_size=n_facts, max_size=n_facts))),
        line_cost=np.array(
            draw(st.lists(st.integers(1, 2), min_size=n_facts, max_size=n_facts)), dtype=np.int64
        ),
        group_of=np.array(
            draw(st.lists(st.integers(0, n_groups - 1), min_size=n_facts, max_size=n_facts)),
            dtype=np.int64,
        ),
        header_cost=np.ones(n_groups, dtype=np.int64),
        duplicate_pairs=tuple(sorted(pairs)),
        pins=frozenset(),
        excludes=frozenset(draw(st.sets(st.integers(0, n_facts - 1), max_size=2))),
        budget=draw(st.integers(0, 12)),
        max_per_group=draw(st.integers(1, 4)),
        max_groups=draw(st.integers(1, 3)),
        epsilon=0.01,
        mu=2.0,
    )


@settings(max_examples=60, deadline=None)
@given(ilp_cases())
def test_ilp_constraints_hold_for_random_instances(case: IlpInput) -> None:
    chosen = set(solve_selection(case))
    groups = {int(case.group_of[j]) for j in chosen}
    assert len(groups) <= case.max_groups
    for g in groups:
        assert sum(int(case.group_of[j]) == g for j in chosen) <= case.max_per_group
    assert (
        sum(int(case.line_cost[j]) for j in chosen) + sum(int(case.header_cost[g]) for g in groups)
        <= case.budget
    )
    assert not any(i in chosen and j in chosen for i, j in case.duplicate_pairs)
    assert not chosen & case.excludes
    assert solve_selection(case) == tuple(sorted(chosen))


def test_selection_is_identical_under_shuffled_fact_order(params) -> None:
    rng = np.random.default_rng(7)
    facts = [
        make_fact(i, i % 3, f"built service number {i} with python and sql") for i in range(1, 10)
    ]
    embeddings = {f.id: unit(*rng.random(8) + 0.1) for f in facts}
    jd = make_jd(make_requirement("python services"), make_requirement("sql reporting"))
    req_emb = np.stack([unit(*rng.random(8) + 0.1) for _ in jd.requirements])

    def run(order: list) -> tuple[int, ...]:
        ordered = canonical_facts(order)
        emb = np.stack([embeddings[f.id] for f in ordered])
        scores = score_facts(ordered, emb, jd, req_emb, params)
        solve = build_solver(ordered, emb, jd, scores, frozenset(), frozenset(), params)
        costs = np.ones(len(ordered), dtype=np.int64)
        return tuple(ordered[j].id for j in solve(costs, 6))

    shuffled = list(facts)
    np.random.default_rng(1).shuffle(shuffled)
    assert run(facts) == run(shuffled)


def test_fit_loop_resolves_with_measured_costs_then_ends_on_one_page(params) -> None:
    def solve(costs: np.ndarray, budget: int) -> tuple[int, ...]:
        chosen, used = [], 0
        for j in range(len(costs)):
            if used + costs[j] <= budget:
                chosen.append(j)
                used += int(costs[j])
        return tuple(chosen)

    def render(selection: tuple[int, ...]) -> RenderResult:
        return RenderResult(
            pages=1 if sum(3 for _ in selection) <= 9 else 2,
            measured_lines={j: 3 for j in selection},
        )

    result = fit_to_page(
        solve, render, np.ones(6, dtype=np.int64), 6, np.ones(6), frozenset(), params
    )
    assert result.pages == 1


def test_fit_loop_greedy_drop_removes_lowest_value_per_line_and_keeps_pins(params) -> None:
    def solve(costs: np.ndarray, budget: int) -> tuple[int, ...]:
        return (0, 1, 2, 3)

    def render(selection: tuple[int, ...]) -> RenderResult:
        return RenderResult(pages=1 if len(selection) <= 2 else 2, measured_lines={})

    result = fit_to_page(
        solve,
        render,
        np.ones(4, dtype=np.int64),
        4,
        np.array([0.1, 0.9, 0.5, 0.2]),
        frozenset({0}),
        params,
    )
    assert result.pages == 1
    assert set(result.selection) == {0, 1}
    assert result.dropped == (3, 2)
