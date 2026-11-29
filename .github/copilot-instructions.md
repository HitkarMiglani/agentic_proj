# Copilot instructions — KnapResume

Design patterns and code quality come first. If a change is faster but breaks a rule below, take the slower route or ask.

Sources of truth: `docs/BUILD_PLAN.md` (order of work), `docs/KnapResume_v3_Technical_System_Design.md` (architecture, stack), the Build Plan `.docx` (formulas F-01–F-24, parameters). If code and these disagree, stop and ask.

## Architecture rules (never break)

1. **Functional core / imperative shell.** `engine/` is pure: no DB, network, filesystem, env or clock. All I/O lives in `apps/api/`. Enforce with import-linter.
2. **Selection is deterministic code.** The LLM only extracts JD requirements and rephrases already-selected facts. It never decides what goes on the page.
3. **Only stored facts appear.** Every number, tool and verb strength in a rewrite is checked by validators V1–V4. If all candidates fail, fall back to the stored canonical text.
4. **Pipeline of typed stages.** Score → Skills & Top-K → ILP → Rewrite & Validate → Render & Fit. Each stage is a function taking and returning immutable Pydantic models or NumPy arrays.
5. **Ports and adapters.** `engine/` takes plain data or `Protocol`s. `LLMClient`, `PdfRenderer`, `EmbeddingProvider` and repositories are adapters in `apps/api/`.
6. **Candidate-scoped repositories.** Never query candidate data from a route directly. Repositories always filter by `candidate_id`. Row-level security is the second guard.
7. **LLM calls go through one gateway** with typed output (`instructor`), timeout, bounded concurrency and fallback. Wrap untrusted JD text as data: `<JOB_POSTING>…</JOB_POSTING>`.
8. **No magic numbers.** Every constant from Appendix A comes from `config/params.yaml` through a frozen Pydantic model. Only β and μ are ever tuned.
9. **Determinism.** Sort facts by `(group_id, fact_id)` before building matrices. No iteration over sets or unordered query results into the ILP.
10. **No content in logs.** Log phase, duration and counts only. Never fact text, JD text, name, email or phone.
11. **Backend before UI.** Do not start `apps/web` until the backend end-to-end API test passes. The UI holds no scoring or selection logic.

## Code quality

- Smallest change that solves the task. No speculative abstractions, flags or layers. Add a pattern only when two real uses exist.
- One function per formula, named after the quantity (`fused_score`, `line_cost`), with a `# F-xx` tag and a unit test using a hand-computed case.
- Python 3.12, full type hints, `mypy --strict` clean, ruff clean. Domain errors subclass `KnapError` with a stable `code`. No bare `except`.
- Functions do one thing. Prefer early returns over nesting. No dead code, no commented-out code, no copy-pasted blocks.
- Comments only to explain why. Never restate the code.
- Names are specific. No `utils`, `helper`, `data`, `manager`.
- Never use real candidate data in tests or fixtures. Use synthetic data.
- Subprocesses (`typst`, `pdftotext`): argument list, `shell=False`, temp dir, timeout. Never interpolate user text into commands.
- Dependencies: only those in the system design. Anything new needs approval first.

## Testing

- Write the test from the acceptance criterion first and watch it fail.
- Property tests (hypothesis) for ILP constraints, determinism under shuffled input, weights summing to 1, and fallback text passing V1–V4.
- Integration tests use a real Postgres container, including isolation tests between two candidates.
- A test must fail if the feature breaks. No tests without assertions or that only restate the implementation.
- Run the smallest relevant test target first, then the full suite before finishing.

## Workflow

- Follow the stage order in `docs/BUILD_PLAN.md`. A stage is done only when its "done when" check passes.
- Do not move to the next phase until its gate passes.
- Conventional Commits: `type(scope): summary`. One stage per commit where possible.
- Stop and ask before: adding a runtime dependency, changing a formula or parameter value, changing the schema in a way that conflicts with the Plan, spending money, or sending real candidate data to a cloud LLM.
- When a rule here conflicts with a request, say so and ask which wins.
