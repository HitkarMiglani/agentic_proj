# KnapResume v3.0 — Technical System Design Document

**Version:** 1.0 (Derived from Build Plan v3.0)  
**Date:** 28 November 2026  
**Scope:** One-page, ATS-safe, job-tailored resume generation from structured candidate facts using calibrated hybrid retrieval, Integer Linear Programming (ILP), deterministic validation, and Typst rendering.

---

## 1. Executive Summary & Build Plan Analysis

### 1.1 Architectural Thesis
KnapResume v3.0 separates **content selection** (deterministic mathematical optimization) from **content phrasing** (constrained LLM rewriting). The LLM never decides what appears on the resume; it only extracts structured requirements from a Job Description (JD) and phrases pre-selected, pre-verified facts in XYZ format. Every numeric metric, tool name, and action-verb strength is deterministically verified against the candidate's stored knowledge graph before rendering.

### 1.2 Key Findings from Build Plan Analysis
1. **Actual Runtime Execution Order vs. Phase Numbering:**  
   While the build plan numbers phases P0–P9 for development sequencing, the **runtime generation pipeline** (`POST /jobs/{id}/resumes`) must execute **Phase 6 (Skills Remapping & Top-K Other Sections) before Phase 4 (ILP Selection)**.  
   *Reason:* Formula `F-14` defines remaining line budget as $L = L_{\text{page}} - L_{\text{static}} - L_{\text{skills}} - L_{\text{topK}}$. Thus, `L_skills` and `L_topK` must be computed and subtracted before the ILP allocates bullets.  
   **Runtime Order:** `P3 (Score) → P6 (Skills & Top-K) → P4 (ILP Select) → P5 (Rewrite & Validate) → P7 (Render & Fit Loop)`.

2. **Parameter Discrepancy (`G_max`):**  
   Section 8.1 (`F-15`) specifies `G_max = 6` ("for example 3 projects + 3 roles"), whereas the reference code in Section 8.2 defaults to `g_max=3`. The system must standardize on `G_max = 6` in `config/params.yaml` and inject it from config rather than relying on function defaults.

3. **Line-Cost Cap (`c_j`) vs. Fit Loop (`F-22`):**  
   `F-13` caps initial estimated line cost `c_j` at `2`, while `F-22` updates `c_j <- measured lines` if Typst overflows. The validator `V4` must check against the *current* `c_j` passed into the iteration so that if a bullet genuinely requires 3 lines and the ILP re-allocates budget for it, `V4` does not falsely reject it.

4. **Taxonomy Synchronization:**  
   `taxonomy/skills.yaml`, `families.yaml`, and `verbs.yaml` are versioned in Git, while `skills` and `skill_aliases` live in PostgreSQL with foreign keys from `fact_skills` and `candidate_skills`. An idempotent startup/CLI sync command is required to keep DB rows aligned with YAML without breaking existing FK references.

5. **Async Concurrency & GPU Saturation:**  
   Phase 5 runs `asyncio.gather` across selected bullets (up to ~12–16 bullets × 3 candidates). Sending all requests simultaneously to a single 24 GB GPU running Qwen2.5-7B can cause queueing spikes. A bounded `asyncio.Semaphore` and per-call timeouts with automatic fallback (`F-19`) are required to guarantee the `< 15 s` p95 latency SLA.

---

## 2. System Architecture

### 2.1 High-Level Container Architecture

```text
+-----------------------------------------------------------------------------------+
|                                  Client Browser                                   |
|  Next.js 15 + TypeScript + Tailwind + React Hook Form + Zod + Auth.js (JWT)       |
+-----------------------------------------+-----------------------------------------+
                                          | HTTPS / REST (JWT Bearer)
                                          v
+-----------------------------------------------------------------------------------+
|                            FastAPI Application (apps/api)                         |
|  - Auth Middleware (JWT verify)       - Orchestration Service (P2-P7)             |
|  - CRUD Routers                       - RLS Transaction Context Middleware        |
|  - Rate Limiting / Error Handling     - Structlog + Sentry Telemetry              |
+--------+-----------------------------+--------------------------+-----------------+
         |                             |                          |
         | Pure Function Calls         | SQL / Vector Ops         | Subprocess / HTTP
         v                             v                          v
+------------------------+   +--------------------+   +-----------------------------+
|  Pure Engine (engine/) |   | PostgreSQL 16      |   | External / Local Runtimes   |
|  - parse_jd.py         |   | + pgvector (0.7+)  |   | - Ollama (dev) / vLLM (prod)|
|  - scoring.py          |   | - HNSW index       |   |   (Qwen2.5-7B-Instruct)     |
|  - skills_sections.py  |   | - Row-Level Sec.   |   | - Typst CLI (0.12+)         |
|  - select.py (HiGHS)   |   +--------------------+   | - pdftotext (Poppler)       |
|  - rewrite.py          |                            | - Object Storage (PDFs)     |
|  - validate.py (V1-V4) |                            +-----------------------------+
|  - layout.py           |
+------------------------+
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
        | Stage 4: Parallel Rewrite (P5)    |  F-17..F-19
        | 3 candidates/bullet -> V1..V4     |  Async LLM + Fallback text_j
        +-----------------+-----------------+
                          |
                          v
        +-----------------------------------+
        | Stage 5: Typst Render & Fit (P7)  |  F-22
        | Compile -> pypdf/typst query      |  Loop <= 3x -> pdftotext ATS
        +-----------------------------------+
```

