# KnapResume

One-page, ATS-safe, job-tailored resume built from a candidate's stored facts. An integer linear program (ILP) selects what goes on the page; the LLM only extracts job requirements and rephrases already-selected facts.

Status: backend (Build Plan Phases 0-6) is built, with email/password signup and login. Phase 7 (evaluation/tuning) is not started. The web UI (Phase 8) is built in `apps/web` but has no tests, axe scan or Playwright gate yet; Phase 9 is not started. See [docs/BUILD_PLAN.md](docs/BUILD_PLAN.md).

## For users: run the backend

Requires only [uv](https://docs.astral.sh/uv/). No Docker is needed; tests use an embedded Postgres with pgvector (`pgserver`).

```powershell
uv sync                         # install (Python 3.12)
uv run pytest -q                # unit + integration tests
uv run ruff check . ; uv run ruff format --check .
uv run mypy                     # strict
uv run lint-imports             # engine purity contract
```

To run the API you need a PostgreSQL 16 database with the `pgvector` extension and these environment variables (prefix `KNAP_`, or a `.env` file):

| Variable | Purpose |
| --- | --- |
| `KNAP_DATABASE_URL` | e.g. `postgresql+psycopg://user:pw@host/db` (use a non-superuser role so row-level security applies) |
| `KNAP_JWT_SECRET` | HS256 secret used to verify bearer tokens (`sub` and `exp` required) |
| `KNAP_LLM_API_KEY` | key for the OpenAI-compatible endpoint (default: Gemini) |
| `KNAP_LLM_BASE_URL`, `KNAP_LLM_MODEL` | override the LLM endpoint and model |
| `KNAP_LLM_MIN_INTERVAL_S` | minimum seconds between LLM requests (e.g. `12.5` for a 5 RPM limit; default `0.0`) |

`.env` is resolved from the repository root (`apps/api/settings.py`). `infra/docker-compose.yml` exposes PostgreSQL on port `5433` (`5433:5432`) to avoid colliding with a local PostgreSQL instance on `5432`.

To run the optional live-LLM gateway test against your `.env` provider:

```powershell
$env:KNAP_RUN_LIVE_LLM="1"
uv run pytest tests/unit/test_llm_gateway.py -k live -v -s
```

```powershell
uv run alembic upgrade head
uv run uvicorn apps.api.main:create_app --factory
```

Or run everything in one step (Windows): `powershell -File scripts\dev.ps1` starts Postgres, applies migrations, then runs the API (`:8000`) and web app (`:5173`). Use `-NoDocker` if you have your own database, or `-MigrateOnly` to only apply migrations. The script launches Python and Node directly (no `npm.cmd`/`uv` wrappers), so Ctrl+C stops both without a "Terminate batch job?" prompt. API auto-reload watches only `apps/api`, `engine`, `config`, `taxonomy` and `templates`.

Demo data: with the API running, `uv run python scripts/seed_demo.py [base_url]` signs up a new synthetic user (8 groups, 33 facts, education, certificates, publications), submits an AI Developer job description, generates a resume and saves `demo_resume.pdf`. It makes 2 LLM calls (JD parse, then one batched rewrite), so allow about 30 s on a 5 RPM limit.

### API flow

All routes except `/auth/*` need `Authorization: Bearer <jwt>`. Get a token from `POST /auth/signup` (`{email, password >= 8 chars, name?}`, 409 if the email exists) or `POST /auth/login` (`{email, password}`, 401 for any wrong credentials). Tokens last `KNAP_TOKEN_TTL_MINUTES` (default 720). The candidate is created on signup, or on first call with an externally issued JWT.

1. `PATCH /me`, `/education`, `/groups`, `/facts`, `/section-items`, `PUT /skills`: enter the profile. A fact needs an approved action verb (`taxonomy/verbs.yaml`) or it returns 422.
2. `GET /facts/{id}/tags`, then `POST /facts/{id}/tags/confirm`: review proposed skill tags. Unconfirmed tags count for nothing.
3. `POST /jobs` with `{raw_text}`: parses the posting into weighted requirements. `GET /jobs` lists your jobs, newest first.
4. `POST /jobs/{id}/resumes` with `{pins, excludes}`: generates a one-page resume (a new version each call). `GET /jobs/{id}/resumes` lists the versions.
5. `GET /resumes/{id}` (snapshot, coverage, gaps, per-bullet explanation) and `GET /resumes/{id}/pdf`.
6. `GET /me/export` and `DELETE /me`: data rights; delete removes every row for the candidate.

Errors are `{code, message}` with these statuses: 401, 404, 409 (infeasible pins), 422, 503 (LLM down).

## For the next agent

Read first: [.github/copilot-instructions.md](.github/copilot-instructions.md) (rules), [docs/BUILD_PLAN.md](docs/BUILD_PLAN.md) (order of work), the technical design in `docs/`, and the Build Plan `.docx` (formulas F-01 to F-24, Appendix A).

### Layout

| Path | Role |
| --- | --- |
| `engine/` | Pure core: formulas, ILP, validators, fit loop. No DB, network, filesystem, env or clock. |
| `apps/api/` | Imperative shell: FastAPI, SQLAlchemy, LLM gateway, embedder, Typst renderer. |
| `config/params.yaml` | Every constant (Appendix A plus layout constants). |
| `taxonomy/` | `skills.yaml`, `families.yaml`, `verbs.yaml`; synced idempotently into the DB at startup. |
| `templates/resume.typ` | Typst template; reads `snapshot.json` as data. |
| `alembic/` | Raw-SQL migrations: `0001` (schema, HNSW indexes, row-level security), `0002` (login email and password hash on `candidates`). |
| `apps/web/` | Vite + React + TypeScript UI for the nine screens in `docs/DESIGN.md`. No scoring or selection logic. Dev: `npm --prefix apps/web run dev` (proxies `/api` to `:8000`). |
| `scripts/dev.ps1` | One-step dev start: database, migrations, API and web. |
| `scripts/seed_demo.py` | Signs up a synthetic user on a running API, loads a demo profile, generates a resume PDF. |
| `tests/unit`, `tests/integration` | Hand-computed formula tests, property tests, real-Postgres API tests. |

### Key patterns (do not break)

1. **Functional core / imperative shell.** `engine/` is enforced pure by import-linter (`pyproject.toml`). Adapters (`LLMClient`, `PdfRenderer`, `EmbeddingProvider`) are `Protocol`s injected through `Services` in `apps/api/deps.py` and `create_app(...)`.
2. **Pipeline of typed stages:** Score (`engine/pipeline.py: score_facts`) -> Skills and Top-K (`engine/selection.py`) -> ILP (`engine/ilp.py`) -> Rewrite and Validate (`engine/validators.py`) -> Render and Fit (`engine/layout.py`). Orchestrated in `apps/api/generation.py`, with one content-free log event per phase.
3. **One function per formula**, named for the quantity, tagged `# F-xx` or in its docstring, with a unit test using a hand-computed case.
4. **No magic numbers.** Constants come from the frozen `engine/params.py: Params` loaded from `config/params.yaml`. Only beta and mu are tuned. Changing a value means a Plan change.
5. **Determinism.** Facts are sorted by `(group_id, id)` (`canonical_facts`) before building matrices; the ILP result is sorted.
6. **Candidate-scoped repositories.** Use `ScopedRepo` (`apps/api/repositories.py`); never query candidate data directly from a route. Row-level security (`app.candidate_id`, set per transaction in `apps/api/db.py`) is the second guard and only works for non-superuser roles.
7. **LLM only through the gateway** (`apps/api/llm.py`): `instructor` typed output, timeout, bounded `Semaphore`, PII redaction, JD wrapped in `<JOB_POSTING>` with tag stripping. Any failure raises `LLMUnavailable`; rewriting then falls back to the stored canonical text.
8. **Only stored facts appear.** Validators V1 numbers, V2 tools, V3 verb strength, V4 length/ASCII gate every rewrite; if none pass, use the canonical text (F-19).
9. **Domain errors** subclass `KnapError` with a stable `code` (`engine/errors.py`), mapped to HTTP status in `apps/api/main.py`.
10. **Snapshots are immutable.** Each resume stores its snapshot JSON, params and model versions; past resumes never change when `params.yaml` or taxonomy changes.
11. **No content in logs:** phase, duration and counts only.
12. **Backend before UI.** The end-to-end API test passed before `apps/web` was started; the UI must stay free of scoring and selection logic.

### State and known gaps

- **77 tests pass** (including all Gate 6 end-to-end API, PDF, pin/exclude, isolation, and log-PII checks in `tests/integration/test_pipeline_api.py` using `FakeLLM`, plus all stubbed gateway and rate-limit pacing tests in `tests/unit/test_llm_gateway.py`). One optional live-LLM test (`test_live_llm_provider_parse_and_rewrite`) is skipped unless `KNAP_RUN_LIVE_LLM=1` is set.
- **Quality & performance checks green:** `ruff check .`, `ruff format --check .`, `mypy` (`--strict`, 36 files), `lint-imports`, Gate 3 ILP benchmark (`200×30` synthetic matrix `p95 = 47.27 ms < 50 ms`), and live `uvicorn` + Docker PostgreSQL (`5433`) smoke test (`GET /openapi.json`, `GET /me` -> `200`).
- Since that run: auth endpoints (`apps/api/routes/auth.py`, scrypt hashing in `passwords.py`), job and resume-version listing, and `tests/integration/test_auth_api.py` (5 tests, passing) were added. The full suite, `ruff`, `mypy` and `lint-imports` have not been re-run since.
- Web UI (Phase 8): stages 8.1 to 8.6 are built; typecheck and production build pass. The Next.js/Tailwind/Auth.js approach in the plan was replaced by Vite + React with the backend's own auth. Not done: 8.7 (axe scan, a11y audit), the Gate 8 Playwright run, and a PDF preview (the workspace shows an HTML text version of the page; the PDF is download-only).
- Not done: Gate 6 p95 latency (`< 15 s`) benchmarked against a live LLM, Phase 7 (golden set, `eval.run`, tuning of beta and mu), measurement of `c_0` (currently the 0.2 placeholder), Gate 8, and Phase 9.
- Layout constants (`chars_per_line`, `lines_per_page`, etc.) are assumptions, not Appendix A values; calibrate against the template.
- Deviations from the design doc: Python `typst` package instead of the CLI, `pypdf` text extraction instead of `pdftotext`, a regex tokenizer instead of spaCy, PDFs stored in Postgres. Extra dev dependencies: `pgserver`, `scipy-stubs`, `hypothesis`.
- "Kuberentes" has fuzzy ratio 90, below the fixed threshold of 92, so it does not resolve. Tests use "Kubernets".
- Several earlier-tracked files (`AGENTS.md`, `Makefile`, the old Next.js files in `apps/web`, `docs/DIRECTION.md`, ...) show as deleted in `git status`; confirm intent before committing.
- Python is pinned to 3.12 (`.python-version`); `pgserver` has no 3.14 wheel.
