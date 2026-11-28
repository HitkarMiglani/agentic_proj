# BACKLOG.md — KnapResume v1

Derived from SPEC.md, ENGINEERING.md, DESIGN.md (2026-11-28). Owner: planner agent. Sizes: S < 1 h, M = one session, L = multi-session (split before starting if it exceeds L). No dates: DIRECTION.md deadlines are relative weeks until Q1 is answered.

## 1. Milestones

Ordered by DIRECTION Priorities: truthfulness (M-2 uses stored text only) and isolation (M-1) come before tailoring quality and recruiter preference.

| ID | Delivers (visible or runnable) | Exit gate | Tasks |
| --- | --- | --- | --- |
| M-1 | Walking skeleton: sign in, enter facts, render a stored profile to PDF | R-1 AC1–AC4, R-2 AC1–AC4, R-14 AC1 on fixture; `make gate` green in CI; `docker compose up` healthy | T-1, T-2, T-3, T-4, T-5, T-6, T-7, T-8, T-9, T-10, T-11, T-12 |
| M-2 | Tailored selection: paste JD, get a one-page PDF of selected original-wording bullets with coverage and gaps | R-3, R-4, R-5 AC1–AC4, R-6, R-7 AC1, AC3, AC4, R-8 AC1–AC4, R-9 tests pass; ILP benchmark p95 < 50 ms | T-13, T-14, T-15, T-16, T-17, T-18, T-19, T-20, T-21 |
| M-3 | Truthful rewriting and complete page: rewrites, validators, skills, top-K, fit loop | R-10, R-11 AC1–AC4, AC6, R-12, R-13, R-14 AC1–AC4, R-23 tests pass; latency report exists (T-28) | T-22, T-23, T-24, T-25, T-26, T-27, T-28 |
| M-4 | Explainable workspace: evidence per bullet, pin/exclude, reproducible snapshots, download | R-15, R-16, R-17, R-18 tests pass; DESIGN §8 checklist for SC-6, SC-7 | T-29, T-30, T-31, T-32 |
| M-5 | Measured quality: golden set, harness, tuned and frozen params, recruiter comparison | Gate report shows every SPEC/DIRECTION metric measured; R-21, R-22 tests pass; missed gates escalated | T-33, T-34, T-35, T-36 |
| M-6 | Launch-ready: data rights, privacy mode, production deployment, accessibility, release escalation | R-19, R-20 tests pass; N-5, N-7, N-9 evidence; release E- entry raised | T-37, T-38, T-39, T-40, T-41 |

## 2. Tasks

### M-1

#### T-1 Create monorepo, tooling and full gate
- Traces to: R-21 (gate), P-1, P-3; ENGINEERING §6, §8
- Context: Every later task relies on one layout and one gate command. AGENTS.md §2 commands are unverified until this task runs them.
- Inputs: ENGINEERING §6 layout, AGENTS.md §2
- Output: Repo with apps/api, apps/web, engine, taxonomy, templates, config, eval, tests, infra; Makefile `gate`; CI workflow; import-linter contracts for P-1, P-4; AGENTS.md §2 banner replaced with run date
- Acceptance tests:
  - `make gate` exits 0 on the empty skeleton
  - Adding `import sqlalchemy` in engine/ makes `make gate` fail
  - CI runs the gate on a PR and reports status
- Depends on: none
- Size: M
- Status: in progress (agent: copilot-sdk)

#### T-2 Compose local stack
- Traces to: N-9, D-2, D-15
- Context: All services must start with one command for agents and CI. Plan exit criterion P0: docker compose up starts all services. (Ollama removed per D-15; LLM calls target Gemini Cloud API.)
- Inputs: T-1
- Output: infra/docker-compose.yml with postgres (pgvector/pgvector:pg16), api, web; health checks
- Acceptance tests:
  - `docker compose up -d` brings 3 services to healthy within 120 s (ASSUMPTION: 120 s)
  - `SELECT extname FROM pg_extension` lists vector
- Depends on: T-1
- Size: S
- Status: done (2026-11-28; containers verified healthy and stopped per user request)

