# KnapResume v1 — Build Plan

Source: `KnapResume_v3_Embedding_ILP_Build_Plan.docx` (formulas, parameters) and `KnapResume_v3_Technical_System_Design.md` (architecture, stack). This file only orders the work.

**Order rule:** the backend is built and proven through its API (Phases 0–7) before any UI work starts (Phase 8). Every backend stage is exercised by pytest or a CLI script, not a browser.

**Stage rule:** each stage ends with a check that must pass before the next stage starts.

**Runtime pipeline order:** Score → Skills & Top-K → ILP → Rewrite & Validate → Render & Fit. The development phases below follow that flow.

---

## Part A — Backend

### Phase 0 — Foundation
| Stage | Work | Done when |
| --- | --- | --- |
| 0.1 Repo | `apps/api`, `engine`, `taxonomy`, `templates`, `config`, `eval`, `tests`, `infra`; `pyproject.toml` with uv; ruff, mypy, pytest | `uv sync` and an empty test run succeed |
| 0.2 Local stack | Docker Compose with `pgvector/pgvector:pg16` (UI is not started yet) | `SELECT extname FROM pg_extension` lists `vector` |
| 0.3 Config | `config/params.yaml` (Appendix A values, `G_max = 6`) and a frozen Pydantic loader | Loader rejects a missing key |
| 0.4 Boundary | import-linter rule: `engine/` imports no DB, network or clock | Adding `import sqlalchemy` in `engine/` fails lint |

### Phase 1 — Data layer and CRUD API
| Stage | Work | Done when |
| --- | --- | --- |
| 1.1 Schema | Alembic migration for candidates, education, groups, facts, skills, skill_aliases, fact_skills, candidate_skills, section_items, jobs, resumes; HNSW index | `upgrade head` and `downgrade base` both succeed |
| 1.2 Taxonomy | `skills.yaml`, `families.yaml`, `verbs.yaml` (start small, grow later); idempotent sync into DB | Sync twice leaves the DB unchanged; `k8s` resolves to Kubernetes |
| 1.3 Auth | JWT verification dependency; `GET /me`; candidate created on first call | No token gives 401; valid token gives own record |
| 1.4 Isolation | Repositories scoped by `candidate_id`; row-level security as a second guard | Candidate A cannot read B's facts (404); RLS test returns 0 rows |
| 1.5 CRUD | `/groups`, `/facts`, `/skills`, `/section-items`, `/education` | Fact missing action verb gives 422 and stores nothing; deleting a group deletes its facts |
| 1.6 Embeddings | Load MiniLM once at startup; embed on fact and section-item save; `facts.indexed` flag | Saved fact has a 384-d vector; embedder failure saves with `indexed=false` |
| 1.7 Tagging | Propose tags with alias and RapidFuzz (F-03, ratio ≥ 92); confirm endpoint | `Kuberentes` proposes Kubernetes; unconfirmed tag contributes 0 |

**Gate 1:** all Phase 1 tests green against a real Postgres container.

### Phase 2 — Engine: JD parsing and scoring
| Stage | Work | Done when |
| --- | --- | --- |
| 2.1 LLM gateway | `AsyncOpenAI` + `instructor` client (Gemini endpoint), timeout, retries, PII redaction | Stopped LLM gives a clean error, not a hang |
| 2.2 JD parse | `ParsedJD` schema, JD wrapped in `<JOB_POSTING>`, temperature 0 | 10 sample JDs parse schema-valid; injection JD keeps correct labels |
| 2.3 Weights | F-04, F-05 | Example [must, must×3, nice] gives w = 0.3636 / 0.4545 / 0.1818 |
| 2.4 Scoring | F-06 to F-12 (cosine, BM25, tag match, fusion, `a_jk`, `R_j`); measure `c_0` | A requirement matching no fact gives BM25 = 0, no divide error |
| 2.5 Duplicates | Pairs with cosine ≥ 0.92 (F-01) | Pair at 0.95 is reported |

**Gate 2:** every formula in this phase has a unit test with a hand-computed case.

### Phase 3 — Engine: selection
| Stage | Work | Done when |
| --- | --- | --- |
| 3.1 Skills and top-K | F-20, F-21: family-ordered skills, top-K section items | Line counts for skills and top-K are returned |
| 3.2 Line budget | F-13, F-14: `L = L_page − L_static − L_skills − L_topK` | Budget matches a hand calculation |
| 3.3 ILP | F-15 with SciPy `milp` (HiGHS): ≤ 4 bullets per group, `G_max`, no duplicate pairs, pins and excludes, soft must-haves with μ | Hypothesis tests for all constraints; same input gives same output; infeasible pins give a clear message |
| 3.4 Coverage and gaps | F-16; gaps labelled "no stored fact covers this" or "dropped for space" | Covered weights 0.45 + 0.30 give 75.0% |

**Gate 3:** ILP p95 < 50 ms on a 200×30 synthetic case; selection is deterministic across shuffled input order.

### Phase 4 — Rewrite and validate
| Stage | Work | Done when |
| --- | --- | --- |
| 4.1 Validators | V1 numbers, V2 tools, V3 verb strength, V4 length / ATS characters | Each validator rejects a seeded violation and accepts its fact's canonical text |
| 4.2 Rewrite | F-17 to F-19: 3 candidates per bullet, all bullets in one batched LLM call (rate-limit friendly), fallback to canonical text | LLM stopped or a wrong-length reply means every bullet falls back and the run still succeeds |
| 4.3 Explanations | Per bullet: covered requirements and winning signal (tag, keyword, meaning) | Every selected bullet carries both |

