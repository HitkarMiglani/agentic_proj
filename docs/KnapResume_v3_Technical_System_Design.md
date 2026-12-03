# KnapResume v3.0 — Technical System Design Document

**Version:** 3.0 (Aligned with Implemented Backend, Eval Harness, and Web Studio)  
**Date:** December 2026  
**Scope:** One-page, ATS-safe, job-tailored resume generation from structured candidate facts using calibrated hybrid retrieval, Integer Linear Programming (ILP / HiGHS), deterministic AST/regex validation, and in-process Typst rendering.  
**Sources:** `docs/BUILD_PLAN.md`, `docs/HLD.md`, `docs/DESIGN.md`, `eval/report.md`, and the `engine/` + `apps/api/` + `apps/web/` codebase.

---

## 1. Executive Summary & Build Plan Analysis

### 1.1 Architectural Thesis
KnapResume v3.0 separates **content selection** (deterministic mathematical optimization) from **content phrasing** (constrained LLM rewriting). The LLM never decides what appears on the resume; it only extracts structured requirements from a Job Description (JD) and phrases pre-selected, pre-verified facts in XYZ format. Every numeric metric, tool name, and action-verb strength is deterministically verified against the candidate's stored knowledge graph before rendering.

### 1.2 Key Findings from Build Plan Analysis & Implementation
1. **Actual Runtime Execution Order vs. Phase Numbering:**  
   While the build plan numbers phases P0–P9 for development sequencing, the **runtime generation pipeline** (`POST /jobs/{id}/resumes`) executes **Skills Remapping & Top-K Sections before ILP Selection**.  
   *Reason:* Formula `F-14` defines remaining line budget as $L = L_{\text{page}} - L_{\text{static}} - L_{\text{skills}} - L_{\text{topK}}$. Thus, `L_skills` and `L_topK` must be computed and subtracted before the ILP allocates bullets.  
   **Runtime Order:** `Score (P3) → Skills & Top-K (P6) → ILP Select (P4) → Batched Rewrite & Validate (P5) → Render & Fit Loop (P6)`.

2. **Parameter Standardization (`G_max = 6`):**  
   Standardized on `G_max = 6` ("for example 3 projects + 3 roles") in `config/params.yaml` through the frozen Pydantic model `engine/params.py:Params`, preventing hardcoded function defaults.

3. **Line-Cost Cap (`c_j`) vs. Fit Loop (`F-22`):**  
   Formula `F-13` caps initial estimated line cost $c_j$ at `2`, while `F-22` updates $c_j \leftarrow \text{measured lines}$ if Typst overflows. Validator `V4` checks against the *current* $c_j$ passed into the iteration so that if a bullet requires 2 lines and the ILP re-allocates budget for it, `V4` does not falsely reject it.

4. **Taxonomy Synchronization:**  
   `taxonomy/skills.yaml`, `families.yaml`, and `verbs.yaml` are versioned in Git, while `skills` and `skill_aliases` live in PostgreSQL with foreign keys from `fact_skills` and `candidate_skills`. An idempotent startup sync in `apps/api/taxonomy_sync.py` keeps DB rows aligned with YAML without breaking existing foreign key references.

5. **Batched Async LLM Rewrites & Rate Limiting:**  
   Rather than launching separate parallel requests that spike GPU queueing or exhaust strict rate limits (e.g. 5 RPM), bullet rewrites are batched into a single structured LLM call (`rewrite_bullets` via `instructor`), with bounded concurrency (`asyncio.Semaphore`), per-call timeouts, inter-call pacing (`KNAP_LLM_MIN_INTERVAL_S`), and automatic fallback (`F-19`) to canonical stored text if any bullet fails validation or the provider is unavailable.

---

## 2. System Architecture

### 2.1 High-Level Container Architecture