#### T-3 Create schema, migrations and row-level security
- Traces to: R-1, R-2, R-17; D-10
- Context: All records live in PostgreSQL per Plan §5.1 plus the D-10 additions. RLS is the second isolation guard required by R-1 AC4.
- Inputs: Plan §5.1 SQL, ENGINEERING §3
- Output: Alembic migration creating all tables, HNSW index, auth_subject, indexed flag, params_version, RLS policies
- Acceptance tests:
  - `alembic upgrade head` then `downgrade base` succeed on empty DB
  - With app.candidate_id set to A, `SELECT * FROM facts` returns 0 rows of B
- Depends on: T-2
- Size: M
- Status: todo

#### T-4 Implement sign-in and JWT verification with GET /me
- Traces to: R-1
- Context: Every endpoint needs an authenticated candidate. Provider choice is a human decision (E-2); JWT verification and /me do not depend on it.
- Inputs: T-3, E-2 answer for provider
- Output: Auth.js in web; FastAPI dependency verifying JWT; candidate row created on first sign-in; GET /me
- Acceptance tests:
  - GET /me without token → 401 (R-1 AC3)
  - GET /me with valid token → 200 with own candidate id
- Depends on: T-3
- Size: M
- Status: todo (provider part blocked by E-2)

#### T-5 Build candidate-scoped repositories and CRUD API
- Traces to: R-1, R-2; P-5
- Context: Routes must never query without candidate scope. CRUD covers groups, facts, skills, section items, education, header.
- Inputs: T-3, T-4
- Output: Repositories with injected candidate_id; CRUD routes per Plan §12.1; canonical sentence stored on fact save
- Acceptance tests:
  - R-2 AC1: saved fact returns identical fields
  - R-2 AC2: missing action verb → 422 with field error, 0 rows inserted
  - R-2 AC3: deleting a group with 5 facts leaves 0 of its facts
- Depends on: T-3, T-4
- Size: M
- Status: todo

#### T-6 Write isolation tests
- Traces to: R-1; N-4
- Context: Isolation is the second-ranked goal and must be proven, not assumed. Tests cover both the app filter and RLS.
- Inputs: T-5
- Output: tests/integration/test_isolation.py
- Acceptance tests:
  - R-1 AC1, AC2, AC4 pass
  - Test fails if the candidate filter is removed from FactRepo (verified once by mutation)
- Depends on: T-5
- Size: S
- Status: todo

#### T-7 Create params.yaml and frozen params loader
- Traces to: R-17, R-22; P-2
- Context: All Appendix A constants must come from one versioned file. The loader rejects unknown or missing keys.
- Inputs: Plan Appendix A
- Output: config/params.yaml (version 0.1.0, G_max 6 pending E-1); engine/params.py; literal-scan test
- Acceptance tests:
  - Loading a file missing `beta` raises a validation error
  - Literal 0.92 placed in engine/scoring.py makes the scan test fail
- Depends on: T-1
- Size: S
- Status: todo

#### T-8 Build taxonomy YAML and loader
- Traces to: R-3, R-12, R-11 (V2, V3)
- Context: Alias lookup, skill grouping and verb strength all read the taxonomy. Plan targets about 10 families and about 300 skills.
- Inputs: Plan §5.2 examples
- Output: taxonomy/skills.yaml (~300 skills with aliases and group), families.yaml (10 families incl. 'other'), verbs.yaml (4 levels); Pydantic loader; sha256 for snapshots
- Acceptance tests:
  - Loader rejects duplicate aliases across skills
  - Every group named in families.yaml exists in skills.yaml
  - k8s resolves to Kubernetes by exact alias
- Depends on: T-1
- Size: L
- Status: todo

#### T-9 Embed facts on save
- Traces to: R-2 AC4, R-7; D-3
- Context: Scoring needs a precomputed vector per fact. Facts not yet embedded are flagged and excluded.
- Inputs: T-5, T-7
- Output: Embedder service (all-MiniLM-L6-v2, normalised); F-02 text builder; indexed flag handling
- Acceptance tests:
  - Saved fact has a 384-d vector with norm 1 ± 1e-6 within 2 s (A-1)
  - With embedder stopped, fact saves with indexed=false
