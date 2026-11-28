# LOG.md — KnapResume v1

Append-only. Never edit or delete an entry; supersede it with a new one. Read active decisions in your area before starting any task.

## Snapshot (2026-11-28)

- Current milestone: none started; M-1 next.
- Must requirements done: 0 of 20. Remaining: R-1–R-3, R-5–R-12, R-14–R-22.
- Blockers: DIRECTION.md not approved (E-8); E-2 blocks T-4 provider part; E-3 blocks T-39; E-4 blocks T-33, T-36.
- Top risk: end-to-end p95 < 15 s with local LLM rewrites (BACKLOG §4, T-28).

## Section A. Decisions

### D-1 · 2026-11-28 · FastAPI + Pydantic v2 for the API
- Decision: Use FastAPI with Pydantic v2 models shared with LLM output validation.
- Context: R-5 and R-10 need typed LLM output; C-2 fixes the stack.
- Options: Django REST (heavier, separate serializer layer); Flask + marshmallow (second schema system next to Pydantic).
- Reason: one schema system for API bodies and LLM output.
- Consequences: easier validation reuse; async-first code; reversing means rewriting routes.
- Status: active

### D-2 · 2026-11-28 · PostgreSQL + pgvector for records and vectors
- Decision: Store vectors in pgvector with an HNSW index next to relational data.
- Context: R-1 AC4 (row-level security), R-4 duplicates, R-7 scoring; C-2.
- Options: separate vector DB (second store, no RLS shared with records); NumPy in memory (no persistence, recompute per request).
- Reason: one store, one isolation mechanism.
- Consequences: simpler ops; migration to another store is expensive.
- Status: active

### D-3 · 2026-11-28 · all-MiniLM-L6-v2 in-process embeddings
- Decision: Embed in the API process with all-MiniLM-L6-v2, L2-normalised.
- Context: R-7, C-9 privacy; C-2.
- Options: larger local model (slower on CPU, re-measure c_0); hosted embedding API (candidate data leaves the server).
- Reason: CPU-friendly, local, Plan-specified.
- Consequences: English-only; changing model forces re-embedding, c_0 re-measure, β re-tune.
- Status: active

### D-4 · 2026-11-28 · SciPy milp (HiGHS) for selection
- Decision: Implement F-15 with scipy.optimize.milp, starting from the Plan reference implementation.
- Context: R-8, N-2.
- Options: OR-Tools CP-SAT (new dependency outside C-2); PuLP + CBC (new dependency, slower start-up).
- Reason: already in SciPy; reference verified by the agent on SciPy 1.13.1 (40 facts × 12 requirements × 6 groups, p95 ≈ 2.3 ms; uncovered must-have returned shortfall 1, status 0).
- Consequences: one module to replace if needed.
- Status: active
d off by defaul
### D-5 · 2026-11-28 · Local Qwen2.5-7B via OpenAI-compatible gateway
- Decision: All LLM calls go through one gateway (P-4) to Ollama (dev) or vLLM (prod); cloud optional ant.
- Context: R-5, R-10, R-20, C-9.
- Options: cloud API only (privacy risk, recurring spend); larger local model (more GPU than 1 × 24 GB).
- Reason: privacy by default within the Plan's hardware.
- Consequences: latency risk (T-28); switching endpoints is a config change.
- Status: active

### D-6 · 2026-11-28 · Typst for rendering
- Decision: Render with Typst CLI from snapshot JSON.
- Context: R-14, N-3, F-22 needs bullet positions.
- Options: LaTeX (slower, harder position query); HTML → PDF (less deterministic text layout).
- Reason: deterministic, sub-second, `typst query` for positions.
- Consequences: template written in Typst; font must be bundled in the image.
- Status: active

### D-7 · 2026-11-28 · Next.js + TypeScript + Tailwind with React Hook Form + Zod
- Decision: Build apps/web as specified in the Plan.
- Context: R-2, R-15, R-16; C-2.
- Options: plain React SPA (no auth integration with Auth.js); server-rendered templates (weaker interactive workspace).
- Reason: mandated stack; Zod mirrors Pydantic schemas.
- Consequences: two-language codebase; UI rewrite is costly.
- Status: active