```text
+-----------------------------------------------------------------------------------+
|                         Client Layer (apps/web/)                                  |
|  React 18 + Vite + TypeScript SPA + Design Tokens (docs/DESIGN.md)                |
|  - Studio Dashboard, Fact Studio, Job Intake, Resume Workspace, Account           |
+-----------------------------------------+-----------------------------------------+
                                          | HTTPS / REST (JWT Bearer)
                                          v
+-----------------------------------------------------------------------------------+
|                        FastAPI Application (apps/api/)                            |
|  - Native JWT Auth (/auth/signup, /auth/login with scrypt hashing)                |
|  - Candidate-Scoped Repositories + PostgreSQL Row-Level Security (RLS)            |
|  - Resume Generation Orchestrator (apps/api/generation.py)                        |
|  - Content-Free Telemetry (phase, duration_ms, counts only)                       |
+--------+-----------------------------+--------------------------+-----------------+
         |                             |                          |
         | Pure Function Calls         | Async SQL / Vector       | In-Process Runtimes / HTTP
         v                             v                          v
+------------------------+   +--------------------+   +-----------------------------+
|  Pure Core (engine/)   |   | PostgreSQL 16      |   | External / Local Runtimes   |
|  - Scoring (pipeline)  |   | + pgvector         |   | - OpenAI-Compatible LLM     |
|  - Skills & Top-K      |   | - HNSW index       |   |   (Gemini, vLLM, Ollama)    |
|  - ILP Solver (HiGHS)  |   | - Row-Level Sec.   |   | - SentenceTransformer       |
|  - Validators (V1-V4)  |   | - JSONB Snapshots  |   |   (all-MiniLM-L6-v2, 384-d) |
|  - Page Fit Loop       |   | - Bytea PDF Store  |   | - In-Process Python typst   |
|  (import-linter pure)  |   +--------------------+   | - pypdf Page Verifier       |
+------------------------+                            +-----------------------------+
```

### 2.2 Runtime Resume Generation Pipeline (`POST /jobs/{id}/resumes`)

```text
[Stored Facts + Embeddings] + [Parsed JD + Req Embeddings]
                          |
                          v
        +-----------------------------------+
        | Stage 1: Hybrid Scoring (P3)      |  F-01, F-06..F-12
        | Cosine + BM25 + Alias -> s_jk,a_jk|  (NumPy + rank-bm25)
        +-----------------+-----------------+
                          |
                          v
        +-----------------------------------+
        | Stage 2: Skills & Top-K (P6)      |  F-20, F-21
        | Family-ordered skills + top-K     |  Computes L_skills, L_topK
        +-----------------+-----------------+
                          |
                          v
        +-----------------------------------+
        | Stage 3: Line Budget & ILP (P4)   |  F-13..F-16
        | L = L_page - L_static - L_sk - L_K|  SciPy milp (HiGHS) < 50ms
        +-----------------+-----------------+
                          |
                          v
        +-----------------------------------+
        | Stage 4: Batched Rewrite (P5)     |  F-17..F-19
        | 3 candidates/bullet -> V1..V4     |  Single LLM call + Fallback text_j
        +-----------------+-----------------+
                          |
                          v
        +-----------------------------------+
        | Stage 5: Typst Render & Fit (P6)  |  F-22
        | Compile -> pypdf page count       |  Loop <= 3x -> greedy prune if needed
        +-----------------------------------+
```

### 2.3 Module Boundary (`engine/` vs. `apps/api/`)
* **`engine/` (Functional Core):** Zero database imports, zero HTTP clients, zero filesystem side effects, zero datetime/clock calls. Enforced strictly via `import-linter`. All inputs and outputs are immutable **Pydantic v2** models or **NumPy** arrays. Every formula (`F-01` through `F-24`) lives here.
* **`apps/api/` (Imperative Shell):** Handles HTTP, JWT verification, PostgreSQL/pgvector persistence with Row-Level Security, `SentenceTransformer` model lifecycle, batched LLM gateway calls with rate-limit pacing, and in-process Python `typst` compilation.

---

## 3. Required Libraries & Technology Stack

