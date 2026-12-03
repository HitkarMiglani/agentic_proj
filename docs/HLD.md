# KnapResume — High-Level Design (HLD)

**Status:** Reflects implemented backend (Build Plan Phases 0–6) and Evaluation & Tuning (Phase 7), with Web UI (Phase 8) implemented in `apps/web/` and Release (Phase 9) planned.  
**Sources:** `README.md`, `docs/BUILD_PLAN.md`, `docs/KnapResume_v3_Technical_System_Design.md`, `.github/copilot-instructions.md`, and the `apps/api/` + `engine/` codebase.

---

## 1. System Overview & Architectural Thesis

KnapResume generates **one-page, ATS-safe, job-tailored resumes** from a candidate's verified knowledge graph of structured facts.

Its core architectural principle is the strict separation of **deterministic selection** from **constrained phrasing**:

1. **Mathematical Selection (ILP):** An Integer Linear Program (`scipy.optimize.milp` / HiGHS) decides *what* goes on the page under exact line-budget, group-diversity, duplicate-suppression, and user pin/exclude constraints.
2. **Constrained LLM Usage:** The LLM never selects resume content. It is used only for:
   - Extracting structured requirements from a Job Description (`ParsedJD`).
   - Proposing rewrites of already-selected facts (`RewriteCandidates`), gated by deterministic validators (`V1`–`V4`) with automatic fallback to the stored canonical fact text.
3. **Functional Core / Imperative Shell:** All mathematical formulas (`F-01`–`F-24`), scoring, ILP formulation, validators, and fit-loop logic live in the pure `engine/` package (enforced by `import-linter` to have zero DB, network, filesystem, env, or clock dependencies). All I/O lives in `apps/api/`.

---

## 2. System Context & Container Architecture

```mermaid
flowchart TB
    subgraph Client["Client Layer"]
        APIUser["API Consumer / CLI / Tests"]
        WebUI["Web App (Phase 8: apps/web/)<br/>React 18 + Vite + TS + Design Tokens v2"]
    end

    subgraph App["FastAPI Application (apps/api — Imperative Shell)"]
        Auth["JWT Auth & Native Credentials<br/>(apps/api/auth.py, passwords.py)"]
        Routes["REST Routers<br/>/auth, /me, /facts, /jobs, /resumes"]
        Orch["Resume Generation Orchestrator<br/>(apps/api/generation.py)"]
        Adapters["Protocol Adapters<br/>OpenAIGateway | MiniLMEmbedder | TypstRenderer"]
        Repo["ScopedRepo + RLS Context<br/>(apps/api/repositories.py, db.py)"]
    end

    subgraph Core["Pure Domain Engine (engine/ — Functional Core)"]
        Score["Hybrid Scoring & Weights<br/>(pipeline.py, scoring.py, weights.py)"]
        Select["Skills, Top-K & Line Budget<br/>(selection.py)"]
        ILP["ILP Solver (HiGHS)<br/>(ilp.py)"]
        Val["Validators V1–V4 & Choice<br/>(validators.py)"]
        Fit["Page Fit Loop<br/>(layout.py)"]
    end

    subgraph Data["Persistence & Config"]
        PG[("PostgreSQL 16 + pgvector<br/>HNSW Indexes, RLS, Bytea PDFs")]
        Config["Static Config & Taxonomy<br/>config/params.yaml, taxonomy/*.yaml"]
        Tpl["Typst Template<br/>templates/resume.typ"]
    end

    subgraph External["Compute / Model Runtimes"]
        LLM["OpenAI-Compatible LLM<br/>(Gemini / vLLM / Ollama)"]
        MiniLM["SentenceTransformer<br/>all-MiniLM-L6-v2 (384-d)"]
        Typst["Python typst + pypdf<br/>(In-process PDF compile & verify)"]
    end

    APIUser -->|HTTPS + Bearer JWT| Auth
    WebUI -->|HTTPS + Bearer JWT| Auth
    Auth --> Routes
    Routes --> Repo
    Routes --> Orch
    Orch --> Score --> Select --> ILP --> Val --> Fit
    Orch --> Adapters
    Repo --> PG
    Adapters --> LLM
    Adapters --> MiniLM
    Adapters --> Typst
    Typst --> Tpl
    App --> Config
```

---

## 3. Module Boundaries & Ports/Adapters

`pyproject.toml` enforces an `import-linter` contract forbidding `engine/` from importing `sqlalchemy`, `psycopg`, `httpx`, `openai`, `apps`, `os`, `pathlib`, `time`, `datetime`, or `subprocess`.

