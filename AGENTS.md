# AGENTS.md — read this first

## 1. Project
KnapResume v1: one-page, ATS-safe, job-tailored resume from stored facts; ILP selects, LLM only extracts and phrases (DIRECTION.md Purpose).
Phase: documents drafted 2026-11-28; DIRECTION.md approved; no code yet; next milestone M-1.
Truth order: DIRECTION.md > LOG.md decisions > SPEC.md > ENGINEERING.md, DESIGN.md > AGENTS.md, BACKLOG.md > code.

## 2. Commands
UNVERIFIED: the repo does not exist yet, so none of these has been run. T-1 creates them, runs each, and replaces this banner with the date and result. Until then, do not cite them as evidence.

| Purpose | Command |
| --- | --- |
| Install | `uv sync && npm --prefix apps/web ci` |
| Start stack | `docker compose -f infra/docker-compose.yml up -d` |
| Migrate | `uv run alembic upgrade head` |
| Format check | `uv run ruff format --check . && npm --prefix apps/web run format:check` |
| Lint | `uv run ruff check . && uv run lint-imports && npm --prefix apps/web run lint` |
| Types | `uv run mypy --strict engine apps/api && npm --prefix apps/web run typecheck` |
| Unit | `uv run pytest tests/unit -q` |
| Integration | `uv run pytest tests/integration -q` |
| E2E | `npm --prefix apps/web run test:e2e` |
| Scans | `gitleaks detect --no-banner && uv run pip-audit && npm --prefix apps/web audit --omit=dev` |
| Full gate | `make gate` (runs all rows above in order, stops on first failure) |
| Eval | `uv run python -m eval.run --report eval/report.md` |

## 3. Document map
| File | Holds | Read when |
| --- | --- | --- |
| DIRECTION.md | Goals, constraints, non-goals, autonomy limits | Every session start |
| SPEC.md | R-/N- requirements with acceptance criteria | Before any task |
| ENGINEERING.md | Architecture, P- patterns, standards | Before writing code |
| DESIGN.md | Flows, tokens, components, UI done-checklist | Before any UI work |
| BACKLOG.md | M- milestones, T- tasks | To pick work |
| LOG.md | D- decisions, status, E- escalations | Before a task (active decisions in your area) and after it |
| Plan (docx v3.0) | Formulas F-01–F-24, parameters | When implementing a formula |

## 4. Task workflow
a. Pick the top unblocked `todo` task in BACKLOG.md; set it `in progress` with your agent ID.
b. Read its linked R-, P-, SC- items and active D- entries in your area.
c. Write or update tests from the acceptance criteria first; confirm they fail.
d. Implement the smallest change that passes.
e. Run `make gate`. Never hand off on red.
f. Request independent review (§5).
g. Append a status entry to LOG.md; set the task `done` with gate evidence.

## 5. Quality gates
Automated (author runs; CI re-runs on every PR):
| Gate | Pass threshold |
| --- | --- |
| Format, lint, import contracts (P-1, P-4, P-5) | 0 findings |
| Types | 0 mypy / tsc errors |
| Unit + property | 100% pass; engine line coverage ≥ 90% |
| Formula coverage (P-3) | Every F-ID in scope has a test |
| Integration incl. isolation (R-1) | 100% pass; 0 cross-candidate reads |
| E2E | One passing Playwright test per Must requirement with UI |
| Secrets and dependency scan | 0 secrets; 0 high or critical advisories |
| Accessibility (DESIGN §8) | 0 serious or critical axe violations |
| Performance (from M-2) | ILP p95 < 50 ms on 200×30 synthetic; render < 1 s; E2E p95 < 15 s (from M-3) |
| No content in logs (P-8) | 0 matches of seeded PII or fact text |

Independent review: a separate agent in a fresh context receives only the diff, the task block and the linked requirements. It grades each rubric item pass/fail and quotes evidence for every fail.

Rubric:
1. Meets every acceptance criterion of the task.
2. Follows every relevant P- pattern.
3. No code or text without a requirement behind it.
4. No unexplained complexity or duplication.
5. Tests would fail if the feature were broken (reviewer names one mutation that a test catches).
6. No filler comments, docs or generic names.
7. Assumptions labelled ASSUMPTION and logged.

Slop checks: dead code, unused abstractions, copy-pasted blocks, comments restating code, placeholder text, tests without assertions.

Merge rule: all automated gates green and reviewer passes every rubric item. Two failed review rounds on one task: stop and escalate (§8).

## 6. Boundaries
Never modify: DIRECTION.md; old LOG.md entries; formulas or parameter values in config/params.yaml except by an approved Plan change (C-3); taxonomy entries from unresolved terms (R-3).
Escalate before: any new runtime dependency outside C-2; any spend or cloud resource; enabling a cloud LLM with real data; public release; deleting real candidate data outside the delete flow; accepting a missed gate.
Never use real candidate data in tests; use synthetic fixtures.

## 7. Handoff format (append to LOG.md Status and PR description)
```
T-ID: <id> · Agent: <id> · Date: <YYYY-MM-DD>
Done: <what changed, files>
Evidence: <command> → <result summary>
Open issues: <IDs or none>
Next step: <first action for the next agent>
```

## 8. Escalation
Write an E- entry in LOG.md Section C: question, the DIRECTION.md limit that prevents deciding, options with recommended default, what is blocked, what continues. Set affected tasks to `blocked` with the E- ID. Continue the next unblocked task.

## Self-Check
| Rubric item | Result | Evidence |
| --- | --- | --- |
| Every command was run | Fail | §2 banner: repo does not exist; T-1 must verify |
| Gates have thresholds | Pass | §5 table |
| Reviewer independent of author | Pass | §5 "separate agent in a fresh context" |
| Under 150 lines | Pass | File length |
| Every rule traces to a gate, pattern or DIRECTION limit | Pass | §6 cites C-2, C-3, R-3 and DIRECTION autonomy table |