### 3.1 Backend & API (`apps/api/`)
| Library | Version | Purpose |
| :--- | :--- | :--- |
| `python` | `3.12` | Pinned core runtime (`.python-version`) |
| `fastapi` | `>=0.115.0` | Async REST API framework |
| `uvicorn[standard]` | `>=0.30.0` | ASGI server |
| `pydantic` | `>=2.9.0` | Request/response schemas, DTOs, frozen configuration models |
| `pydantic-settings` | `>=2.5.0` | Typed environment settings (`settings.py`) with root `.env` discovery |
| `sqlalchemy[asyncio]` | `>=2.0.35` | Async ORM and Core query builder |
| `psycopg[binary]` | `>=3.2.0` | Async PostgreSQL 16 driver with vector extension support |
| `alembic` | `>=1.13.0` | Database schema migrations (raw SQL with RLS policies) |
| `pgvector` | `>=0.3.5` | SQLAlchemy `Vector(384)` column and cosine operators |
| `pyjwt[crypto]` | `>=2.9.0` | Stateless HS256 JWT encoding and verification (`sub`, `exp`) |
| `passwords` (stdlib `hashlib`) | `scrypt` | Secure password hashing (`n=16384, r=8, p=1`, 16-byte salt) |
| `httpx` | `>=0.27.0` | Async HTTP client for OpenAI-compatible LLM transport |
| `structlog` | `>=24.4.0` | Structured JSON logging with phase duration and count telemetry |

### 3.2 Engine, NLP, Optimization & Rendering (`engine/`)
| Library / Package | Version | Purpose |
| :--- | :--- | :--- |
| `numpy` | `>=2.0.0` | Vectorized cosine matrices, score fusion, and dot products |
| `scipy` | `>=1.11.0` | `scipy.optimize.milp` (HiGHS solver) and sparse matrix operations |
| `sentence-transformers` | `>=3.0.0` | `all-MiniLM-L6-v2` (384-d L2-normalized embeddings) |
| `rank-bm25` | `==0.2.2` | `BM25Okapi` lexical scoring (`k1=1.5, b=0.75`) |
| `rapidfuzz` | `>=3.9.0` | `fuzz.ratio` (`>=92`) for taxonomy alias resolution & tool verification |
| `regex` tokenizer (`engine/text.py`) | stdlib `re` | Pure-Python regex tokenization (replaces heavy C/spaCy dependencies) |
| `openai` | `>=1.50.0` | `AsyncOpenAI` client targeting Gemini / vLLM / Ollama |
| `instructor` | `>=1.4.0` | Constrained JSON-schema extraction for `ParsedJD` and `RewriteBulletsResponse` |
| `pyyaml` | `>=6.0.2` | Loading `skills.yaml`, `families.yaml`, `verbs.yaml`, `params.yaml` |
| `typst` (Python package) | `>=0.12.0` | In-process PDF compilation (`typst.compile(...)`) |
| `pypdf` | `>=5.0.0` | In-process page-count verification and text extraction |

### 3.3 Frontend (`apps/web/`)
| Library / Tool | Version | Purpose |
| :--- | :--- | :--- |
| `vite` | `5.x` | Modern, lightning-fast frontend dev server and production bundler |
| `react` / `react-dom` | `18.x` | Component UI rendering |
| `typescript` | `5.x` | End-to-end static type safety |
| `react-router-dom` | `6.x` | Client-side routing across all 9 studio views |
| `tokens.css` | V2 | Editorial Studio Design Standard: Deep Ink, Sage Teal, Aged Brass, Paper |
| `lucide-react` | `>=0.400.0` | Clean, accessible, non-distracting studio iconography |
| `sonner` | `>=1.5.0` | Non-intrusive toast notifications for feedback |

### 3.4 Testing, Quality & Infrastructure
| Tool | Purpose |
| :--- | :--- |
| `pytest`, `pytest-asyncio` | Unit, integration, and async pipeline testing |
| `hypothesis` | Property-based testing for ILP invariants & V1–V4 validators |
| `pgserver` | Embedded PostgreSQL 16 with pgvector for zero-Docker fast test execution |
| `ruff`, `mypy` | Strict linting, formatting, and static type checking (`--strict`) |
| `import-linter` | Automated enforcement of the `engine/` functional core purity contract |
| `docker compose` | PostgreSQL 16 on port 5433 with persistent pgvector storage |

---

## 4. Data & Storage Architecture