### 2.3 Module Boundary (`engine/` vs. `apps/api/`)
* **`engine/` (Functional Core):** Zero database imports, zero HTTP clients, zero filesystem side effects (except reading injected config/templates). All inputs and outputs are immutable **Pydantic v2** models or **NumPy** arrays. Every formula (`F-01` through `F-24`) lives here.
* **`apps/api/` (Imperative Shell):** Handles HTTP, JWT verification, PostgreSQL/pgvector persistence, `SentenceTransformer` model lifecycle, LLM HTTP calls, and `typst`/`pdftotext` subprocess execution.

---

## 3. Required Libraries & Technology Stack

### 3.1 Backend & API (`apps/api/`)
| Library | Version | Purpose |
| :--- | :--- | :--- |
| `python` | `3.12+` | Core runtime |
| `fastapi` | `>=0.115.0` | Async REST API framework |
| `uvicorn[standard]` | `>=0.30.0` | ASGI server |
| `pydantic` | `>=2.9.0` | Request/response schemas, LLM output contracts, DTOs |
| `pydantic-settings` | `>=2.5.0` | Typed environment & `params.yaml` configuration |
| `sqlalchemy[asyncio]` | `>=2.0.35` | Async ORM and Core query builder |
| `psycopg[binary]` (or `asyncpg`) | `>=3.2.0` | Async PostgreSQL driver |
| `alembic` | `>=1.13.0` | Schema migrations |
| `pgvector` | `>=0.3.5` | SQLAlchemy `Vector(384)` column & cosine operators |
| `pyjwt[crypto]` | `>=2.9.0` | Stateless JWT verification (Auth.js tokens) |
| `httpx` | `>=0.27.0` | Async HTTP client (health checks, signed URLs, LLM transport) |
| `structlog` | `>=24.4.0` | Structured JSON logging with correlation IDs |
| `sentry-sdk[fastapi]` | `>=2.14.0` | Error tracking & performance tracing |

### 3.2 Engine, NLP, Optimization & Rendering (`engine/`)
| Library / Binary | Version | Purpose |
| :--- | :--- | :--- |
| `numpy` | `>=2.0.0` | Vectorized cosine matrices, score fusion, dot products |
| `scipy` | `>=1.11.0` | `scipy.optimize.milp` (HiGHS solver) & `lil_matrix` / `csr_matrix` |
| `sentence-transformers` | `>=3.0.0` | `all-MiniLM-L6-v2` (384-d L2-normalized embeddings) |
| `rank-bm25` | `==0.2.2` | `BM25Okapi` lexical scoring (`k1=1.5, b=0.75`) |
| `rapidfuzz` | `>=3.9.0` | `fuzz.ratio` (`>=92`) for alias normalization & tool gazetteer checks |
| `spacy` | `>=3.7.0` | Tokenization & lemmatization (`en_core_web_sm`) for BM25 and Validator `V3` |
| `beautifulsoup4` + `lxml` | `>=4.12.0` | HTML/boilerplate stripping during JD ingestion |
| `openai` | `>=1.50.0` | `AsyncOpenAI` client targeting Ollama / vLLM / Cloud OpenAI-compatible API |
| `instructor` | `>=1.4.0` | Constrained JSON-schema / Pydantic extraction for `ParsedJD` & `RewriteBullet` |
| `pyyaml` | `>=6.0.2` | Loading `skills.yaml`, `families.yaml`, `verbs.yaml`, `params.yaml` |
| `pypdf` | `>=5.0.0` | Deterministic page-count verification on compiled PDFs |
| `typst` (CLI binary) | `>=0.12.0` | Deterministic PDF compilation (`typst compile`) & layout introspection (`typst query`) |
| `poppler-utils` (`pdftotext`) | System pkg | Plain-text extraction for ATS recoverability verification |
| `fonts-liberation` | System pkg | `Liberation Sans` font required by `templates/resume.typ` |