```mermaid
flowchart LR
    subgraph ImperativeShell["apps/api/ (Imperative Shell)"]
        Main["main.py<br/>Lifespan & Error Mapping"]
        Deps["deps.py<br/>Services Container & Ctx"]
        LLMImpl["llm.py<br/>OpenAIGateway"]
        EmbImpl["embeddings.py<br/>MiniLMEmbedder"]
        RenImpl["renderer.py<br/>TypstRenderer"]
        RepoImpl["repositories.py<br/>ScopedRepo"]
    end

    subgraph Ports["Injected Protocols / Pure Data"]
        P_LLM["LLMClient Protocol"]
        P_Emb["EmbeddingProvider Protocol"]
        P_Ren["PdfRenderer Protocol"]
        P_Params["Frozen Params & Taxonomy"]
    end

    subgraph FunctionalCore["engine/ (Pure Core)"]
        Models["models.py, errors.py, params.py"]
        JD["jd.py, weights.py, text.py"]
        Scoring["scoring.py, pipeline.py"]
        Sel["selection.py, ilp.py"]
        Valid["validators.py, layout.py"]
    end

    Main --> Deps
    LLMImpl -.implements.-> P_LLM
    EmbImpl -.implements.-> P_Emb
    RenImpl -.implements.-> P_Ren
    Deps --> P_LLM & P_Emb & P_Ren & P_Params
    ImperativeShell -->|calls with immutable DTOs / NumPy arrays| FunctionalCore
```

### Key Design Patterns
- **Hexagonal Architecture (Ports & Adapters):** `create_app(...)` injects `EmbeddingProvider`, `LLMClient`, and `PdfRenderer` into `Services`, allowing unit/integration tests to substitute deterministic fakes (`tests/fakes.py`) without Postgres/LLM/Typst overhead.
- **Rate-Limited & Root-Scoped Config:** `apps/api/settings.py` resolves `.env` from the repository root, and `OpenAIGateway` enforces bounded concurrency (`asyncio.Semaphore`) plus optional inter-call pacing (`KNAP_LLM_MIN_INTERVAL_S`) for rate-limited LLM endpoints (e.g., `12.5s` for 5 RPM). Bullet rewrites are batched into a single call (`rewrite_bullets`), so a resume costs two LLM requests regardless of bullet count; a failed or wrong-length reply falls back to stored text.
- **Deterministic Ordering:** Facts are canonically sorted by `(group_id, id)` before building scoring matrices and ILP constraints so outputs are reproducible across runs.
- **Immutable Snapshots:** Each `Resume` row persists `snapshot` (JSON), `params` (JSON), `coverage`, `version`, and `pdf` (`bytea`), ensuring historical resumes never drift if `config/params.yaml` or `taxonomy/*.yaml` changes.
- **Content-Free Telemetry:** `generation.py` emits one `structlog` event per phase (`load`, `score`, `skills_topk`, `ilp`, `rewrite`, `fit`) containing only phase name, duration (`ms`), and counts—never PII, JD text, or fact text.

---

## 4. Core Runtime Flows

### 4.1 Candidate Profile & Fact Ingestion Flow

Facts must be structured (`action_verb`, `what`, `how`, `tools`, `metric_text`) and use an approved action verb from `taxonomy/verbs.yaml`.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant API as FastAPI Routes (/facts, /profile)
    participant Repo as ScopedRepo + RLS
    participant Emb as MiniLMEmbedder (384-d)
    participant Tax as Taxonomy (Alias + RapidFuzz)
    participant DB as PostgreSQL + pgvector

    User->>API: POST /facts (Bearer JWT)
    API->>API: Validate verb against taxonomy/verbs.yaml (422 if invalid)
    API->>Emb: Encode canonical_text -> 384-d L2 vector
    alt Embedder succeeds
        API->>Repo: Insert Fact (indexed=true, embedding)
    else Embedder fails
        API->>Repo: Insert Fact (indexed=false, embedding=null)
    end
    Repo->>DB: Set app.candidate_id & INSERT fact
    API-->>User: 201 Created (FactOut)

    User->>API: GET /facts/{id}/tags
    API->>Tax: Match tools/text via exact alias & RapidFuzz (ratio >= 92)
    API-->>User: Proposed skill tags

    User->>API: POST /facts/{id}/tags/confirm {skill_ids}
    API->>Repo: Upsert fact_skills (confirmed=true)
    Note over Repo,DB: Only confirmed tags contribute to scoring