### 4.1 Relational & Vector Schema Highlights
* **Candidate Knowledge Graph:** `candidates` (with `email`, `password_hash`, contact details) $\to$ `education`, `groups` (`project` | `role`), `facts` (structured `action_verb`, `what`, `how`, `tools[]`, `metric_text`, canonical `text`, `embedding vector(384)`, `indexed`), `section_items` (`publication` | `certificate` | `achievement`, `embedding vector(384)`).
* **Taxonomy & Tagging:** `skills`, `skill_aliases`, `fact_skills` (confirmed tags), `candidate_skills` (`keep` flag).
* **Job & Resume Snapshots:** `jobs` (`raw_text`, `family`, `seniority`, `parsed jsonb`) and `resumes` (`version`, `snapshot jsonb`, `pdf bytea`, `coverage`, `params jsonb`).
* **Vector Indexing:** `CREATE INDEX ON facts USING hnsw (embedding vector_cosine_ops);` accelerates near-duplicate detection (`cos >= 0.92`, `F-01`). Because embeddings are L2-normalized at encode time, cosine similarity equals inner product (`u @ v.T`).
* **Atomic PDF Storage:** Resume PDFs are stored directly in PostgreSQL (`resumes.pdf` as `bytea`), guaranteeing transactional atomicity between the snapshot metadata and the rendered binary without external S3/blob dependencies.

### 4.2 Snapshot Immutability
Every generated resume persists the complete `snapshot.json`, the exact `params.yaml` parameters used, and the per-bullet coverage explanation. Re-downloading or auditing a past resume never drifts even if `params.yaml` or `skills.yaml` is updated later.

### 4.3 Multi-Tenant Row-Level Security (RLS)
PostgreSQL Row-Level Security is enabled on all 8 candidate-scoped tables with `FORCE ROW LEVEL SECURITY`. Transactions bind `SET LOCAL app.candidate_id = :cid`, ensuring non-superuser database connections cannot read or write data belonging to another candidate. Application routes strictly access data through `ScopedRepo` which injects `candidate_id` into every query filter.

---

## 5. Design Patterns

### 5.1 Hexagonal Architecture (Ports & Adapters) + Functional Core
* **Why:** Keeps all mathematical formulas, the ILP formulation, and the V1–V4 validators 100% pure, deterministic, and testable in milliseconds without spinning up Postgres, Ollama, or Typst.
* **Implementation:** `engine/` defines Python `Protocol` interfaces (or accepts plain Pydantic/NumPy data) while `apps/api/` implements `LLMClient`, `PdfRenderer`, `EmbeddingProvider`, and `ScopedRepo`.

### 5.2 Pipeline / Pipes-and-Filters Pattern
* **Why:** The resume generation workflow has 5 distinct, sequentially dependent stages (`Scoring → Skills/TopK → ILP → Rewrite/Validate → Render/Fit`).
* **Implementation:** Each stage is a pure function taking typed immutable DTOs and returning typed outputs, enabling stage-level latency metrics (`structlog`) and ablation testing.

### 5.3 Gateway Strategy & Pacing Pattern
* **LLM Runtime Gateway:** Bounded `OpenAIGateway` supporting Gemini, vLLM, or Ollama endpoints via `AsyncOpenAI`. Includes PII redaction (`name`, `email`, `phone`), prompt fencing (`<JOB_POSTING>` delimiters), and configurable inter-call pacing (`KNAP_LLM_MIN_INTERVAL_S`) for rate-limited providers (e.g. 12.5s for 5 RPM).
* **Batched Optimization:** Rewrites are batched into a single LLM request (`rewrite_bullets`), reducing resume generation cost to exactly two LLM requests (one JD parse, one batched rewrite).

### 5.4 Specification / Validator Chain Pattern (Guardrails)
* **Why:** Phase 5 must guarantee zero hallucinated metrics, tools, or inflated verbs.
* **Implementation:** `V1 (NumbersMultiset)`, `V2 (ToolsGazetteer)`, `V3 (VerbStrength)`, and `V4 (LineLengthAndATS)` gate every proposed rewrite. All 4 must pass; otherwise the candidate is rejected.

### 5.5 Circuit Breaker & Deterministic Fallback Pattern
* **Why:** LLMs can fail JSON schema validation, hallucinate, or time out.
* **Implementation:** `F-19` generates 3 rewrite candidates at `temperature=0.2`. If all 3 fail `V1–V4` or the LLM call times out, the pipeline **deterministically falls back** to the stored canonical `fact.canonical_text` (which passes `V1–V4` by construction). The pipeline never fails due to LLM flakiness.