**Gate 4:** 0 invented numbers or tools across a manual audit of generated bullets.

### Phase 5 — Render and fit
| Stage | Work | Done when |
| --- | --- | --- |
| 5.1 Template | `templates/resume.typ` reading `snapshot.json`; single column A4, Liberation Sans | A fixture snapshot compiles in < 1 s |
| 5.2 Page check | `pypdf` page count; `pdftotext` recovers every bullet | A fixture renders to exactly 1 page |
| 5.3 Fit loop | F-22: re-measure line costs, re-solve ≤ 3 times, then greedy drop of lowest `R_j / c_j` | An overflowing fixture ends on 1 page |

**Gate 5:** one page and full text recovery on every fixture.

### Phase 6 — Pipeline and API assembly
| Stage | Work | Done when |
| --- | --- | --- |
| 6.1 Orchestrator | One function runs the whole pipeline in runtime order, with one log event per phase (no content) | A CLI script turns a fixture profile plus JD into a PDF |
| 6.2 Snapshot | Persist snapshot JSON, params version and model versions on each resume | A past resume re-downloads identically after `params.yaml` changes |
| 6.3 Endpoints | `POST /jobs`, `POST /jobs/{id}/resumes` {pins, excludes}, `GET /resumes/{id}`, `GET /resumes/{id}/pdf` | API test goes from fact entry to PDF download without a UI |
| 6.4 Data rights | `GET /me/export`, `DELETE /me` | After delete, the candidate has 0 rows in any table |

**Gate 6 (backend complete):** end-to-end API test passes; p95 generation < 15 s on fixtures; no seeded PII or fact text appears in captured logs.

### Phase 7 — Evaluation and tuning
**Progress:** Completed (7.1, 7.2, 7.3 and Gate 7 passed). Synthetic golden dataset with 5 profiles across 5 job families, 5 JDs, 650 relevance labels, and rewrite validation suite committed under `eval/`. Evaluation harness `python -m eval.run` and grid search tuning `eval/tune.py` operational with all gates passing (`eval/report.md`).

| Stage | Work | Done when |
| --- | --- | --- |
| 7.1 Golden set | Synthetic profiles and JDs with relevance labels (scale to what you can label) | Labels committed under `eval/` |
| 7.2 Harness | `python -m eval.run` computes NDCG@8, Recall@10, coverage, pass rate, timings | Report generated |
| 7.3 Tune | Grid search β and μ only; freeze values in `params.yaml` | Targets met or the miss is recorded for a decision |

**Gate 7:** NDCG@8 ≥ 0.75, Recall@10 ≥ 0.85, first-try rewrite pass ≥ 85%, reproducible repeat runs.

---

## Part B — UI integration (starts only after Gate 6)

The UI calls the finished API only. It contains no scoring or selection logic.

### Phase 8 — Web app
**Progress:** 8.1 to 8.6 built in `apps/web` (Vite + React instead of Next.js/Tailwind; backend `/auth/signup` and `/auth/login` instead of Auth.js). Typecheck and build pass; not yet exercised in a browser or by tests. 8.7 and Gate 8 are not done.

| Stage | Work | Done when |
| --- | --- | --- |
| 8.1 Shell | Next.js app, Tailwind, typed API client generated from the FastAPI OpenAPI schema | App loads and calls `GET /me` |
| 8.2 Sign-in | Auth.js issuing a JWT the API accepts | Signed-out users are redirected; signed-in users see their profile |
| 8.3 Profile entry | Forms for header, education, groups, facts (one field per attribute, tools as chips), section items; tag confirmation; indexed badge | A fact entered in the browser matches the API record |
| 8.4 New job | JD paste, parse, requirement table with weights | Table matches `POST /jobs` output |
| 8.5 Workspace | PDF preview, coverage %, gaps, bullets with explanation, original vs rewrite, V1–V4 badges, Pin / Exclude, Regenerate | Pin and exclude are honoured on the next generation |
| 8.6 Download and account | Download link, data export, typed-confirm delete | File downloads; delete removes the data |
| 8.7 States and a11y | Empty, loading and error states; keyboard use; axe scan | 0 serious or critical axe violations |

**Gate 8:** one Playwright run covers sign-in → add facts → paste JD → generate → pin a bullet → regenerate → download.

### Phase 9 — Release
| Stage | Work | Done when |
| --- | --- | --- |
| 9.1 Hardening | TLS, secrets via env, dependency and secret scans | Scans report 0 high findings |
| 9.2 Deploy | Compose or single-VM deployment, private PDF storage, daily DB backup | Smoke test passes on the deployed host |
| 9.3 Go / no-go | Review gate results from Phases 6, 7 and 8 | Owner approves release |

---

## Cut lines

If time runs short, drop in this order. None of these breaks the core product.

1. Recruiter blind comparison (Phase 7 reduced to the automatic metrics)
2. Near-duplicate view in the UI (the check stays in the engine)
3. Rewriting (Phase 4.2): ship original-wording bullets
4. Top-K other sections