### D-8 · 2026-11-28 · Engine is a pure package
- Decision: engine/ contains only pure functions; I/O lives in apps/api.
- Context: R-21 (eval reuses engine), G-6, P-1.
- Options: logic in routes (untestable offline); service classes with injected DB (more abstraction than needed).
- Reason: same code for API and evaluation, property-testable.
- Consequences: orchestration code in API grows; enforced by import-linter.
- Status: active

### D-9 · 2026-11-28 · Synchronous generation, no job queue
- Decision: One request runs P3–P7; rewrites via asyncio.gather.
- Context: N-1; Plan §12.1 "add a job queue only if latency requires it".
- Options: Celery/RQ queue now (more infrastructure); streaming partial results (more UI states).
- Reason: smallest design; revisit with T-28 data.
- Consequences: request timeout must exceed 15 s; adding a queue later is cheap.
- Status: active

### D-10 · 2026-11-28 · Schema additions beyond Plan §5.1
- Decision: Add candidates.auth_subject, RLS policies, facts.indexed, resumes.params_version and resumes.versions.
- Context: R-1, R-2 failure behaviour, R-17. Plan change control says schema changes need a Plan PR (C-3).
- Options: add columns now and raise Plan PR (E-7); store in existing jsonb fields (snapshot) without schema change (weaker queries, no RLS key).
- Reason: needed by Must requirements; additions do not alter existing columns.
- Consequences: Plan must be updated; blocked from merge until E-7 answered.
- Status: active, pending E-7

### D-11 · 2026-11-28 · Disambiguate "text_j"
- Decision: Engine names F-02 output `embed_text` and the stored sentence (facts.text) `canonical_text`; F-13 is computed on canonical_text: c_j = ⌈len(canonical_text) × 1.1 / CPL⌉, capped at 2.
- Context: Plan uses text_j for both the F-02 embedding input and the F-19 stored sentence; F-13 mentions text_j and fallback_j.
- Options: treat F-13 text_j as embed_text (longer string, includes tools); treat it as canonical_text (the actual fallback that may be printed).
- Reason: line cost must bound what is printed, i.e. canonical_text, plus the 10% rewrite margin.
- Consequences: Plan PR to rename symbols (E-7).
- Status: active, pending E-7

### D-12 · 2026-11-28 · DESIGN.md produced
- Decision: Write DESIGN.md because the product has a web UI (Plan §2 Frontend; §12.2 explanations).
- Context: prompt rule "skip if no UI".
- Options: skip DESIGN.md (UI states undefined); produce it (chosen).
- Reason: Must requirements R-2, R-15, R-16 have UI.
- Consequences: N-7 accessibility target added as ASSUMPTION A-5.
- Status: active

### D-13 · 2026-11-28 · AGENTS.md commands marked unverified
- Decision: List intended commands with an UNVERIFIED banner; T-1 verifies them.
- Context: AGENTS prompt forbids unrun commands; no repo exists.
- Options: omit commands (agents lack a target); list as unverified (chosen).
- Reason: gives T-1 a concrete target without false evidence.
- Consequences: AGENTS.md self-check fails on that item until T-1.
- Status: active

### D-14 · 2026-11-28 · Recruiter gate in counts
- Decision: Interpret G-5 for n = 50 non-tie pairs as ≥ 32 wins (Wilson lower bound 0.501); 31 wins gives 0.482 and fails.
- Context: G-5, R-21 AC2, F-24.
- Options: report only p̂ (hides the binding constraint); state the count (chosen).
- Reason: the Wilson lower bound, not p̂ > 0.6, is the binding condition at n = 50.
- Consequences: if ties reduce n, the needed win share rises; harness computes it per run.
- Status: active