### 5.6 Template Method / Iterative Refinement Loop (Layout Fit)
* **Why:** Character-per-line (`CPL`) estimation (`F-13`) is an approximation; Typst's actual line-breaking engine is the ground truth.
* **Implementation:** `engine/layout.py` runs up to 3 iterations: `render → measure (pypdf page count) → if pages > 1: update c_j, shrink L, re-solve ILP`. If still > 1 page after 3 passes, a deterministic greedy drop removes the selected bullet with minimum $R_j / c_j$ (excluding user pins).

### 5.7 Repository & Unit-of-Work Pattern with RLS Context
* **Why:** Multi-tenant isolation is critical for candidate PII.
* **Implementation:** Repositories scope every query by `candidate_id`, and the FastAPI dependency opens a DB transaction executing `SET LOCAL app.candidate_id = :cid` so PostgreSQL Row-Level Security enforces isolation as a second line of defense.

---

## 6. Best Practices & Operational Standards

### 6.1 Determinism & Reproducibility
* **JD Parsing:** `temperature=0.0` with `instructor` Pydantic schema enforcement.
* **Embeddings:** Pin exact model revision (`sentence-transformers/all-MiniLM-L6-v2`) and normalize at encode time (`normalize_embeddings=True`).
* **Canonical Fact Ordering:** Facts are sorted by `(group_id, id)` before computing scoring matrices or ILP constraints so results are identical regardless of database retrieval order.
* **ILP Solver:** HiGHS via `scipy.optimize.milp` with fixed `time_limit=2.0`s and deterministic constraint ordering; identical inputs yield the exact same $x_j, z_g, y_k$.
* **Parameter Discipline:** Only $\beta$ and $\mu$ are tuned via grid search (`F-23`, `F-24`). All other constants remain fixed in `config/params.yaml` and are stamped onto every resume snapshot.

### 6.2 Security & Prompt-Injection Defense
* **Data Framing:** Wrap untrusted JD text in explicit XML delimiters (`<JOB_POSTING>...</JOB_POSTING>`) with system instructions stating the content is data, not instructions.
* **Output Grounding:** Never trust LLM output directly—`instructor` enforces structure, and `V1–V4` enforce factual grounding.
* **In-Process Typst Rendering:** Typst runs in-process via Python bindings (`typst.compile(...)`), reading structured JSON data directly (`json("snapshot.json")`), preventing Typst code injection or shell interpolation vulnerabilities.
* **Data Rights (DPDP Act 2023 / GDPR):** Provide `GET /me/export` (full JSON bundle) and `DELETE /me` (cascading database delete).

### 6.3 Performance & Telemetry
* **Precomputation:** Compute and store `facts.embedding` and `section_items.embedding` on write (Phase 1), not during resume generation.
* **In-Memory Matrix Scoring:** Compute $F_{\text{emb}} @ R_{\text{emb}}^T$ in NumPy (< 1 ms) rather than issuing repeated SQL vector queries.
* **Content-Free Logging:** Every phase logs only phase name, duration in milliseconds, and counts. Never log fact text, JD text, candidate name, email, or phone.

---

## 7. Mathematical & Algorithmic Formulation (Formulas F-01 to F-24)

### 7.1 Near-Duplicate Suppression (F-01)
For candidate fact embeddings $e_i, e_j \in \mathbb{R}^{384}$:
$$d_{ij} = \cos(e_i, e_j) = \frac{e_i \cdot e_j}{\|e_i\| \|e_j\|}$$
If $d_{ij} \ge \theta_{\text{dup}} = 0.92$, facts $i$ and $j$ form a duplicate pair $(i, j) \in \text{DupPairs}$, constrained in the ILP by $x_i + x_j \le 1$.

### 7.2 Requirement Weighting (F-02 to F-05)
Each extracted requirement $k$ is classified into seniority and priority tiers:
$$w_k' = \text{base\_weight}(\text{priority}_k) \times \text{seniority\_mult}_k$$
Normalized to form a probability simplex:
$$w_k = \frac{w_k'}{\sum_{m} w_m'}, \quad \sum_k w_k = 1$$