```

### 4.2 Job Description Ingestion Flow (`POST /jobs`)

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant API as POST /jobs
    participant GW as OpenAIGateway (instructor)
    participant LLM as External LLM
    participant Core as engine/ (jd.py, weights.py)
    participant DB as PostgreSQL

    User->>API: POST /jobs {raw_text}
    API->>GW: parse_jd(raw_text)
    GW->>GW: Redact email/phone & strip <JOB_POSTING> tags
    GW->>LLM: System prompt + <JOB_POSTING>raw_text</JOB_POSTING> (temp=0.0)
    alt LLM succeeds
        LLM-->>GW: Validated ParsedJDDraft JSON
    else Timeout / OpenAIError / InstructorError
        GW-->>API: Raise LLMUnavailable -> HTTP 503
    end
    GW-->>API: ParsedJD
    API->>Core: resolve_requirement_skills() (alias + RapidFuzz >= 92)
    API->>Core: base_weights() -> normalised_weights()
    API->>DB: Save Job (family, seniority, parsed JSONB with weights)
    API-->>User: 201 Created (JobOut)
```

### 4.3 Resume Generation Pipeline (`POST /jobs/{id}/resumes`)

Notice that **Skills & Top-K** runs *before* **ILP Selection** because `L_skills` and `L_topK` must be subtracted from `L_page` to compute the remaining line budget `L` (`F-14`).

```mermaid
flowchart TD
    Start(["POST /jobs/{id}/resumes<br/>{pins, excludes}"]) --> Load["1. Load Profile & Canonicalize<br/>Sort facts by (group_id, id)"]
    Load --> EmbedReq["2. Embed JD Requirements<br/>MiniLM (384-d)"]
    EmbedReq --> Score["3. Hybrid Scoring (engine/pipeline.py)<br/>Cosine + BM25 + Confirmed Tag Match<br/>-> fused score s_jk, covers a_jk, R_j"]
    Score --> SkillsTopK["4. Skills & Top-K Sections (engine/selection.py)<br/>Family-ordered skills + Top-K pub/cert/ach<br/>Compute L_skills, L_topK, static_lines"]
    SkillsTopK --> Budget["5. Line Budget (F-14)<br/>L = L_page - L_static - L_skills - L_topK"]
    Budget --> ILP["6. ILP Selection (engine/ilp.py — HiGHS)<br/>Maximize relevance - soft must-have penalty<br/>Constraints: <=4/group, G_max=6, no dup pairs (cos>=0.92),<br/>budget <= L, pins=1, excludes=0"]
    ILP -->|Infeasible pins| Err409(["HTTP 409 ILP_INFEASIBLE"])
    ILP -->|Selected facts| Rewrite["7. Batched Constrained Rewrite (asyncio.Semaphore)<br/>Single LLM call: 3 candidates/bullet @ temp=0.2"]
    Rewrite --> Validate{"8. Validators V1–V4<br/>V1: Numbers exact<br/>V2: Tools gazetteer<br/>V3: Verb <= original<br/>V4: Length & ASCII"}
    Validate -->|Pass| PickBest["Select highest-scoring valid rewrite"]
    Validate -->|All 3 fail or LLMUnavailable| Fallback["Deterministic Fallback:<br/>Use stored canonical fact.text"]
    PickBest --> Render["9. Typst Render (templates/resume.typ)<br/>Compile snapshot.json -> PDF + pypdf count"]
    Fallback --> Render
    Render --> PageCheck{"pages == 1?"}
    PageCheck -->|No & iter <= 3| Resolve["Update measured c_j, re-solve ILP"] --> Render
    PageCheck -->|No & iter > 3| GreedyDrop["Greedy drop lowest R_j / c_j<br/>(excluding pins)"] --> Render
    PageCheck -->|Yes| Persist["10. Persist Immutable Resume<br/>snapshot JSONB, PDF bytea, coverage %, params"]
    Persist --> Done(["201 Created (ResumeOut)"])
```

---

## 5. Data & Multi-Tenant Security Architecture

### 5.1 Entity-Relationship Model