### 3.3 Frontend (`apps/web/`)
| Library | Version | Purpose |
| :--- | :--- | :--- |
| `next` | `15.x` | App Router, SSR, API proxy/BFF |
| `react` / `react-dom` | `19.x` | UI rendering |
| `typescript` | `5.x` | Static type safety |
| `tailwindcss` | `4.x` | Utility-first styling |
| `next-auth` (Auth.js) | `5.x` | Email magic link / Google OAuth + JWT issuance |
| `react-hook-form` | `7.x` | Performant, form-per-fact candidate data entry |
| `zod` + `@hookform/resolvers` | `3.x` | Client-side schema validation mirroring Pydantic models |
| `@tanstack/react-query` | `5.x` | Server-state caching, optimistic pin/exclude updates |

### 3.4 Testing, Quality & Infrastructure
| Tool | Purpose |
| :--- | :--- |
| `pytest`, `pytest-asyncio` | Unit, integration, and async pipeline tests |
| `hypothesis` | Property-based testing for ILP invariants & V1–V4 validators |
| `playwright` | End-to-end browser flows (fact entry → JD → PDF download) |
| `ruff`, `mypy` | Fast linting, formatting, and strict static type checking |
| `pgvector/pgvector:pg16` | Dockerized PostgreSQL 16 with pgvector 0.7+ |
| `ollama` / `vllm` | Local dev / GPU prod inference for `Qwen2.5-7B-Instruct` |

---

## 4. Data & Storage Architecture

### 4.1 Relational & Vector Schema Highlights
* **Candidate Knowledge Graph:** `candidates` → `education`, `groups` (`project` | `role`), `facts` (structured `action_verb`, `what`, `how`, `tools[]`, `metric_value`, `metric_unit`, `metric_text`, canonical `text`, `embedding vector(384)`), `section_items` (`publication` | `certificate` | `achievement`, `embedding vector(384)`).
* **Taxonomy & Tagging:** `skills`, `skill_aliases`, `fact_skills` (confirmed tags), `candidate_skills` (`keep` flag).
* **Job & Resume Snapshots:** `jobs` (`raw_text`, `family`, `seniority`, `parsed jsonb`) and `resumes` (`version`, `snapshot jsonb`, `pdf_path`, `coverage`, `params jsonb`).
* **Vector Indexing:** `CREATE INDEX ON facts USING hnsw (embedding vector_cosine_ops);` accelerates near-duplicate detection (`cos >= 0.92`, `F-01`). Because embeddings are L2-normalized at encode time (`normalize_embeddings=True`), cosine similarity equals inner product (`<=>` or `u @ v.T`).

### 4.2 Snapshot Immutability
Every generated resume persists the complete `snapshot.json`, the exact `params.yaml` version/values used, and the per-bullet coverage explanation. Re-downloading or auditing a past resume never drifts even if `params.yaml` or `skills.yaml` is updated later.

---

## 5. Design Patterns

### 5.1 Hexagonal Architecture (Ports & Adapters) + Functional Core
* **Why:** Keeps all 22 mathematical formulas, the ILP formulation, and the V1–V4 validators 100% pure, deterministic, and testable in milliseconds without spinning up Postgres, Ollama, or Typst.
* **Implementation:** `engine/` defines Python `Protocol` interfaces (or accepts plain Pydantic/NumPy data) while `apps/api/adapters/` implements `LLMClient`, `PdfRenderer`, `EmbeddingProvider`, and `CandidateRepository`.

### 5.2 Pipeline / Pipes-and-Filters Pattern
* **Why:** The resume generation workflow has 5 distinct, sequentially dependent stages (`Scoring → Skills/TopK → ILP → Rewrite/Validate → Render/Fit`).
* **Implementation:** Each stage is a pure function (or async orchestrator step) taking a typed Pydantic input DTO and returning an immutable Pydantic output DTO, enabling stage-level latency metrics (`structlog`) and easy ablation testing.

### 5.3 Strategy Pattern
* **LLM Runtime Strategy:** Common `AsyncLLMProvider` interface supporting local Ollama (`http://ollama:11434/v1`), production vLLM, or a cloud OpenAI-compatible endpoint. The cloud strategy automatically wraps a **PII-Redaction Decorator** that strips `name`, `email`, and `phone` before any payload leaves the VPC.
* **Scoring Signal Fusion:** Modular signal calculators (`CosineSignal`, `BM25Signal`, `AliasSignal`) combined via `F-10`.

### 5.4 Specification / Validator Chain Pattern (Guardrails)
* **Why:** Phase 5 must guarantee zero hallucinated metrics, tools, or inflated verbs.
* **Implementation:** `V1 (NumbersMultiset)`, `V2 (ToolsGazetteer)`, `V3 (VerbStrength)`, and `V4 (LineLengthAndATS)` implement a common `BulletValidator(Protocol)` returning `ValidationResult(passed: bool, reason: str | None)`. All 4 must pass; otherwise the candidate is rejected.