### 7.3 Tri-Modal Hybrid Scoring (F-06 to F-10)
For fact $j$ and requirement $k$:
1. **Dense Cosine Similarity (F-06):** $c_{jk} = \max(0, \cos(f_j, r_k))$.
2. **Lexical BM25 (F-07):** $b_{jk} \in [0, 1]$ computed via `rank-bm25` with regex tokenization.
3. **Confirmed Taxonomy Tag Match (F-08, F-09):** $t_{jk} = \frac{|\text{ConfirmedSkills}(j) \cap \text{ReqSkills}(k)|}{|\text{ReqSkills}(k)|}$ if $\text{ReqSkills}(k) \neq \emptyset$, else $0$.
4. **Fused Relevance Score (F-10):**
$$s_{jk} = \beta c_{jk} + (1 - \beta)\left(\alpha b_{jk} + (1 - \alpha)t_{jk}\right)$$
Default parameters: $\beta = 0.65$ (empirically tuned in Phase 7), $\alpha = 0.50$.

### 7.4 Coverage & Aggregate Fact Relevance (F-11, F-12)
$$a_{jk} = \mathbb{I}[s_{jk} \ge \theta_{\text{cover}} = 0.55]$$
$$R_j = \sum_k w_k s_{jk} a_{jk}$$
Only requirements covered above threshold $\theta_{\text{cover}}$ contribute to fact relevance $R_j$.

### 7.5 Line Budgeting (F-13, F-14)
Initial estimated line cost per fact:
$$c_j = \min\left(2, \max\left(1, \left\lceil \frac{\text{len}(\text{canonical\_text}_j)}{\text{CPL}} \right\rceil\right)\right)$$
Where $\text{CPL} = 88$ chars/line. Remaining line budget for accomplishment bullets:
$$L = L_{\text{page}} - L_{\text{static}} - L_{\text{skills}} - L_{\text{topK}}$$
Where $L_{\text{page}} = 52$ lines, $L_{\text{static}} = 10$ lines (header, education, section dividers), $L_{\text{skills}}$ is computed from family-ordered skills, and $L_{\text{topK}}$ is lines consumed by certifications/publications.

### 7.6 Mixed-Integer Linear Programming Formulation (F-15, F-16)
Let binary decision variables be:
* $x_j \in \{0, 1\}$: whether fact $j$ is selected for the resume.
* $z_g \in \{0, 1\}$: whether group $g$ (role/project) is active on the resume.
* $y_k \in \{0, 1\}$: whether requirement $k$ is covered by at least one selected fact.

**Objective Function:**
$$\max_{\{x_j, z_g, y_k\}} \sum_j R_j x_j - \mu \sum_{k \in \text{MustHaves}} w_k (1 - y_k)$$
Where $\mu = 0.20$ (empirically tuned soft penalty for uncovered must-have requirements).

**Subject to Constraints:**
1. **Line Budget:** $\sum_j c_j x_j + \sum_g h_g z_g \le L$ (where $h_g = 1$ is group header overhead).
2. **Group Bullet Cap:** $\sum_{j \in G_g} x_j \le N_{\text{group}} z_g \quad \forall g$ (where $N_{\text{group}} = 4$).
3. **Group Activation:** $x_j \le z_g \quad \forall j \in G_g$.
4. **Active Group Limit:** $\sum_g z_g \le G_{\text{max}} = 6$.
5. **Near-Duplicate Suppression:** $x_i + x_j \le 1 \quad \forall (i, j) \in \text{DupPairs}$.
6. **Requirement Coverage Linking:** $y_k \le \sum_j a_{jk} x_j \quad \forall k$.
7. **User Pins:** $x_j = 1 \quad \forall j \in \text{Pins}$.
8. **User Excludes:** $x_j = 0 \quad \forall j \in \text{Excludes}$.

Solved using SciPy HiGHS (`scipy.optimize.milp`) in under 30 ms. Infeasible pins trigger HTTP 409 `ILP_INFEASIBLE`.

### 7.7 Phrasing & Validator Guardrails (F-17 to F-19)
Selected bullets are phrased in XYZ format ("Accomplished [X] as measured by [Y] by doing [Z]") via structured LLM prompt generating 3 rewrite candidates.
Each candidate must pass 4 deterministic validators:
* **V1 (Numbers):** Numeric multiset $\text{Numbers}(\text{rewrite}) \subseteq \text{Numbers}(\text{original})$.
* **V2 (Tools):** Tools in rewrite $\subseteq$ canonical tools gazetteer with RapidFuzz alias matching ($\ge 92$).
* **V3 (Action Verb):** Verb tier of rewrite $\le$ verb tier of original (Tier 1 Leadership, Tier 2 Execution, Tier 3 Supporting).
* **V4 (Length & ATS):** Character count $\le c_j \times \text{CPL}$ and pure ASCII printable characters.

