import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from engine.models import Requirement, SectionItem
from engine.params import Params
from engine.taxonomy import Taxonomy

FloatArray = NDArray[np.float64]


def line_cost(text_len: int, fallback_len: int, params: Params) -> int:
    """F-13: ceil(max(len) * 1.1 / CPL), capped."""
    raw = math.ceil(max(text_len, fallback_len) * params.line_cost_factor / params.chars_per_line)
    return min(max(raw, 1), params.line_cost_cap)


def line_budget(page: int, static: int, skills: int, top_k: int) -> int:
    """F-14: L = L_page - L_static - L_skills - L_topK."""
    return page - static - skills - top_k


@dataclass(frozen=True)
class SkillLine:
    group: str
    names: tuple[str, ...]


def ordered_skills(
    candidate_slugs: Mapping[str, int],
    requirements: Sequence[Requirement],
    weights: FloatArray,
    family: str,
    taxonomy: Taxonomy,
    slug_of_id: Mapping[int, str],
) -> tuple[SkillLine, ...]:
    """F-20: key(s) = (rank_family(group(s)), -W_s, -n_s, name); one line per skill group.

    `candidate_slugs` maps each skill slug the candidate holds to n_s, its fact count.
    """
    order = taxonomy.family_group_order.get(family) or taxonomy.family_group_order["default"]
    demand: dict[str, float] = {}
    for req, weight in zip(requirements, weights, strict=True):
        for skill_id in req.skill_ids:
            slug = slug_of_id[skill_id]
            demand[slug] = demand.get(slug, 0.0) + float(weight)

    def key(slug: str) -> tuple[int, float, int, str]:
        group = taxonomy.group_of(slug)
        rank = order.index(group) if group in order else len(order)
        return rank, -demand.get(slug, 0.0), -candidate_slugs[slug], taxonomy.name_of(slug)

    lines: dict[str, list[str]] = {}
    for slug in sorted(candidate_slugs, key=key):
        lines.setdefault(taxonomy.group_of(slug), []).append(taxonomy.name_of(slug))
    ranked_groups = sorted(lines, key=lambda g: order.index(g) if g in order else len(order))
    return tuple(SkillLine(g, tuple(lines[g])) for g in ranked_groups)


def skills_line_count(lines: Sequence[SkillLine], params: Params) -> int:
    if not lines:
        return 0
    wrapped = sum(
        math.ceil((len(line.group) + 2 + len(", ".join(line.names))) / params.chars_per_line)
        for line in lines
    )
    return params.section_heading_lines + wrapped


def top_k_items(
    items: Sequence[SectionItem], scores: FloatArray, section: str, k: int, min_score: float
) -> tuple[SectionItem, ...]:
    """F-21: score_i = sum_k w_k s_ik; top K items with score >= min_score (ties by id)."""
    ranked = sorted(
        ((float(scores[i]), items[i]) for i in range(len(items)) if items[i].section == section),
        key=lambda pair: (-pair[0], pair[1].id),
    )
    return tuple(item for score, item in ranked if score >= min_score)[:k]


def top_k_line_count(selected: Sequence[SectionItem], params: Params) -> int:
    if not selected:
        return 0
    sections = {item.section for item in selected}
    body = sum(
        math.ceil(len(i.text) * params.line_cost_factor / params.chars_per_line) for i in selected
    )
    return len(sections) * params.section_heading_lines + body


@dataclass(frozen=True)
class Gap:
    requirement_index: int
    reason: str


@dataclass(frozen=True)
class CoverageReport:
    percent: float
    gaps: tuple[Gap, ...]


NO_FACT = "no stored fact covers this"
DROPPED = "dropped for space"


def coverage_report(
    weights: FloatArray, covers: NDArray[np.bool_], selected: Sequence[int]
) -> CoverageReport:
    """F-16: coverage % = 100 * sum w_k y_k; gaps sorted by weight."""
    chosen = covers[list(selected)] if selected else np.zeros((0, covers.shape[1]), dtype=bool)
    covered = chosen.any(axis=0)
    percent = round(100.0 * float(weights[covered].sum()), 1)
    uncovered = [int(k) for k in np.nonzero(~covered)[0]]
    uncovered.sort(key=lambda k: (-float(weights[k]), k))
    gaps = tuple(Gap(k, DROPPED if covers[:, k].any() else NO_FACT) for k in uncovered)
    return CoverageReport(percent, gaps)