### D-15 · 2026-11-28 · Gemini Cloud API (OpenAI-compatible) supersedes D-5
- Decision: All LLM calls go through the existing gateway (P-4, `openai` + `instructor`) to Gemini's OpenAI-compatible endpoint (`https://generativelanguage.googleapis.com/v1beta/openai/`, default model `gemini-2.5-flash`) with R-20 PII redaction; remove local `ollama` service from `docker-compose.yml`.
- Context: Local Qwen2.5-7B via Ollama (D-5) exceeds host system capacity; user directed switching to Gemini Cloud API.
- Options: a) keep local Ollama/Qwen2.5-7B (exceeds host hardware); b) Gemini OpenAI-compatible API via existing `openai`/`instructor` packages (no new runtime dependency outside C-2); c) Google `google-genai` SDK (adds new runtime dependency).
- Reason: stays within C-2 dependencies (`openai`, `instructor`), fits host capacity, and keeps switching endpoints a config change.
- Consequences: supersedes D-5; R-20 PII redaction (`T-38`) is mandatory before sending real candidate data; `infra/docker-compose.yml` runs 3 services (`postgres`, `api`, `web`).
- Status: active (supersedes D-5)

## Section B. Status

### 2026-11-28 · Documents (no T- ID)
- Changed: created DIRECTION.md (draft), SPEC.md, ENGINEERING.md, DESIGN.md, AGENTS.md, BACKLOG.md, LOG.md, REVIEW.md.
- Gate evidence: no code gate exists; BACKLOG dependency and coverage checks run by script (0 forward dependencies, 0 uncovered R-); ILP reference run on SciPy 1.13.1 (status 0).
- Open issues: E-1 to E-8.
- Next step: human answers E-8 (approve DIRECTION.md), then T-1.

### 2026-11-28 · E-8 resolved & M-1 started
- Changed: DIRECTION.md approved (2026-11-28) with Q1–Q8 defaults; starting T-1 (monorepo, tooling, full gate) and T-2 (Docker Compose local stack).
- Open issues: E-1, E-2, E-3, E-4, E-5, E-6, E-7 (E-8 resolved).
- Next step: scaffold monorepo and bring up Docker containers (`postgres`, `api`, `web`, `ollama`).

### T-2 · Agent: copilot-sdk · Date: 2026-11-28
- Done: Created [infra/docker-compose.yml](infra/docker-compose.yml), [infra/Dockerfile.api](infra/Dockerfile.api), [infra/Dockerfile.web](infra/Dockerfile.web), [infra/init-db.sql](infra/init-db.sql). Built and started `postgres` (`pgvector/pgvector:pg16`), `ollama`, `api` (with `uv`, `typst 0.12.0`, `pdftotext 25.03.0`), and `web` (Next.js 15 standalone), then stopped containers via `docker compose down` per user request.
- Evidence: `docker compose -f infra/docker-compose.yml up -d --build` → exit 0; `SELECT extname FROM pg_extension` → `plpgsql`, `vector`; `http://localhost:8000/health` and `http://localhost:3000/api/health` → `{"status":"ok"}`.
- Open issues: T-1 web format/lint/typecheck & `gitleaks` / `npm audit` remaining to finish `make gate` verification.
- Next step: Finish T-1 remaining checks (`format:check`, `lint`, `typecheck`, `scans`) and update `AGENTS.md` §2 banner.