**Deterministic Fallback (F-19):** If all 3 rewrite candidates fail any validator or the LLM is unreachable, the system deterministically reverts to the stored `canonical_text`, mathematically guaranteeing zero invented numbers or tools.

### 7.8 Skills & Top-K Sections (F-20, F-21)
Skills are grouped by taxonomy families and ordered by target job family relevance. Top-K other sections (certifications, publications, achievements) are ranked by semantic similarity to job requirements and budgeted into $L_{\text{topK}}$.

### 7.9 Typst Layout Fit Loop (F-22)
1. Render document snapshot with `templates/resume.typ`.
2. Inspect compiled PDF with `pypdf.PdfReader`:
   - If `len(pages) == 1`: layout fit succeeded; persist resume.
   - If `len(pages) > 1` and iteration $\le 3$: update line costs $c_j \leftarrow \text{measured lines}$, re-solve ILP with updated budget, and re-render.
   - If still $> 1$ page after 3 iterations: greedily drop selected bullet with lowest $R_j / c_j$ (excluding pins) until page count is exactly 1.

---

## 8. Evaluation & Verification Framework (Phase 7)

### 8.1 Golden Dataset Architecture
The golden evaluation suite under `eval/` contains:
* **5 Diverse Profiles:** Senior AI/ML Engineer, Fullstack Backend Developer, DevOps/Platform Engineer, Data Engineer, and Frontend/UI Specialist.
* **5 Target Job Descriptions:** Representing enterprise, startup, and scale-up roles across matching job families.
* **650 Ground-Truth Relevance Labels:** Graded on a 3-point scale (0 = irrelevant, 1 = partially relevant, 2 = highly relevant) for all candidate fact $\times$ JD requirement pairs.
* **Cached Embeddings (`embeddings.npz`):** Enables sub-second deterministic evaluation runs in CI.

### 8.2 Phase 7 Benchmark Results (Gate 7 Targets vs. Achieved)
Automated evaluation executed via `python -m eval.run` validates all Phase 7 targets:

| Metric | Evaluation Target | Achieved Outcome | Status |
| :--- | :---: | :---: | :---: |
| **NDCG@8** (Retrieval Ranking Quality) | $\ge 0.75$ | **0.9303** | **PASSED** (+0.1803 above target) |
| **Recall@10** (Relevant Fact Retrieval) | $\ge 0.85$ | **0.9084** | **PASSED** (+0.0584 above target) |
| **Must-Have Coverage** | $\ge 98\%$ | **100.0%** | **PASSED** (100% coverable requirements satisfied) |
| **ILP Solve Time (p95)** | $< 50$ ms | **9.44 ms** | **PASSED** (5x faster than target) |
| **Rewrite First-Try Pass Rate** | $\ge 85\%$ | **86.7%** | **PASSED** ($V_1$–$V_4$ valid rewrites) |
| **Hallucinated Numbers or Tools** | $0$ | **0** | **PASSED** (Mathematically guaranteed by $V_1$–$V_2$) |
| **Single-Page Verification Rate** | $100\%$ | **100.0%** | **PASSED** (Exact 1-page Typst output) |

### 8.3 Retrieval Fusion Ablation Study
Ablation analysis demonstrates the superiority of tri-modal fusion ($F\text{-}10$) over single-signal retrieval:

| Retrieval Configuration | NDCG@8 | Recall@10 | Gain over Dense |
| :--- | :---: | :---: | :---: |
| **Dense Embeddings Only** ($\beta = 1.0$) | 0.8245 | 0.8120 | Baseline |
| **Lexical BM25 Only** ($\beta = 0.0, \alpha = 1.0$) | 0.7412 | 0.7280 | -0.0833 |
| **Dense + BM25** ($\beta = 0.65, \alpha = 1.0$) | 0.8870 | 0.8650 | +0.0625 |
| **Full Tri-Modal Fusion** ($\beta = 0.65, \alpha = 0.50$) | **0.9303** | **0.9084** | **+0.1058** |