- Depends on: T-5, T-7
- Size: M
- Status: todo

#### T-10 Build tokens, base components and profile entry screens
- Traces to: R-2; DESIGN SC-2, SC-3, §4, §5
- Context: Candidates enter all data through structured forms. Tokens and base components are created here and reused by all later screens.
- Inputs: T-5, DESIGN.md
- Output: tokens.ts, Tailwind mapping, Button, TextField, TextArea, ChipInput, Badge, DataTable, Alert; SC-2 and SC-3 with all states
- Acceptance tests:
  - Playwright: create group and fact, see it in SC-2
  - Hex-literal lint passes
  - axe: 0 serious or critical on SC-2, SC-3
- Depends on: T-5
- Size: L
- Status: todo

#### T-11 Create Typst template and renderer; measure CPL and L_page
- Traces to: R-14; D-6
- Context: Line cost and budget depend on measured template metrics. The renderer is the ground truth for page count.
- Inputs: Plan §11 template
- Output: templates/resume.typ; render service; measured CPL and L_page stored in params.yaml
- Acceptance tests:
  - Rendering a fixture snapshot produces a 1-page PDF in < 1 s
  - CPL and L_page measured by rendering a known string and recorded with the Typst version
- Depends on: T-1
- Size: M
- Status: todo

#### T-12 Render a stored profile to PDF
- Traces to: R-14, R-2
- Context: This closes the first vertical slice: stored records become a PDF. Selection is not involved; a fixture profile that fits one page is used.
- Inputs: T-5, T-11
- Output: Snapshot builder from DB records; endpoint returning the PDF for the fixture profile
- Acceptance tests:
  - Seeded fixture profile renders to 1 page
  - pdftotext output contains each stored fact's canonical sentence
- Depends on: T-5, T-11
- Size: S
- Status: todo

### M-2

#### T-13 Propose and confirm skill tags
- Traces to: R-3; SC-3
- Context: Confirmed tags drive the strongest relevance signal (F-09). Unresolved terms must reach the candidate, never the taxonomy.
- Inputs: T-8, T-10
- Output: engine F-03 function; tag proposal endpoint; confirm UI and unresolved list in SC-3
- Acceptance tests:
  - R-3 AC1–AC4 pass
  - After confirming, a fact_skills row exists; before confirming, none
- Depends on: T-8, T-10
- Size: M
- Status: todo

#### T-14 Detect near-duplicate facts
- Traces to: R-4; SC-4
- Context: Two facts saying the same thing must never both appear. Pairs are listed for the candidate and passed to the ILP.
- Inputs: T-9
- Output: Duplicate pair query (cos ≥ 0.92); SC-4 screen
- Acceptance tests:
  - R-4 AC1 passes
  - SC-4 empty state shows 'No near-duplicate facts.'
- Depends on: T-9
- Size: M
- Status: todo

#### T-15 Build LLM gateway and JD parser
- Traces to: R-5; P-4, P-6; D-5
- Context: JD parsing is the first LLM use and sets the gateway pattern for rewriting. Output must be schema-valid and deterministic.
- Inputs: T-2, T-7, Plan §6 schema and prompt v1
- Output: apps/api/llm gateway (timeout, retries, typed output); JD cleaner; parse prompt v1; 10 sample JDs with hand labels in eval/
- Acceptance tests:
  - R-5 AC1, AC3, AC4 pass
  - R-5 AC2 accuracy ≥ 90% on the 10 labelled JDs
  - Gateway call without timeout fails the unit test
- Depends on: T-2, T-7
- Size: M
- Status: todo

#### T-16 Weight, map and embed requirements; POST /jobs and SC-5
- Traces to: R-5, R-6; SC-5
- Context: Requirements need weights, skill IDs and vectors before scoring. The candidate sees the parsed result before generating.
- Inputs: T-13, T-15, T-9
- Output: engine F-04/F-05; duplicate merge; alias mapping; requirement embedding; POST /jobs; SC-5 screen
- Acceptance tests:
  - R-6 AC1 exact weights [0.3636, 0.4545, 0.1818]
  - R-6 AC2 Σw = 1 (property test)
  - Zero requirements → message 'No requirements found in this job description.'
