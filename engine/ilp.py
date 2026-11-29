from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix

from engine.errors import InfeasibleSelection

FloatArray = NDArray[np.float64]

_TIME_LIMIT_S = 10.0


@dataclass(frozen=True)
class IlpInput:
    weights: FloatArray  # w_k
    must: NDArray[np.bool_]  # k is a must-have
    covers: NDArray[np.bool_]  # a_jk, shape (J, K)
    relevance: FloatArray  # R_j
    line_cost: NDArray[np.int64]  # c_j
    group_of: NDArray[np.int64]  # group index per fact, 0..G-1
    header_cost: NDArray[np.int64]  # h_g
    duplicate_pairs: tuple[tuple[int, int], ...]
    pins: frozenset[int]
    excludes: frozenset[int]
    budget: int  # L
    max_per_group: int  # N
    max_groups: int  # G_max
    epsilon: float
    mu: float


def _diagnose(spec: IlpInput) -> str:
    pinned = sorted(spec.pins)
    if spec.pins & spec.excludes:
        return "A bullet is both pinned and excluded."
    pinned_cost = int(sum(spec.line_cost[j] for j in pinned))
    pinned_headers = int(sum(spec.header_cost[g] for g in {int(spec.group_of[j]) for j in pinned}))
    if pinned_cost + pinned_headers > spec.budget:
        return (
            f"Pinned bullets need {pinned_cost + pinned_headers} lines "
            f"but only {spec.budget} are available."
        )
    if any(i in spec.pins and j in spec.pins for i, j in spec.duplicate_pairs):
        return "Two pinned bullets are near-duplicates of each other."
    per_group: dict[int, int] = {}
    for j in pinned:
        per_group[int(spec.group_of[j])] = per_group.get(int(spec.group_of[j]), 0) + 1
    if any(n > spec.max_per_group for n in per_group.values()):
        return f"More than {spec.max_per_group} bullets are pinned in one project or role."
    if len(per_group) > spec.max_groups:
        return f"Pinned bullets span more than {spec.max_groups} projects or roles."
    return "The pins and excludes cannot be satisfied together within the page budget."


def solve_selection(spec: IlpInput) -> tuple[int, ...]:
    """F-15: max sum w_k y_k + eps sum R_j x_j - mu sum m_k xi_k under the layout constraints."""
    if spec.pins & spec.excludes:
        raise InfeasibleSelection(_diagnose(spec))
    n_facts, n_reqs = spec.covers.shape
    n_groups = len(spec.header_cost)
    must_idx = [int(k) for k in np.nonzero(spec.must)[0]]
    xi_of = {k: n_facts + n_reqs + n_groups + i for i, k in enumerate(must_idx)}
    n_vars = n_facts + n_reqs + n_groups + len(must_idx)
    y0, z0 = n_facts, n_facts + n_reqs

    cost = np.zeros(n_vars)
    cost[:n_facts] = -spec.epsilon * spec.relevance
    cost[y0:z0] = -spec.weights
    for col in xi_of.values():
        cost[col] = spec.mu

    rows: list[tuple[dict[int, float], float, float]] = []
    for k in range(n_reqs):
        cover_terms = {j: -1.0 for j in np.nonzero(spec.covers[:, k])[0].tolist()}
        rows.append(({y0 + k: 1.0, **cover_terms}, -np.inf, 0.0))
    for k, col in xi_of.items():
        cover_terms = {j: 1.0 for j in np.nonzero(spec.covers[:, k])[0].tolist()}
        rows.append(({col: 1.0, **cover_terms}, 1.0, np.inf))
    for g in range(n_groups):
        members = {j: 1.0 for j in np.nonzero(spec.group_of == g)[0].tolist()}
        rows.append(({**members, z0 + g: -float(spec.max_per_group)}, -np.inf, 0.0))
    rows.append(({z0 + g: 1.0 for g in range(n_groups)}, -np.inf, float(spec.max_groups)))
    budget_terms = {j: float(spec.line_cost[j]) for j in range(n_facts)}
    budget_terms.update({z0 + g: float(spec.header_cost[g]) for g in range(n_groups)})
    rows.append((budget_terms, -np.inf, float(spec.budget)))
    for i, j in spec.duplicate_pairs:
        rows.append(({i: 1.0, j: 1.0}, -np.inf, 1.0))

    matrix = lil_matrix((len(rows), n_vars))
    lower = np.empty(len(rows))
    upper = np.empty(len(rows))
    for r, (terms, low, high) in enumerate(rows):
        for col, coef in terms.items():
            matrix[r, col] = coef
        lower[r], upper[r] = low, high

    var_lower = np.zeros(n_vars)
    var_upper = np.ones(n_vars)
    for j in spec.pins:
        var_lower[j] = 1.0
    for j in spec.excludes:
        var_upper[j] = 0.0
    integrality = np.ones(n_vars)
    integrality[n_facts + n_reqs + n_groups :] = 0

    result = milp(
        cost,
        constraints=LinearConstraint(matrix.tocsr(), lower, upper),
        bounds=Bounds(var_lower, var_upper),
        integrality=integrality,
        options={"time_limit": _TIME_LIMIT_S},
    )
    if result.x is None:
        raise InfeasibleSelection(_diagnose(spec))
    return tuple(int(j) for j in np.nonzero(result.x[:n_facts] > 0.5)[0])