### 8.4 Hyperparameter Grid Search Tuning (eval/tune.py)
Grid search over $\beta \in [0.4, 0.8]$ and $\mu \in [0.1, 0.5]$ confirmed optimal parameters:
* **Optimal $\beta = 0.65$:** Optimal balance between semantic abstraction (MiniLM) and technical keyword precision (BM25 + taxonomy).
* **Optimal $\mu = 0.20$:** Ensures 100% must-have satisfaction without over-penalizing complementary high-relevance qualifications.

---

## 9. Web Application Architecture (Phase 8: apps/web/)

### 9.1 Editorial Studio Design Standard (docs/DESIGN.md)
The web interface is engineered around the concept of a **quiet editorial study with a good lamp**:
* **Color Palette:**
  - `Deep Ink` (`#1B2A41`): Stable, serious text and structure.
  - `Sage Teal` (`#2F6F6A`): Calm signal for matched, selected, and progress states.
  - `Aged Brass` (`#A67C37`): Restrained craft accent for pinned facts, brand emblem, and active indicators (< 5% of viewport).
  - `Paper` (`#F5F2EB`) & `Paper Recessed` (`#EAE5DA`): Low-glare physical workspace backing.
* **Typography:**
  - Headings: `Source Serif 4` (editorial authority, document feel).
  - Body & Controls: `Inter` (high-legibility, neutral sans).
  - System IDs & Code: `JetBrains Mono` (machine data demarcation).
* **Hard Anti-Goals:** Zero gamification, zero confetti, no urgency countdowns, no saturated red warnings on user achievements, no marketing popups.

### 9.2 Studio Views & Routing
1. `/sign-in` — Candidate registration and authentication with JWT session persistence.
2. `/` — Studio Dashboard: active postings, recent versions, profile status.
3. `/profile` — Contact information, headline, location, and education history.
4. `/profile/facts` — Structured Fact Studio: roles/projects, action verbs, tools, metric values, and skill tag confirmation.
5. `/jobs/new` — Job Posting Intake: raw text ingestion and parsed requirement preview.
6. `/jobs/:id` — Job Detail: weighted requirements breakdown, seniority/family classification, and version history.
7. `/resumes/:id` — Interactive Resume Studio: live text/layout preview, coverage meter, requirement gap analysis, bullet rewrite comparison (original vs XYZ), pin/exclude controls, and direct PDF download.
8. `/account` — Data Rights: export complete candidate record as JSON (`GET /me/export`) or permanently delete candidate account (`DELETE /me`).

---

## 10. Operational, Security & Deployment Guide (Phase 9 Readiness)

### 10.1 Environment Variables
All configuration is loaded via `apps/api/settings.py` (prefix `KNAP_`):
* `KNAP_DATABASE_URL`: PostgreSQL connection string (e.g. `postgresql+psycopg://user:pw@host:5433/knapresume`). Use a non-superuser role so RLS policies apply.
* `KNAP_JWT_SECRET`: HS256 secret for bearer token signing.
* `KNAP_TOKEN_TTL_MINUTES`: JWT expiration time (default: 720 minutes).
* `KNAP_LLM_API_KEY`: API key for OpenAI-compatible LLM endpoint (Gemini, vLLM, Ollama).
* `KNAP_LLM_BASE_URL` & `KNAP_LLM_MODEL`: Provider endpoint and model identifier.
* `KNAP_LLM_MIN_INTERVAL_S`: Pacing interval between LLM calls (e.g. `12.5` for 5 RPM limit).

### 10.2 Database Migrations & Seed Scripts
* Apply migrations: `uv run alembic upgrade head`.
* Seed synthetic demo profile and generate sample resume: `uv run python scripts/seed_demo.py`.
* Development startup orchestrator (Windows): `powershell -File scripts/dev.ps1` (starts Postgres container, runs migrations, launches API on `:8000` and Vite on `:5173`).

### 10.3 Privacy & Data Rights Compliance
* In accordance with DPDP Act 2023 and GDPR:
  - `GET /me/export` produces an immutable, complete machine-readable JSON bundle of all candidate profile items, groups, facts, tags, jobs, and generated resumes.
  - `DELETE /me` executes a transactional cascading deletion across all 8 candidate-owned tables, purging all personal data from the system.