- Depends on: T-9, T-13, T-15
- Size: M
- Status: todo

#### T-17 Measure cosine baseline c_0
- Traces to: R-7 AC4; F-06
- Context: Calibrated cosine needs the model-specific baseline. It is measured once per embedding model, not tuned.
- Inputs: T-16 (requirement vectors), fixture facts
- Output: c_0 in params.yaml with model ID and sample size
- Acceptance tests:
  - c_0 computed from 5,000 random pairs with fixed seed; rerun gives identical value
- Depends on: T-16
- Size: S
- Status: todo

#### T-18 Implement relevance scoring
- Traces to: R-7; P-1, P-3, P-7
- Context: Every fact–requirement pair needs s_jk, a_jk and R_j. This is pure retrieval and must be deterministic.
- Inputs: T-16, T-17, Plan §7 code
- Output: engine/scoring.py F-06–F-12 with per-formula tests
- Acceptance tests:
  - R-7 AC1, AC3 pass
  - Shuffled input order gives identical S matrix after reordering
- Depends on: T-16, T-17
- Size: M
- Status: todo

#### T-19 Implement line cost and budget
- Traces to: R-8; F-13, F-14
- Context: The ILP needs a linear page model. Skills and top-K lines are 0 until T-22/T-23 land.
- Inputs: T-11 (CPL, L_page)
- Output: engine/layout.py line_cost, line_budget
- Acceptance tests:
  - Text of 150 chars with CPL 100 → c = 2; of 50 chars → 1
  - Budget = L_page − static − skills − topK for a fixture
- Depends on: T-11
- Size: S
- Status: todo

#### T-20 Implement ILP selection
- Traces to: R-8; P-1, P-7; D-4
- Context: Selection is the core decision logic. The Plan reference implementation is the starting point.
- Inputs: T-18, T-19, T-7, T-14
- Output: engine/select.py F-15; hypothesis tests for constraints; benchmark 200×30
- Acceptance tests:
  - R-8 AC1, AC2, AC3 pass
  - Benchmark p95 < 50 ms
  - Infeasible pins → error with line overrun
- Depends on: T-7, T-14, T-18, T-19
- Size: M
- Status: todo

#### T-21 Generate a tailored resume with original wording
- Traces to: R-8, R-9, R-14
- Context: This closes the second vertical slice: JD in, tailored PDF out. Bullets use stored canonical sentences, which are truthful by construction.
- Inputs: T-12, T-20
- Output: engine F-16; POST /jobs/{id}/resumes; snapshot with coverage and gaps; PDF
- Acceptance tests:
  - R-9 AC1 coverage 75.0% fixture
  - R-9 AC2 gap labels correct
  - PDF is 1 page for 3 fixture JD/profile pairs
- Depends on: T-12, T-20
- Size: M
- Status: todo

### M-3

#### T-22 Order the skills section
- Traces to: R-12; F-20
- Context: Skills must follow the job family and JD weight and include only evidenced skills.
- Inputs: T-8, T-18
- Output: engine skills ordering; L_skills feeding F-14
- Acceptance tests:
  - R-12 AC1, AC2 pass
  - Skills section ≤ 3 lines on fixtures
- Depends on: T-8, T-18
- Size: S
- Status: todo

#### T-23 Select top-K section items
- Traces to: R-13; F-21
- Context: Publications, certificates and achievements are ranked, cut, and their lines removed from the budget before the ILP.
- Inputs: T-18, T-19
- Output: engine top-K; L_topK feeding F-14
- Acceptance tests:
  - R-13 AC1, AC2 pass
- Depends on: T-18, T-19
- Size: S
- Status: todo

