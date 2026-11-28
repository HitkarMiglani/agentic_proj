# REVIEW.md — Independent review of the document set (run 1)

Reviewer role per Prompt 8. Input: DIRECTION.md (draft), SPEC.md, ENGINEERING.md, DESIGN.md, AGENTS.md, BACKLOG.md, LOG.md, Plan v3.0. No code exists, so check 8 has no subject. Date: 2026-11-28.

Note on independence: this review was produced in the same session as the documents. Rerun this prompt in a fresh context before treating the verdict as final.

## Findings

| Severity | Check | Location | Quote | Problem | Suggested fix |
| --- | --- | --- | --- | --- | --- |
| Blocker | 3 | DIRECTION.md header | "DRAFT for human approval" | Human-owned file not yet approved; all downstream documents rest on defaults Q1–Q8 | Human answers E-8 |
| Major | 2 | Plan Appendix A vs Plan §8.2 code; SPEC R-8 | "G_max … 6" / "g_max=3" | Two Plan values for one parameter | Human answers E-1; then update params.yaml and the reference default |
| Major | 2 | Plan F-15 rationale vs §12.4; SPEC OQ-5 | "Because μ > 1 ≥ w_k" / "try {1, 2, 4}" | Grid includes a value that voids the stated guarantee | Human answers E-5 |
| Major | 6 | AGENTS.md §2 | "UNVERIFIED: the repo does not exist yet" | Commands not run; violates Prompt 5 rule | T-1 runs and replaces the banner (already planned) |
| Major | 3 | ENGINEERING §3, LOG D-10 | "Additions required by SPEC" | Schema additions require a Plan PR (C-3); not yet approved | Human answers E-7 before T-3 merges |
| Minor | 6 | SPEC R-2 AC4, R-10 AC2, R-18 AC1 | "within 2 s", "≤ 10 s p95", "≤ 10 minutes" | Numbers chosen by agent, not from Plan or human | Already labelled ASSUMPTION A-1, A-3, A-4; confirm at M-1/M-3 |
| Minor | 6 | ENGINEERING §8 | "engine ≥ 90% lines" | Agent-chosen threshold | Labelled ASSUMPTION; keep or adjust in a D- entry |
| Minor | 3 | DESIGN §4 | "font Inter, fallback system-ui" | A web font is a runtime asset not listed in C-2 | Log a D- entry choosing system-ui only, or bundle Inter under its OFL licence as a dev-approved asset |
| Minor | 1 | DESIGN §5 | "BulletCard is used by SC-6 only" | Component rule requires ≥ 2 screens | Inline into SC-6 until a second use appears |
| Minor | 3 | SPEC N-7, DESIGN §7 | "WCAG 2.2 AA. ASSUMPTION" | Target not in DIRECTION | Human confirms A-5 (add to DIRECTION Constraints if accepted) |
| Minor | 9 | BACKLOG T-19, T-21 | "Skills and top-K lines are 0 until T-22/T-23" | M-2 exit "PDF is 1 page" runs without fit loop (T-26 in M-3); overflow possible | Make M-2 fixtures exclude skills/top-K sections, or move T-26 into M-2 |
| Minor | 1 | BACKLOG T-41 | "Traces to: G-1 to G-7" | Task traces to goals, not requirements | Accept: release report is a governance task; or trace to R-21 |
| Minor | 4 | SPEC R-14 | "pdftotext output contains every bullet" | Verifies text recovery, not ATS parsing in real ATS products | Accept for v1; note in R-14 "Wrong if" (already present) |
| Minor | 6 | DIRECTION Glossary | "Golden set … 20 profiles × 10 JDs" | Glossary embeds a count that can change | Keep; it matches Plan §12.3 |

## Checks run and evidence

1. Traceability: compared SPEC Traceability table with Goals G-1 to G-7 (all have R-); BACKLOG §5 lists tasks for all 23 R- (script check: 0 missing); every DESIGN screen has a Traces value.
2. Contradictions: found two in the Plan (G_max, μ grid). Compared timeouts (SPEC 30 s vs DESIGN SC-5 30 s: consistent), gap labels (SPEC R-9 vs DESIGN §6: consistent), weights example (R-6 AC1 recomputed: 0.3636/0.4545/0.1818).
3. Direction fit: no document enters a Non-goal; no queue added (D-9); no spend assumed; cloud LLM off by default (D-5).
4. Testability: each AC has a value or a binary outcome; R-21 AC2 recomputed (32/50 → 0.501).
5. Slop: searched for "robust", "seamless", "leverage", "ensure": 0 occurrences in the seven documents.
6. Invention: agent-chosen numbers listed above, all labelled ASSUMPTION.
7. Staleness: no superseded items yet.
8. Code vs documents: no code.
9. Dependencies: script confirmed every task depends only on lower-numbered tasks; no cycles.

## Verdict

ESCALATE. Human decisions needed: E-8 (approve DIRECTION.md), E-1 (G_max), E-5 (μ grid), E-7 (Plan PR). After answers, REVISE: DIRECTION.md (human), SPEC.md (OQ-1, OQ-5), DESIGN.md (font, BulletCard), BACKLOG.md (M-2 fit risk).