### 2026-11-28 · Switch LLM to Gemini Cloud API (D-15)
- Changed: Updated [DIRECTION.md](DIRECTION.md) (`C-2`, `C-9`, `Q2`), [ENGINEERING.md](ENGINEERING.md) (§1, §2, §9), [BACKLOG.md](BACKLOG.md) (`T-2`, `T-28`, `T-38`), [infra/docker-compose.yml](infra/docker-compose.yml) (removed `ollama` service), and [.env.example](.env.example) (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`) to use Gemini's OpenAI-compatible API instead of local Ollama. Logged `D-15` (superseding `D-5`) and resolved `E-3` to option b.
- Open issues: E-1, E-2, E-4, E-5, E-6, E-7.
- Next step: Finish T-1 remaining checks (`gitleaks`, `AGENTS.md` §2 banner) or proceed with T-3 / T-7 / T-8.

## Section C. Escalations

### E-1 · G_max value conflict
- Question: G_max = 6 (Plan Appendix A, "3 projects + 3 roles") or 3 (reference code default g_max=3)?
- Why agents cannot decide: parameter values change only via Plan PR (C-3).
- Options: a) 6 (recommended: registry is authoritative); b) 3; c) other.
- Blocked: R-8 AC3 final value. Continues: T-7 uses 6 as default.
- Answer: pending

### E-2 · Sign-in method
- Question: magic link, Google, or both?
- Why: Plan says "or"; scope and possible email-service spend are human decisions.
- Options: a) both (recommended if free); b) Google only; c) magic link only.
- Blocked: T-4 provider configuration. Continues: JWT verification, /me.
- Answer: pending

### E-3 · Hosting and LLM budget
- Question: monthly budget and provider for production (GPU 1 × 24 GB vs cloud LLM)?
- Why: spend is reserved (DIRECTION Autonomy).
- Options: a) GPU VM; b) CPU VM + cloud LLM with redaction (R-20); c) defer until T-28 latency data (recommended).
- Blocked: T-39. Continues: everything local.
- Answer: b) Gemini Cloud API (OpenAI-compatible) with PII redaction (decided 2026-11-28; D-15).

### E-4 · Evaluation people
- Question: who recruits 20 volunteer profiles, two annotators and recruiters for 50 blind pairs?
- Why: recruiting people is reserved for the human.
- Options: a) human recruits (recommended); b) synthetic profiles + human-recruited recruiters; c) defer G-5 to after launch.
- Blocked: T-33, T-36. Continues: harness on fixtures (T-34).
- Answer: pending

### E-5 · μ grid includes 1
- Question: keep μ ∈ {1, 2, 4} or change to {2, 4} (or {1.5, 2, 4})?
- Why: Plan F-15 rationale relies on μ > 1 ≥ w_k to guarantee coverable must-haves are covered; μ = 1 breaks that guarantee. Parameter change needs Plan PR (C-3).
- Options: a) keep grid, document that μ = 1 may trade a must-have for other coverage; b) {1.5, 2, 4} (recommended); c) {2, 4}.
- Blocked: T-35 final grid. Continues: all earlier work.
- Answer: pending

### E-6 · Backup retention after deletion
- Question: how long may deleted-account data persist in backups?
- Why: legal interpretation of DPDP/GDPR (C-8) is reserved.
- Options: a) 30 days then purge (recommended, ASSUMPTION pending legal); b) 7 days; c) legal counsel to define.
- Blocked: R-19 AC2 backup clause. Continues: T-37 live-data deletion.
- Answer: pending

### E-7 · Plan PR for schema additions and symbol rename
- Question: approve a PR to the Plan adding D-10 columns and renaming text_j per D-11?
- Why: Plan change control (C-3).
- Options: a) approve (recommended); b) approve D-10 only; c) reject, and agents store extras in snapshot jsonb.
- Blocked: merge of T-3. Continues: T-1, T-2, T-7, T-8, T-11.
- Answer: pending

### E-8 · Approve DIRECTION.md draft
- Question: approve DIRECTION.md, including Q1–Q8 defaults (start date, priorities, zero spend, closed beta)?
- Why: DIRECTION.md is human-owned.
- Options: a) approve with defaults; b) approve with edits; c) reject.
- Blocked: all tasks formally. Continues: none beyond document review.
- Answer: pending

## Self-Check

| Rubric item | Result | Evidence |
| --- | --- | --- |
| No old entry modified | Pass | First version of the file |
| Every decision lists ≥ 2 options | Pass | D-1 to D-14 "Options" lines |
| Every status entry has gate evidence | Pass | Documents entry cites script checks and ILP run |