```mermaid
erDiagram
    CANDIDATES ||--o{ EDUCATION : has
    CANDIDATES ||--o{ GROUPS : owns
    CANDIDATES ||--o{ SECTION_ITEMS : owns
    CANDIDATES ||--o{ CANDIDATE_SKILLS : declares
    CANDIDATES ||--o{ JOBS : submits
    CANDIDATES ||--o{ RESUMES : owns

    GROUPS ||--o{ FACTS : contains
    FACTS ||--o{ FACT_SKILLS : tagged_with
    SKILLS ||--o{ FACT_SKILLS : referenced_by
    SKILLS ||--o{ SKILL_ALIASES : known_as
    SKILLS ||--o{ CANDIDATE_SKILLS : referenced_by
    JOBS ||--o{ RESUMES : generates

    CANDIDATES {
        int id PK
        text subject UK
        text name
        text email UK
        text password_hash
        text phone
        text headline
        text location
    }
    FACTS {
        int id PK
        int candidate_id FK
        int group_id FK
        text action_verb
        text what
        text how
        text[] tools
        text metric_text
        text canonical_text
        vector_384 embedding "HNSW cosine index"
        boolean indexed
    }
    JOBS {
        int id PK
        int candidate_id FK
        text raw_text
        text family
        text seniority
        jsonb parsed
    }
    RESUMES {
        int id PK
        int candidate_id FK
        int job_id FK
        int version
        jsonb snapshot
        bytea pdf
        float coverage
        jsonb params
    }
```

### 5.2 Defense-in-Depth Isolation & Data Rights
- **Authentication:** Stateless HS256 JWT verification (`Authorization: Bearer <token>` with `sub` and `exp`); candidate row is auto-provisioned on first request.
- **Application Scoping:** Every candidate-owned query goes through `ScopedRepo(session, candidate_id, Model)` (`apps/api/repositories.py`), raising `NotFound` (HTTP 404) on cross-candidate access.
- **Database Row-Level Security (RLS):** `alembic/versions/0001_initial.py` enables `FORCE ROW LEVEL SECURITY` on all 8 candidate-scoped tables (`education`, `groups`, `facts`, `fact_skills`, `candidate_skills`, `section_items`, `jobs`, `resumes`), binding each transaction via `app.candidate_id` (effective when connected as a non-superuser Postgres role).
- **Data Rights:** `GET /me/export` returns a full JSON bundle of candidate data; `DELETE /me` cascades across all candidate tables.

---

## 6. Implementation Status & Known Deviations

| Area | Status / Note |
| :--- | :--- |
| **Backend (Phases 0–6)** | Implemented (`engine/`, `apps/api/`, `alembic/`, `taxonomy/`, `templates/resume.typ`, `config/params.yaml`, `.env` + `infra/docker-compose.yml` on port `5433`). |
| **Test Suite & Gates** | 93 unit/integration tests passing (including Gate 6 end-to-end API, PDF, isolation, and log-PII checks with `FakeLLM`, stubbed LLM gateway & pacing tests, and Gate 7 evaluation/metrics tests); 1 optional live-LLM test gated behind `KNAP_RUN_LIVE_LLM=1`. `ruff`, `mypy --strict` (39 files), `lint-imports`, Gate 3 ILP benchmark (`200×30` `p95 = 47.27 ms < 50 ms`), and live `uvicorn` + Docker Postgres (`5433`) smoke test (`GET /me` -> `200`) all verified green. Gate 6 live-LLM p95 latency (`< 15s`) remains to be benchmarked. |
| **Phase 7 (Eval & Tuning)** | Implemented and Gate 7 passed (`eval/` golden set with 5 profiles across 5 job families, 5 JDs, 650 relevance labels, `eval.run` harness, and grid search parameter tuning in `eval.tune`). Automated CI metrics: NDCG@8 = 0.9303 (target $\ge 0.75$), Recall@10 = 0.9084 (target $\ge 0.85$), must-have coverage = 100% (target $\ge 98\%$), ILP p95 = 9.44 ms (target $< 50$ ms), first-try pass rate = 86.7% (target $\ge 85\%$), invented numbers/tools = 0 (target $0$). Full report in `eval/report.md`. |
| **Phase 8 (Web UI)** | Stages 8.1–8.6 implemented in `apps/web/` using Vite + React + TypeScript and native API auth. Stage 8.7 (axe a11y audit) and Gate 8 Playwright E2E run remain to be executed. |
| **Phase 9 (Release)** | Planned (deployment hardening, secrets verification, production backups). |
| **Design Doc Deviations** | Uses Python `typst` package instead of `typst` CLI, `pypdf` text extraction instead of `pdftotext`, regex tokenizer instead of `spaCy`, and stores PDFs in Postgres `bytea` rather than external object storage. |