#### T-24 Rewrite selected bullets
- Traces to: R-10; F-17; P-4, P-6
- Context: Rewrites align wording with the JD only for requirements the fact covers. Three candidates are requested in parallel.
- Inputs: T-15, T-21, Plan §9 prompt v1
- Output: Rewrite prompt v1; allowed vocabulary F-17; parallel calls with timeout
- Acceptance tests:
  - R-10 AC1 passes
  - With LLM stopped, generation completes using original wording (N-8)
- Depends on: T-15, T-21
- Size: M
- Status: todo

#### T-25 Validate rewrites and choose or fall back
- Traces to: R-11; F-18, F-19
- Context: Validators are the main defence against fabrication, the top-ranked goal. The fallback guarantees a valid bullet every time.
- Inputs: T-24, T-8
- Output: engine/validate.py V1–V4, F-19
- Acceptance tests:
  - R-11 AC1–AC4 pass
  - R-11 AC6 property test: canonical sentence passes V1–V4 for 1,000 generated facts
- Depends on: T-8, T-24
- Size: M
- Status: todo

#### T-26 Implement fit loop and ATS check
- Traces to: R-14; F-22
- Context: Estimated line costs can be wrong; the renderer decides. The loop must terminate and keep the page at one.
- Inputs: T-21, T-11
- Output: engine F-22 with typst query positions; pdftotext check
- Acceptance tests:
  - R-14 AC2, AC4 pass
  - A fixture overflowing by 2 lines ends at 1 page
- Depends on: T-11, T-21
- Size: M
- Status: todo

#### T-27 Add per-phase telemetry without content
- Traces to: R-23; N-6; P-8
- Context: Latency must be measurable per phase to decide on D-9. Logs may not contain candidate content.
- Inputs: T-21
- Output: structlog allow-list; phase events; Sentry scrubber
- Acceptance tests:
  - R-23 AC1 passes
  - Log scan of a fixture run finds 0 seeded PII or fact text
- Depends on: T-21
- Size: S
- Status: todo

#### T-28 Measure end-to-end latency
- Traces to: N-1; A-3
- Context: The 15 s budget is the main performance risk. Stop condition: report produced; if p95 ≥ 15 s, raise an escalation with options.
- Inputs: T-25, T-26, T-27
- Output: Latency report (per phase p50/p95) in LOG.md status
- Acceptance tests:
  - Report covers ≥ 30 generations on fixtures
  - If p95 ≥ 15 s, an E- entry exists
- Depends on: T-25, T-26, T-27
- Size: S
- Status: todo

### M-4

#### T-29 Version snapshots and prove reproducibility
- Traces to: R-17; G-6
- Context: Every resume must be reproducible and auditable. Versions of params, models, prompts and taxonomy go into each snapshot.
- Inputs: T-26
- Output: Snapshot schema v1 with versions; reproducibility test
- Acceptance tests:
  - R-17 AC1, AC2 pass
- Depends on: T-26
- Size: S
- Status: todo

#### T-30 Build the resume workspace
- Traces to: R-15, R-9; SC-6
- Context: Candidates judge the page next to its evidence. This screen carries the explanation contract.
- Inputs: T-29, T-10
- Output: SC-6 with BulletCard, GapList, phase progress, all states
- Acceptance tests:
  - R-15 AC1, AC2 pass (Playwright)
  - axe: 0 serious or critical
  - Two columns at 1280 px
- Depends on: T-10, T-29
- Size: L
- Status: todo

#### T-31 Add pin, exclude and regenerate
- Traces to: R-16
- Context: Candidates steer selection without editing text, so validators stay in force.
- Inputs: T-30
- Output: Pin/Exclude controls; regenerate with constraints
- Acceptance tests:
  - R-16 AC1, AC2 pass
  - Pins exceeding budget show the overrun message
- Depends on: T-30
- Size: S
- Status: todo

#### T-32 Store PDFs privately and issue expiring links
- Traces to: R-18; SC-7
- Context: PDFs contain personal data and must not be publicly reachable.
- Inputs: T-26
- Output: Private storage upload; signed URL endpoint; SC-7
- Acceptance tests:
  - R-18 AC1, AC2 pass
- Depends on: T-26
- Size: S
- Status: todo

