from pydantic import BaseModel, ConfigDict


class Params(BaseModel):
    """Appendix A parameter registry; every field is required so a missing key fails loading."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    version: int
    beta: float
    mu: float
    c0: float
    theta: float
    epsilon: float
    bullets_per_group: int
    g_max: int
    duplicate_threshold: float
    alias_fuzzy_ratio: int
    importance_must: float
    importance_nice: float
    repetition_bonus: float
    repetition_min_mentions: int
    bm25_k1: float
    bm25_b: float
    topk_publications: int
    topk_certificates: int
    topk_achievements: int
    topk_min_score: float
    rewrite_temperature: float
    rewrite_candidates: int
    fit_loop_iterations: int
    chars_per_line: int
    lines_per_page: int
    line_cost_factor: float
    line_cost_cap: int
    group_header_lines: int
    header_lines: int
    section_heading_lines: int
    education_lines_each: int
