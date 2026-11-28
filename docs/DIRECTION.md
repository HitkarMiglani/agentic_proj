# DIRECTION.md — KnapResume v1

Owner: Hitkar Miglani (human). Only the human edits this file.
Status: Approved 2026-11-28 from "KnapResume: Embedding + ILP Build Plan" v3.0 (hereafter "the Plan").
Every line marked ASSUMPTION or TBD needs a human answer; see Open Questions at the bottom.

## Purpose

After this project, a job seeker can store their career facts once as structured records and, for any job description (JD) they paste, receive a one-page, ATS-safe, job-tailored resume PDF in which every bullet comes from a stored fact, every selection is explained by the JD requirements it covers, and nothing is invented. The selection is made by a deterministic optimiser (ILP); the LLM only extracts JD requirements and rephrases chosen bullets.

## Goals

| ID | Goal | Success criterion (measured on the Plan's golden set unless stated) | Deadline |
| --- | --- | --- | --- |
| G-1 | Produce a usable one-page resume for any JD | 100% of golden cases render to exactly 1 page; 100% of bullet text recoverable by pdftotext; end-to-end generation p95 < 15 s | Week 8 (absolute date TBD, see Q1) |
| G-2 | Tailor content to the JD | Must/nice classification ≥ 90% vs hand labels; NDCG@8 ≥ 0.75 and ≥ cosine-only + 0.05; coverable must-haves covered in ≥ 98% of cases | Week 8 |
| G-3 | Never fabricate | 0 invented numbers or tools in a manual audit of 100 bullets; rewrite first-try validator pass rate ≥ 85% | Week 8 |
| G-4 | Make every selection explainable and controllable | 100% of selected bullets show covered requirements and winning signal (tag, keyword, meaning); pin/exclude changes are honoured on the next generation in 100% of end-to-end tests | Week 8 |
| G-5 | Beat the candidate's own resume | Recruiter blind comparison, 50 pairs: win-rate p̂ > 0.6 and Wilson 95% lower bound > 0.5 (with 50 non-tie pairs this means ≥ 32 wins) | Week 8 |
| G-6 | Be reproducible | Same inputs and same versions give identical selection on 100% of repeated golden runs; every resume snapshot stores its params version | Week 8 |
| G-7 | Launch securely and lawfully | Production release with per-candidate isolation (JWT filter + row-level security), TLS, encrypted storage, export and delete-account endpoints working | Week 8 |

## Constraints

| ID | Constraint | Reason |
| --- | --- | --- |
| C-1 | 8 weeks; capacity equal to 2 developers (Plan: "Developer 1 platform, Developer 2 engine"). In this agent-run project the two lanes are executed by agents. | Plan timeline |
| C-2 | Technology stack is fixed by Plan §2 (Python 3.12, FastAPI, Pydantic v2, SQLAlchemy/Alembic, PostgreSQL 16 + pgvector, all-MiniLM-L6-v2, rank-bm25, RapidFuzz, spaCy, Gemini API via OpenAI-compatible endpoint [updated 2026-11-28 from Qwen2.5-7B via Ollama/vLLM due to host capacity], instructor, SciPy milp/HiGHS, Typst, Next.js 15 + TypeScript + Tailwind, pytest/hypothesis/Playwright, Docker Compose, GitHub Actions, structlog, Sentry). | Plan change control: stack changes need a PR to the Plan |
| C-3 | Formulas F-01 to F-24, parameter values (Plan Appendix A) and schemas change only through a PR to the Plan. | Plan change control |
| C-4 | The LLM extracts and phrases; it never decides what goes on the page. | Plan principle 1; keeps selection explainable (G-4) |
| C-5 | Only stored facts appear; numbers, tools and verb strength are checked against storage (validators V1–V4). | Plan principle 2; G-3 |
| C-6 | Selection is deterministic: JD parsing at temperature 0, deterministic ILP. | Plan principle 3; G-6 |
| C-7 | Only β and μ are tuned; all other parameters are fixed, library defaults, or measured once. | Plan principle 5 |
| C-8 | Comply with India DPDP Act 2023 and GDPR principles: data export and account deletion. | Plan §13; legal |
| C-9 | Gemini Cloud API (OpenAI-compatible) by default (updated 2026-11-28; local Ollama/vLLM exceeded host capacity). Always send only the single fact or JD with name, email and phone removed (R-20). | Plan §13; privacy |
| C-10 | Output is one A4 page, single column, one template, ATS-safe characters. | Plan scope and §11 |
| C-11 | Budget for hosting, GPU (1 × 24 GB) or cloud LLM: TBD (Q2). | Spend is reserved for the human |

## Non-goals (v1)

- Importing old resumes or free text.
- Multiple templates, multi-page resumes, cover letters.
- Recency, quality, seniority or skill-inheritance scores (only if a later ablation proves a gain).
- Cross-encoder reranking, learned weights, ESCO/O*NET import.
- A job queue, unless the latency goal in G-1 cannot be met without one.
- Tuning any parameter other than β and μ.

## Priorities

Confirmed Priorities in Q6 (human-approved). Ranked:

1. G-3 Never fabricate
2. G-7 Secure and lawful launch
3. G-1 Usable one-page resume
4. G-6 Reproducible
5. G-2 Tailoring quality
6. G-4 Explainable and controllable
7. G-5 Recruiter preference

Tie rule: the higher-ranked goal wins. If two options serve the same goal equally, choose the one cheaper to reverse; if still tied, choose the smaller change.

## Risk appetite

Agents may do without asking:
- Refactor code inside one component when all gates stay green.
- Add a dependency that is already named in C-2, or a dev-only tool (linters, test helpers) with a pinned version and an open-source licence compatible with commercial use.
- Change design tokens, components, naming, test strategy, internal module structure.
- Create, reset and seed local and CI databases.
- Spend: none beyond free tiers. CONFIRMED (Q3).

Agents must escalate:
- Any new runtime dependency not in C-2.
- Any change to a formula, a parameter value, or a database schema in a way that conflicts with the Plan (C-3).
- Any spend, paid account, or cloud resource.
- Enabling a cloud LLM in any environment that holds real candidate data.
- Missing a goal metric at a milestone exit gate.

## Autonomy boundaries

| Delegated to agents | Reserved for the human |
| --- | --- |
| Stack details within C-2 (library minor versions, config) | Scope: adding or removing goals, non-goals, requirements classed Must |
| Code patterns, module layout, naming | Priority order |
| UX flows, design system, copy | Spend and choice of hosting provider |
| Test strategy and test data (synthetic) | Public release (go/no-go) |
| Interpreting ambiguous requirements, logged as a D- decision | Deleting any real candidate data outside the user-initiated delete flow |
| Measuring c_0, CPL, L_page as the Plan defines | Accepting a missed quality gate |
| Running β/μ grid search as the Plan defines | Recruiting volunteers, annotators and recruiters for evaluation |
|  | Changing the Plan (C-3) |

## Glossary

- ATS: applicant tracking system; software that parses resumes as plain text.
- Fact (bullet): one stored achievement record (action verb, what, how, tools, optional metric) belonging to one group.
- Group: a project or role that owns facts and has a header line on the resume.
- Section item: a publication, certificate or achievement.
- JD: job description text pasted by the candidate.
- Requirement (k): one structured need extracted from a JD (text, skill label, kind, importance, mentions).
- Must-have / nice-to-have: requirement importance as stated in the JD.
- Taxonomy: hand-built YAML of job families, skills, aliases and verb strengths.
- Alias: alternative spelling of a skill (k8s → Kubernetes).
- Unresolved term: a skill label that matches no alias; shown to the candidate, never auto-added.
- Embedding: 384-dimension vector from all-MiniLM-L6-v2.
- BM25: keyword-overlap score (rank-bm25 BM25Okapi).
- s_jk: fused relevance score of fact j for requirement k (F-10).
- a_jk: 1 if fact j covers requirement k (s_jk ≥ θ), else 0 (F-11).
- ILP: integer linear program that selects bullets under the page budget (F-15).
- Coverage %: 100 × weighted share of requirements covered by selected bullets (F-16).
- Gap: a requirement not covered; labelled "no stored fact covers this" or "dropped for space".
- XYZ format: "Accomplished X as measured by Y, by doing Z"; X-by-Z when no metric exists.
- Validators V1–V4: deterministic checks on numbers, tools, verb strength and length.
- Fallback: the stored canonical sentence used when no rewrite passes validators.
- Pin / exclude: candidate forces a bullet in or out of the next selection.
- Snapshot: frozen JSON of a generated resume, including all versions and parameters.
- Golden set: evaluation data (20 profiles × 10 JDs, relevance labels, recruiter pairs).
- β: keyword share in the fused score (tuned). μ: must-have shortfall penalty (tuned).
- NDCG@8: ranking-quality metric used to tune β (F-23).
- Wilson interval: confidence interval for the recruiter win-rate (F-24).

## Change protocol

```text
Change protocol. Only the human edits this file. To change direction:
1. Human states the change in plain words under Pending Changes at the bottom of this file.
2. The lead agent runs an impact analysis: which goals, requirements (R-), tasks (T-), decisions (D-), and code areas are affected, with each item's fate (keep, revise, drop, redo) and a cost estimate.
3. Human approves or rejects the analysis. Nothing else changes before approval.
4. Agents apply it in order: DIRECTION.md (human edit), SPEC.md, ENGINEERING.md and DESIGN.md, BACKLOG.md, code. Superseded items are marked, never deleted. A decision D- is logged for the change.
5. Reviewer agent audits the whole set and reports any leftover contradictions before work resumes.
```

## Open Questions (interview, answer to finalise this file)

Each has options and the recommended default. Until answered, agents proceed on the default only where the item is not reserved for the human.

| Q | Question | Options | Accepted default |
| --- | --- | --- | --- |
| Q1 | Project start date (turns "Week N" into dates) | a) 2026-11-30 b) 2027-01-04 c) other | a) 2026-11-28, so Week 8 ends 2027-01-23 |
| Q2 | Hosting and LLM budget per month (C-11) | a) one VM with 1 × 24 GB GPU for Qwen2.5-7B b) CPU VM / local dev + Gemini cloud API (OpenAI-compatible) with PII stripping c) local/dev only until launch decision | b) Gemini cloud API with PII stripping (updated 2026-11-28) |
| Q3 | Spend agents may approve without asking | a) 0 b) up to a fixed monthly amount you name c) per-item approval | a) 0 |
| Q4 | Sign-in method (Plan says "email magic link or Google") | a) magic link only b) Google only c) other | c) start with a default email and password (JWT-based) then add Google or magic link later |
| Q5 | Release audience | a) closed beta (invited users) b) public launch | a) closed beta(defaults to 1 user and 1 tester) |
| Q6 | Confirm priority order above | a) as drafted b) G-1 before G-7 c) your order | a) as drafted |
| Q7 | Who supplies evaluation people (20 volunteer profiles, 2 annotators, recruiters for 50 blind pairs) | a) you recruit b) synthetic profiles only, recruiters by you c) defer G-5 to after launch | b) synthetic profiles only, recruiters by you |
| Q8 | Plan conflict: G_max is 6 in Appendix A but the reference code defaults to g_max=3 | a) 6 (Appendix A) b) 3 c) other | a) 6, Appendix A is the parameter registry |

## Pending Changes

None.

## Self-Check

| Rubric item | Result | Evidence |
| --- | --- | --- |
| Every goal has a metric | Pass | G-1 to G-7 each have numeric criteria in the Goals table |
| Every constraint has a reason | Pass | Reason column filled for C-1 to C-11 |
| Non-goals exist | Pass | Six items under Non-goals |
| No invented numbers | Pass | All thresholds from Plan §12.5, §13, §14; "≥ 32 wins" is computed from F-24 with n = 50 and z = 1.96 |
| Assumptions marked | Pass | C-1, Priorities, Risk appetite spend, Q1–Q8 (all confirmend) |
| Interview step done | Pass | Questions written as Q1–Q8 with approved defaults |