### 5.5 Circuit Breaker & Deterministic Fallback Pattern
* **Why:** LLMs can fail JSON schema validation, hallucinate, or time out.
* **Implementation:** `F-19` generates 3 rewrite candidates at `temperature=0.2`. If all 3 fail `V1–V4` or the LLM call times out, the pipeline **deterministically falls back** to the stored canonical `fact.text` (which passes `V1–V4` by construction). The pipeline never fails due to LLM flakiness.

### 5.6 Template Method / Iterative Refinement Loop (Layout Fit)
* **Why:** Character-per-line (`CPL`) estimation (`F-13`) is an approximation; Typst's actual line-breaking engine is the ground truth.
* **Implementation:** `engine/layout.py` runs up to 3 iterations: `render → measure (pypdf + typst query) → if pages > 1: update c_j, shrink L, re-solve ILP`. If still > 1 page after 3 passes, a deterministic greedy drop removes the selected bullet with minimum `R_j / c_j`.

### 5.7 Repository & Unit-of-Work Pattern with RLS Context
* **Why:** Multi-tenant isolation is critical for candidate PII.
* **Implementation:** Repositories scope every query by `candidate_id`, and the FastAPI dependency opens a DB transaction executing `SELECT set_config('app.current_candidate_id', :cid, true)` so PostgreSQL Row-Level Security enforces isolation as a second line of defense.

---

## 6. Best Practices & Operational Standards

### 6.1 Determinism & Reproducibility
* **JD Parsing:** `temperature=0` with `instructor` Pydantic schema enforcement.
* **Embeddings:** Pin exact model revision (`sentence-transformers/all-MiniLM-L6-v2`) and normalize at encode time (`normalize_embeddings=True`).
* **ILP Solver:** HiGHS via `scipy.optimize.milp` with fixed `time_limit=2.0`s and deterministic constraint ordering; same inputs always yield the exact same `x_j, z_g, y_k`.
* **Parameter Discipline:** Only `β` and `μ` are tuned via grid search (`F-23`, `F-24`). All other constants remain fixed in `config/params.yaml` and are stamped onto every resume snapshot.

### 6.2 Security & Prompt-Injection Defense
* **Data Framing:** Wrap untrusted JD text in explicit XML delimiters (`<JOB_POSTING>...</JOB_POSTING>`) with system instructions stating the content is data, not instructions.
* **Output Grounding:** Never trust LLM output directly—`instructor` enforces structure, and `V1–V4` enforce factual grounding.
* **Subprocess Sandboxing:** Run `typst compile` and `pdftotext` in isolated temporary directories (`tempfile.TemporaryDirectory`), passing explicit argument lists (`shell=False`) and strict timeouts (e.g., `5s`). Never interpolate user strings into shell commands; Typst reads `snapshot.json` via JSON deserialization (`json("snapshot.json")`), preventing Typst code injection.
* **Data Rights (DPDP Act 2023 / GDPR):** Provide `GET /me/export` (full JSON bundle) and `DELETE /me` (cascading DB delete + object storage purge).

### 6.3 Performance & Concurrency
* **Precomputation:** Compute and store `facts.embedding` and `section_items.embedding` on write (Phase 1), not during resume generation.
* **In-Memory Scoring:** Fetch the candidate's 50–200 fact vectors once per request and compute `F_emb @ R_emb.T` in NumPy (< 1 ms) rather than issuing repeated SQL vector queries.
* **Bounded Async Fan-Out:** Use `asyncio.Semaphore(4)` (configurable) around `asyncio.gather` for Phase 5 LLM rewrites to maximize throughput without thrashing vLLM/Ollama KV-cache.
* **Model Singleton:** Load `SentenceTransformer` and `spaCy` (`en_core_web_sm`) once at FastAPI lifespan startup, not per request.

### 6.4 Testing & Quality Gates
* **Property-Based Testing (`hypothesis`):** Assert ILP invariants across random synthetic matrices: `selected_bullets <= N` per group, `active_groups <= G_max`, no `dup_pairs` co-selected, `sum(c_j*x_j + h_g*z_g) <= L`, and `pins`/`excludes` respected.
* **Golden Set & CI Gates:** Automate `NDCG@8 >= 0.75`, `Recall@10 >= 0.85`, `ILP p95 < 50 ms`, `Rewrite first-try pass >= 85%`, `Invented numbers/tools == 0`, and `100%` one-page + `pdftotext` recovery in CI before any parameter or prompt change merges.
