from collections.abc import Callable, Mapping
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from engine.params import Params


@dataclass(frozen=True)
class RenderResult:
    pages: int
    measured_lines: Mapping[int, int]  # fact index -> lines actually used


@dataclass(frozen=True)
class FitResult:
    selection: tuple[int, ...]
    pages: int
    iterations: int
    dropped: tuple[int, ...]


Solve = Callable[[NDArray[np.int64], int], tuple[int, ...]]
Render = Callable[[tuple[int, ...]], RenderResult]


def fit_to_page(
    solve: Solve,
    render: Render,
    line_costs: NDArray[np.int64],
    budget: int,
    relevance: NDArray[np.float64],
    pins: frozenset[int],
    params: Params,
) -> FitResult:
    """F-22: re-solve with measured line costs up to N times, then greedily drop low R_j / c_j."""
    costs = line_costs.copy()
    selection: tuple[int, ...] = ()
    result = RenderResult(pages=0, measured_lines={})
    for iteration in range(1, params.fit_loop_iterations + 1):
        selection = solve(costs, budget)
        result = render(selection)
        if result.pages <= 1:
            return FitResult(selection, result.pages, iteration, ())
        for j in selection:
            costs[j] = result.measured_lines.get(j, costs[j])
        budget -= 1

    remaining = list(selection)
    dropped: list[int] = []
    while result.pages > 1 and remaining:
        victim = min(remaining, key=lambda j: (j in pins, relevance[j] / costs[j], -j))
        remaining.remove(victim)
        dropped.append(victim)
        result = render(tuple(remaining))
    return FitResult(tuple(remaining), result.pages, params.fit_loop_iterations, tuple(dropped))