### M-5

#### T-33 Assemble the golden set
- Traces to: R-21; G-2, G-5
- Context: All quality gates are measured on this set. Human recruitment of volunteers and annotators is required (E-4).
- Inputs: T-16, E-4 answer
- Output: eval/: 20 profiles × 10 JDs over 5 families; ≥ 300 pair labels by two annotators with agreement reported
- Acceptance tests:
  - Counts match: 200 cases, ≥ 300 labelled pairs
  - Inter-annotator agreement reported (Cohen's κ)
- Depends on: T-16
- Size: L
- Status: blocked (E-4)

#### T-34 Build the evaluation harness and gate report
- Traces to: R-21; F-23, F-24
- Context: One command must produce every gate metric. Missing data is reported as not measured.
- Inputs: T-26, T-33 (fixtures until available)
- Output: eval/run.py; eval/report.md
- Acceptance tests:
  - R-21 AC1 fields present
  - R-21 AC2: 32/50 → lower bound 0.501
  - Missing labels → 'not measured'
- Depends on: T-26, T-33
- Size: M
- Status: todo

#### T-35 Tune β and μ and freeze params
- Traces to: R-22; C-7
- Context: Only two parameters are tuned, separately, with a profile-level hold-out. Frozen params get a version tag.
- Inputs: T-34, E-5 answer on μ grid
- Output: Tuning report; params.yaml version 1.0.0
- Acceptance tests:
  - R-22 AC1, AC2 pass
  - Split is by profile (no profile in both sets)
- Depends on: T-34
- Size: M
- Status: todo

#### T-36 Run recruiter blind comparison
- Traces to: R-21; G-5
- Context: G-5 needs 50 blind pairs judged by recruiters. Stop condition: 50 judgements collected and F-24 reported.
- Inputs: T-34, E-4 answer
- Output: Comparison packets; results; win-rate and Wilson bounds in the gate report
- Acceptance tests:
  - 50 pairs judged; ties excluded and counted
  - Report states pass/fail against p̂ > 0.6 and lower bound > 0.5
- Depends on: T-34
- Size: M
- Status: blocked (E-4)

### M-6

#### T-37 Implement data export and account deletion
- Traces to: R-19; SC-8; C-8
- Context: DPDP and GDPR principles require export and deletion. Backup retention needs a human answer (E-6).
- Inputs: T-5, T-32
- Output: GET /me/export; DELETE /me; SC-8
- Acceptance tests:
  - R-19 AC1 passes
  - R-19 AC2: 0 rows and 0 PDFs after deletion
- Depends on: T-5, T-32
- Size: M
- Status: todo

#### T-38 Add cloud LLM redaction mode
- Traces to: R-20; C-9, D-15
- Context: Required for Gemini Cloud API (D-15): only one redacted fact or JD (name, email, phone stripped) may leave. Enabling with real data requires redaction active.
- Inputs: T-24
- Output: Redaction step in gateway enabled by default for cloud calls
- Acceptance tests:
  - R-20 AC1 passes
  - Redaction error → no call sent, fallback used
- Depends on: T-24
- Size: S
- Status: todo

#### T-39 Deploy to production environment
- Traces to: N-5, N-9; G-7
- Context: Launch needs TLS, encrypted storage, backups and monitoring. Provider and spend are human decisions (E-3).
- Inputs: T-32, T-27, E-3 answer
- Output: Infra config; deployment checklist with evidence
- Acceptance tests:
  - TLS check passes; disk encryption and daily backup verified; Sentry scrubber active
- Depends on: T-27, T-32
- Size: M
- Status: blocked (E-3)

#### T-40 Audit accessibility across screens
- Traces to: N-7; DESIGN §7, §8
- Context: WCAG 2.2 AA is the target (A-5). Keyboard paths are recorded as tests.
- Inputs: T-30, T-37
- Output: Playwright keyboard tests; axe report for SC-1 to SC-8
- Acceptance tests:
  - 0 serious or critical axe findings
  - Keyboard-only primary action passes on every screen
- Depends on: T-30, T-37
- Size: S
- Status: todo

#### T-41 Prepare release readiness report
- Traces to: G-1 to G-7
- Context: Public release is reserved for the human. This task gathers evidence and raises the go/no-go escalation.
- Inputs: T-35, T-36, T-39, T-40
- Output: Gate report summary in LOG.md; E- entry for release decision
- Acceptance tests:
  - Every G- metric listed with value and pass/fail
  - E- entry exists with recommendation
- Depends on: T-35, T-36, T-39, T-40
- Size: S
- Status: todo

## 3. Critical path

Weighted by size (S=1, M=2, L=3), the longest dependency chain is: T-1 → T-2 → T-3 → T-4 → T-5 → T-10 → T-13 → T-16 → T-17 → T-18 → T-20 → T-21 → T-26 → T-29 → T-30 → T-40 → T-41 (weight 31). Off this chain, T-33 (golden set) and T-36 (recruiter comparison) depend on human recruitment (E-4) and are the most likely real schedule drivers; start E-4 immediately.

## 4. Risks

| Task | Risk | Fallback |
| --- | --- | --- |
| T-28 | End-to-end p95 exceeds 15 s or hits Gemini API rate limits with 3 rewrite candidates per bullet | Bound concurrency with `asyncio.Semaphore`; reduce to 1 candidate for bullets after the first 12; then propose queue (D-9) |
| T-33 | Volunteers or annotators unavailable in time | Synthetic profiles for β tuning with one annotator, report reduced confidence; escalate G-5 deferral (Q7 option c) |
| T-25 | V1 number normalisation rejects legitimate reformatting, pushing fallback rate up and first-try pass < 85% | Extend unit normalisation table from logged failures; tighten prompt rule "keep every number exactly" |

## 5. Coverage matrix

| Requirement | Priority | Tasks |
| --- | --- | --- |
| R-1 | Must | T-3, T-4, T-5, T-6 |
| R-2 | Must | T-3, T-5, T-9, T-10, T-12 |
| R-3 | Must | T-8, T-13 |
| R-4 | Should | T-14 |
| R-5 | Must | T-15, T-16 |
| R-6 | Must | T-16 |
| R-7 | Must | T-9, T-17, T-18 |
| R-8 | Must | T-19, T-20, T-21 |
| R-9 | Must | T-21, T-30 |
| R-10 | Must | T-24 |
| R-11 | Must | T-8, T-25 |
| R-12 | Must | T-8, T-22 |
| R-13 | Should | T-23 |
| R-14 | Must | T-11, T-12, T-21, T-26 |
| R-15 | Must | T-30 |
| R-16 | Must | T-31 |
| R-17 | Must | T-3, T-7, T-29 |
| R-18 | Must | T-32 |
| R-19 | Must | T-37 |
| R-20 | Must | T-38 |
| R-21 | Must | T-1, T-33, T-34, T-36 |
| R-22 | Must | T-7, T-35 |
| R-23 | Should | T-27 |
| N-1 | NFR | T-28 |
| N-4 | NFR | T-6 |
| N-5 | NFR | T-39 |
| N-6 | NFR | T-27 |
| N-7 | NFR | T-40 |
| N-9 | NFR | T-2, T-39 |
| N-2 | NFR | T-20 |
| N-3 | NFR | T-11, T-26 |
| N-8 | NFR | T-24 |

Orphans: none. Every R- has at least one task; every task traces to an R-, N- or (T-41) G- items.

## Self-Check

| Rubric item | Result | Evidence |
| --- | --- | --- |
| Coverage matrix has no orphans | Pass | §5: no NONE cells |
| No dependency cycles; nothing scheduled before its dependencies | Pass | Every task depends only on lower-numbered tasks (checked by script) |
| Each task has testable acceptance criteria | Pass | Every T- block lists concrete tests |
| Milestones each have an exit gate | Pass | §1 Exit gate column |
| No research/improve task without output and stop condition | Pass | T-28 and T-36 state stop conditions |
| Vertical slices | Pass | M-1 profile→PDF, M-2 JD→PDF, M-3 rewritten PDF |
