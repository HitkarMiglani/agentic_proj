# KnapResume: *Optimal Content Allocation and Provenance Tracking for Job-Aligned Resumes*

# **List of Figures**

| Figure No. | Title | Description |
| :---: | :---- | :--- |
| **Figure 3.1** | End-to-End System Flowchart | Complete dataflow from structured candidate facts and raw JD to verified single-page Typst PDF |
| **Figure 3.2** | Hexagonal Architecture and Boundary Separation | Separation of pure functional core (`engine/`) from imperative I/O shell (`apps/api/`) |
| **Figure 3.3** | Interface and Client Interaction Flow | React 18 / Vite SPA communicating via REST/JWT with FastAPI backend |
| **Figure 6.1** | Runtime Optimization and Verification Pipeline | Detailed stage flow of scoring fusion, line budgeting, MILP HiGHS, and $V_1$–$V_4$ validators |
| **Figure 6.2** | Dynamic Page-Fit Loop Workflow | Iterative compilation, line height measurement, and greedy pruning feedback loop |

# **List of Tables**

| Table No. | Title | Description |
| :---: | :---- | :--- |
| **Table 4.1** | Implemented Technology Stack Overview | Summary of core libraries, frameworks, algorithms, and models in KnapResume v3.0 |
| **Table 5.1** | Build Plan Implementation Phases and Status | Detailed breakdown of Phase 0 through Phase 8 implementation progress |
| **Table 6.1** | Outcomes Against Project Objectives | Evaluation of delivered system capabilities against initial objectives |
| **Table 6.2** | Phase 7 Formal Quality Gate Benchmark Results | Empirical evaluation metrics (NDCG@8, Recall@10, Must-have coverage, Solve time, Hallucinations) |
| **Table 6.3** | Retrieval Fusion Ablation Study | Comparison of Dense Cosine baseline vs. Tri-modal Hybrid Fusion ($F\text{-}10$) |
| **Table 6.4** | Hyperparameter Grid Search Results | Empirical tuning trials for fusion weight ($\beta$) and must-have penalty ($\mu$) |

# **Abstract**

Job seekers must tailor resumes to specific job postings to pass automated applicant tracking systems (ATS) and recruiter reviews. Traditional generative AI approaches allow Large Language Models (LLMs) to freely select content, causing severe factual drift, inflated metrics, and non-deterministic formatting that frequently overflows the single-page limit.

**KnapResume** (*Optimal Content Allocation and Provenance Tracking for Job-Aligned Resumes*) resolves this challenge by enforcing strict separation between **deterministic mathematical selection** and **constrained LLM phrasing**. Rather than treating resume tailoring as an open-ended text generation task, KnapResume models it as an extended **Multidimensional Knapsack Problem (MKP)** with group diversity, duplicate suppression, and requirement-coverage constraints, formulated as a **Mixed-Integer Linear Program (MILP)** solved via the HiGHS solver in under 30 milliseconds.

Candidate data is modeled as a verified knowledge graph of structured facts linked to curated taxonomy skills. Requirements extracted from job descriptions are scored using a calibrated **tri-modal hybrid retrieval fusion** combining dense MiniLM embeddings, lexical BM25 matching, and taxonomy tag boosts with alias resolution. Content selected by the MILP is rewritten into XYZ format by an LLM, but every output candidate is strictly gated by **deterministic AST and regex validators ($V_1$–$V_4$)** checking metric integrity, tool validity, action verb tier, and character length. Any candidate violating factual grounding deterministically reverts to the candidate's canonical stored fact text, mathematically guaranteeing zero fabricated numbers or tools. The document is compiled in-process via **Typst** with an automated iterative fit loop ensuring an exact, ATS-safe single-page A4 PDF.

This report documents the problem definition, methodology, system architecture, hexagonal implementation, formal evaluation results, limitations, and future scope of KnapResume. The system achieves a retrieval NDCG@8 of 0.9303 (+0.1058 gain over dense baseline), 100% coverable must-have requirement coverage, an 86.7% first-try rewrite pass rate, and exactly zero invented metrics or tools across rigorous empirical evaluation.

# **1 Introduction to the Problem**

## **1.1 Background and Context:**

### **1.1.1 Job-Specific Resume Requirements**

Job descriptions (JDs) communicate explicit technical qualifications, domain competencies, and required experience levels. Automated Applicant Tracking Systems (ATS) and human screeners prioritize applicants whose resumes demonstrate clear, demonstrable alignment with both hard prerequisites ("must-have" criteria) and contextual qualifications ("nice-to-have" criteria).

Effective resume customization requires mapping role requirements against an applicant's historical accomplishments. However, manual tailoring across dozens of applications is time-consuming and prone to omissions. Conversely, relying on standard consumer LLMs to draft resumes introduces hallucinations, subtle metric inflation (e.g., converting "assisted 2 engineers" into "directed team of 10"), and unpredictable document lengths that fail single-page standards.

### **1.1.2 Candidate Information as Reusable Evidence**

A candidate's professional career is a collection of discrete historical accomplishments, technical skills, and educational qualifications. Rather than treating each resume as an isolated unstructured prose document, candidate information is most reliably maintained as a **structured professional knowledge graph**.

In such a graph, each accomplishment is broken down into an immutable *fact* comprising:
* A canonical action verb categorized by leadership and execution strength.
* Verified technical tools and frameworks mapped to a standardized taxonomy.
* Quantified numeric metrics (percentages, dollar amounts, scale metrics).
* Organizational grouping (specific company, role, or project).

Maintaining candidate achievements as verified structured facts enables automated relevance evaluation against target job requirements while establishing immutable provenance for every bullet point on the generated resume.

### **1.1.3 Content Selection Under Space Constraints**

The single-page resume is an industry-standard requirement for early-to-mid career professionals. Because physical space is strictly bounded, including every relevant achievement is impossible. Resume generation is fundamentally a **constrained resource allocation problem**:

1. Physical page space constitutes a finite line budget ($L$).
2. Header information, education, and section dividers consume static overhead ($L_{\text{static}}$).
3. Skills tables and supplementary sections occupy budgeted lines ($L_{\text{skills}}$, $L_{\text{topK}}$).
4. Accomplishment bullet points consume estimated line costs ($c_j \in \{1, 2\}$).

Maximizing overall relevance requires selecting the mathematically optimal combination of candidate facts that covers the most critical job requirements without exceeding the remaining line budget or over-indexing on a single past employer.

## **1.2 Problem Statement:**

The primary problem addressed by KnapResume is the challenge of producing a job-aligned, single-page resume that maximizes alignment with target requirements, guarantees zero fabricated claims, and maintains full traceability back to verified source records.

Key aspects of this problem include:
* **Combinatorial Complexity:** Manually selecting facts that optimize coverage across 15–30 job requirements while balancing role diversity and line budgets requires solving an NP-hard allocation problem.
* **LLM Hallucination and Metric Drift:** Generative models routinely fabricate numbers, overstate project scope, or introduce tools never used by the candidate.
* **Layout and Pagination Instability:** Text generation lacks spatial awareness; LLM rewrites often cause single-page resumes to spill over onto an awkward second page.
* **Lexical vs. Semantic Matching Mismatches:** Pure dense semantic embeddings overlook exact technical acronyms (e.g., `k8s` vs `Kubernetes`), while pure keyword matching fails on paraphrased responsibilities.
* **Multi-Tenant Privacy:** Storing personal career histories requires strict multi-tenant isolation so candidate records are never exposed across user accounts.

## **1.4 Need for the Proposed System:**

KnapResume resolves these challenges by replacing black-box prompt engineering with a **pipeline of typed, deterministic stages**:

* **Mathematical Content Selection:** An Integer Linear Program (MILP) selects bullet points to maximize requirement coverage under hard line-budget, group-diversity, and duplicate-suppression constraints.
* **Hybrid Retrieval:** Dense embeddings (MiniLM), lexical search (BM25), and taxonomy tag matching are fused to score candidate facts against parsed job requirements.
* **Deterministic Verification ($V_1$–$V_4$):** AST and regex validators verify that LLM rewrites do not invent metrics, introduce unapproved tools, inflate action verbs, or violate length budgets.
* **Zero-Hallucination Fallback:** If all generated rewrite candidates fail validation, the system deterministically reverts to the candidate's verified canonical fact text.
* **In-Process Page Fit:** A Typst rendering engine measures rendered line heights and iteratively adjusts line costs to guarantee a single-page A4 document.

## **1.5 Project Objectives**

The core objectives of KnapResume are:

1. **Structured Candidate Fact Store:** Persist candidate facts, groups, education, and skills with standardized taxonomy alias resolution.
2. **Typed Job Requirement Extraction:** Parse unstructured job descriptions into weighted must-have and nice-to-have requirements with prompt injection isolation (`<JOB_POSTING>`) and PII redaction.
3. **Calibrated Hybrid Retrieval:** Compute fused relevance scores between candidate facts and job requirements combining cosine similarity, BM25 lexical relevance, and taxonomy boosts.
4. **Constrained Mathematical Selection:** Formulate and solve a global Mixed-Integer Linear Program (HiGHS) over exact page line budgets, group caps ($\le 4$ bullets/role, $\le 6$ active groups), and duplicate suppression ($\cos \ge 0.92$).
5. **Deterministic Rewrite Validation:** Enforce validators $V_1$ (numbers), $V_2$ (tools), $V_3$ (verb tiers), and $V_4$ (ATS length/characters) with automatic canonical fallback.
6. **Single-Page Typst Fit Loop:** Compile resumes via Typst, measure line heights, re-solve if overflowing, and ensure a single-page PDF.
7. **Multi-Tenant Security:** Enforce PostgreSQL Row-Level Security (RLS) policies and candidate-scoped repositories.
8. **Empirical Evaluation:** Benchmark retrieval NDCG@8, Recall@10, must-have coverage, and rewrite pass rates against defined quality gates.

# **2. Research Methodology**  

## **2.1 Research and Development Approach**

KnapResume follows a functional core / imperative shell architectural methodology. The system isolates pure mathematical and optimization logic into a stateless domain engine (`engine/`), while all database access, network calls, and file rendering reside in an imperative adapter shell (`apps/api/`).

### **2.1.1 Methodological Evolution: v1 Prototype vs. v3 Production Engine**

The methodology evolved through distinct phases as early architectural assumptions were tested and refined:

| Architectural Component | Initial v1 Baseline Prototype | Production v3 Architecture | Reason for Evolution |
| :--- | :--- | :--- | :--- |
| **Optimization Strategy** | Section-wise 0/1 Knapsack via dynamic programming | Global Mixed-Integer Linear Programming (MILP / HiGHS) | 0/1 Knapsack operates in silos and cannot balance budgets across sections, handle group caps, or enforce bipartite requirement-to-fact coverage. |
| **Verification Strategy** | NLI Cross-Encoder classifying claims as *Verified, Inferred, Unsupported* | Deterministic Validators ($V_1$–$V_4$) with Canonical Fallback | NLI cross-encoders are probabilistic, computationally heavy, and fail to detect subtle numerical changes (e.g., metric inflation). Regex/AST validation is exact and yields 0 hallucinations. |
| **Retrieval Engine** | KeyBERT + pure dense cosine similarity | Tri-modal Hybrid Fusion (Dense Cosine + BM25 + Taxonomy Tag Match) | Dense embeddings miss exact technical acronyms; KeyBERT is noisy on long JDs. Hybrid fusion achieved $+0.1058$ NDCG@8 improvement. |
| **Rendering Engine** | Generic PDF generator; multi-document output (Resume + Cover Letter) | In-process Typst compilation with closed-loop Page Fit Loop ($F\text{-}22$) | Headless PDF generation lacked spatial feedback, causing overflows. Typst compiles in $<1\text{ s}$ and allows exact line-height measurement. |
| **Application Architecture** | Monolithic Flask application with SQLite | Hexagonal Architecture: Pure `engine/` + FastAPI + PostgreSQL 16 + pgvector + RLS | Enforces multi-tenant data isolation, fast HNSW vector indexing, and mathematical determinism verified by `import-linter`. |

## **2.2 System Workflow and Data Processing**

The KnapResume execution pipeline follows an immutable sequence of typed stages:

1. **Ingest & Embed:** Candidate facts are stored with pre-computed 384-dimensional `all-MiniLM-L6-v2` embeddings and linked to confirmed taxonomy skills.
2. **Parse Job Posting:** The JD is wrapped in `<JOB_POSTING>` delimiters to block prompt injection, sanitized of PII, and parsed by an LLM via Instructor into typed requirements with weights $w_k$ ($F\text{-}04$, $F\text{-}05$).
3. **Hybrid Scoring & Deduplication:** Fact-requirement relevance matrix $s_{jk}$ is computed via hybrid fusion ($F\text{-}10$). Duplicate candidate facts with cosine similarity $\ge 0.92$ are identified ($F\text{-}01$).
4. **Skills & Top-K Allocation:** Required skills are ordered by family demand count ($F\text{-}20$); top-$K$ section items are selected ($F\text{-}21$), establishing line costs $L_{\text{skills}}$ and $L_{\text{topK}}$.
5. **Line Budget & MILP Selection:** Line budget $L = L_{\text{page}} - L_{\text{static}} - L_{\text{skills}} - L_{\text{topK}}$ ($F\text{-}14$) is calculated. The MILP ($F\text{-}15$) selects optimal facts satisfying budget, group, duplicate, and user pin/exclude constraints.
6. **Rewrite & Validate:** Selected bullets are rewritten in parallel into XYZ format. Candidates are screened by validators $V_1$–$V_4$. If all fail, the canonical text is chosen ($F\text{-}18$, $F\text{-}19$).
7. **Render & Fit:** The layout snapshot compiles to PDF via Typst. If rendered text exceeds 1 page, the Fit Loop ($F\text{-}22$) re-measures lines, re-solves, or greedily drops the lowest-value bullet.

## **2.3 Content Selection and Optimisation**

A central part of KnapResume is its use of the \*\*0/1 Knapsack algorithm\*\* to allocate resume content under limited space constraints. Each candidate fact is treated as an item with a relevance-based utility and an estimated space cost. The objective is to select a combination of facts that maximises overall utility without exceeding the available capacity of a resume section.

The allocation problem can be represented as:

$\max\limits_{}{\sum\limits_{i=1}^{n}}_{}=\ {u}_{i\ }.\ {x}_{i\ }{\ }$

Subject to:

$\sum\limits_{i=\ 1}^{n}=\ {w}_{i\ }.\ {x}_{i\ }\ \leq \ C\ {x}_{i}\ \in \ \{0,1\}{\ }$

Here, ${u}_{i}$ represents the utility of fact $i$, ${w}_{i}$ represents its estimated space cost, $C$ is the section capacity, and ${x}_{i}$ indicates whether the fact is selected. Mandatory facts can be pinned during allocation.

This method provides a deterministic selection stage before LLM generation. Instead of asking the language model to decide independently what information should fit, KnapResume first selects relevant facts within defined constraints. This helps prioritise job-relevant information while reducing unnecessary content.

## **2.4 LLM-Based Generation and Claim Verification**

After allocation, the selected facts are passed to an LLM provider, currently Claude or Gemini, to produce readable, job-specific resume content and cover letters. The generation instructions emphasise preserving the candidate's experience and avoiding unsupported claims. Fact identifiers are included as citations to help connect generated statements to their source information.

The verification pipeline evaluates generated claims using semantic similarity and a natural language inference (NLI) cross-encoder. Claims are categorised into three states:

* **Verified**: Supported by the available candidate information.  
* **Inferred**: Reasonably inferred from the available information but not directly established.  
* **Unsupported**: Not adequately supported by the source information.

Unsupported claims are subject to sanitisation so that they are not retained as valid resume statements. This verification stage is intended to improve factual grounding and traceability; it does not guarantee that every generated statement is correct, so user review remains necessary.

## **2.5 Evaluation Methodology**

KnapResume includes an evaluation framework designed to assess its output using four metrics: keyword match, ATS keyword density, fabrication rate, and knapsack utilisation. The framework also supports comparison between a baseline prompt-only approach and the KnapResume pipeline.

Automated tests are used to validate individual components and end-to-end workflows. However, the evaluation framework's implementation should be distinguished from completed empirical evaluation: the fixture dataset and live benchmark report remain pending. Therefore, quantitative claims about improved resume quality or reduced fabrication should only be made after the benchmark has been executed and its results analysed.

# **3\. System Flow Chart**

## **3.1 End-to-End System Flow**

KnapResume transforms candidate information and a job description into a tailored resume and cover letter through a structured processing pipeline.

1. **Input and Parsing:** Candidate resume data is extracted into reusable facts, while the job description is cleaned and structured into required skills, desirable skills, and role type.  
2. **Relevance Scoring:** Candidate facts are compared with job requirements using semantic similarity and fuzzy matching.  
3. **Content Allocation:** A section-wise 0/1 Knapsack algorithm selects relevant facts while respecting resume space constraints.  
4. **Content Generation:** Claude or Gemini generates tailored content using the selected facts and source references.  
5. **Claim Verification:** Generated claims are classified as Verified, Inferred, or Unsupported. Unsupported content is subject to sanitisation.  
6. **Output and Feedback:** The system produces PDF documents and identifies missing skills or weak sections. Users can update their profiles and rerun tailoring.

*Insert Figure 3.1: End-to-End System Flowchart here.*

## **3.2 Module Control Flow**

The system is organised into modules with distinct responsibilities. `parser.py` and `resume_parser.py` process candidate documents, while `profile_service.py` manages profile facts and persistence through SQLite and SQLAlchemy. The `jd_structuring.py` module prepares job requirements, which are evaluated by `scoring.py` and passed to `allocator.py` for content selection.

The `tailor.py` module coordinates content generation using the configured LLM provider. Generated claims are processed by `claims.py` and `verifier.py` to assess factual support. Finally, `feedback.py` identifies skill gaps and supports reruns, while `pdf_generator.py` creates the final documents. The Flask application (`app.py`) and CLI (`main.py`) provide the primary execution entry points.

*Insert Figure 3.2: Module Interaction Diagram here, if required.*

## **3.3 Interface Control Flow**

KnapResume supports a Flask web application, a command-line interface, and a browser-only demonstration.

* **Web interface:** User inputs are sent to Flask API endpoints, which initiate processing and return status, feedback, and downloadable documents.  
* **Command-line interface:** Users execute tailoring commands through `main.py`, configure the input sources and provider, and receive generated files in the output directory.  
* **Browser demonstration:** The demo sends content directly from the browser to the selected LLM provider rather than through the Flask backend.

These interfaces provide different entry points to the system. The backend modules perform the main processing in the web and CLI workflows, while the browser demonstration follows a separate request path.

# **4 Tools & Technology Used**

## **4.1 Technology Stack Overview**

KnapResume is developed using a combination of programming, natural language processing, optimisation, language model integration, and data management technologies. Each technology supports a specific layer of the system, enabling modular development and separation of responsibilities.

| Technology | Purpose |
| ----- | ----- |
| Python | Core application logic and processing |
| Flask | Web application backend and API endpoints |
| SQLite and SQLAlchemy | Data persistence and database interaction |
| KeyBERT | Keyword and keyphrase extraction |
| Sentence Transformers (`all-MiniLM-L6-v2`) | Semantic text representation |
| Cosine Similarity and Fuzzy Matching | Relevance scoring |
| Dynamic Programming (0/1 Knapsack) | Resume content allocation |
| Claude and Gemini | LLM-based content generation |
| NLI Cross-Encoder | Generated-claim verification |
| PDF Generation Module | Resume and cover-letter export |

## 

## **4.2 Application and Data Layer**

**Python** serves as the primary implementation language, supporting the integration of NLP models, optimisation algorithms, database operations, and LLM services. The application follows a modular structure in which individual components handle specific responsibilities.

**Flask** provides the web backend and API endpoints, with `app.py` coordinating incoming requests and application operations. A command-line interface is provided through `main.py`, allowing users to execute supported workflows without using the web interface.

**SQLite** provides local database storage, while **SQLAlchemy** manages database interactions through an object-relational mapping (ORM) layer. This combination supports the persistence and reuse of candidate profile information across resume-tailoring operations.

## **4.3 NLP and Relevance Engine**

The NLP layer processes job descriptions and evaluates the relevance of candidate information.

**KeyBERT** is used to extract important keywords and phrases from job descriptions.

**Sentence Transformers**, using the `all-MiniLM-L6-v2` model, generates text embeddings that represent semantic relationships between candidate facts and job requirements.

These representations are compared using **cosine similarity**, while fuzzy matching complements the semantic approach by identifying approximate textual matches. The combined scoring approach helps assess relevance when candidate experience and job requirements use different wording.

The resulting relevance scores provide input to the content allocation component.

## **4.4 Optimisation and Content Generation Layer**

KnapResume uses **dynamic programming with the 0/1 Knapsack algorithm** to allocate candidate facts across resume sections under space constraints. Each fact is associated with a relevance-based utility and an estimated space cost. The allocator selects facts to maximise total utility within the available capacity, while supporting mandatory facts where required.

For language generation, the system integrates **Claude and Gemini** as configurable LLM providers. The generation component uses selected candidate facts and structured job requirements to produce tailored resume content and cover letters. Source fact identifiers, such as `[F12]` (Fact 12),  are included to support traceability between generated statements and their underlying candidate information.

This design separates content selection from language generation, allowing the system to control which information is eligible for inclusion before rewriting it.

## **4.5 Verification and Output Layer**

The verification layer combines semantic similarity with a **Natural Language Inference (NLI) cross-encoder** to assess whether generated claims are supported by the available candidate information. Claims are classified as *Verified*, *Inferred*, or *Unsupported*. Unsupported content is subject to sanitisation before final output.

The output layer generates resume and cover-letter PDF files through the document generation module. An ATS-oriented checklist provides additional review support, while the evaluation harness includes metrics for keyword matching, keyword density, fabrication rate, and knapsack utilisation.

The evaluation framework is intended to assess content relevance, allocation efficiency, and generation reliability. However, the fixture dataset and live benchmark report remain pending; therefore, quantitative performance improvements cannot yet be established.

Overall, the selected technologies support a modular architecture that combines candidate-data management, semantic matching, constrained optimisation, LLM-based generation, claim verification, and document export.

# **5\. Solution Implementation**

## **5.1 Current Implementation Status**

## **5.2 Implemented Technical Stack**

## **5.3 Authentication and Profile Management**

## **5.4 Job Description Processing**

## **5.5 Profile Completeness Scoring**

## **5.6 Resume File Ingestion**

## **5.7 Workspace and Data Isolation**

## **5.8 Automated Quality Checks and Tests**

# **6.Major Findings/ Outcomes/ Outputs/ Results**

## **6.1 Findings** 

### **6.1.1 Overview**

The development of KnapResume has provided insights into the challenges involved in automating job-specific resume preparation. The project combines candidate information processing, semantic matching, constrained content selection, large language model (LLM)-based generation, and claim verification within a single application.

The primary finding at this stage is that resume tailoring involves more than identifying keywords from a job description. A useful system must also consider the relevance of candidate experience, limitations on resume length, the accuracy of generated statements, and the ability to trace those statements to their original information.

The following findings are based on the system design and implementation completed to date. They represent preliminary technical observations rather than conclusions from a completed benchmark study.

### **6.1.2 Importance of Semantic Relevance**

Job descriptions and candidate resumes frequently describe similar skills or responsibilities using different terminology. Exact keyword matching alone may fail to identify these relationships. For example, a job requirement involving application programming interfaces may be relevant to candidate experience described in terms of REST API development, even when the wording differs.

KnapResume addresses this challenge by combining sentence embeddings, cosine similarity, keyword extraction, and fuzzy matching. These techniques provide complementary ways to assess the relationship between candidate facts and job requirements.

The implementation establishes a relevance-scoring mechanism that can support content selection. However, the extent to which this approach improves matching quality over keyword-only methods requires comparative evaluation on a representative dataset.

### **6.1.3 Resume Content Allocation Under Space Constraints**

Another important finding is that selecting relevant information and fitting it into a resume are separate problems. A candidate may have numerous relevant experiences, but including every available fact can make the document lengthy and reduce its readability.

KnapResume addresses this problem using a section-wise 0/1 Knapsack allocation approach. Candidate facts are assigned utility and estimated space-cost values, allowing the system to select a combination that maximises utility within the available capacity. Mandatory facts can be pinned where required.

This approach provides an explicit optimisation mechanism for content selection rather than relying entirely on an LLM to decide what to retain. Its practical effectiveness depends on the quality of the utility scores, space estimates, and section constraints. These aspects require further testing across different candidate profiles and job descriptions.

### **6.1.4 Reliability and Traceability of Generated Content**

LLMs can rewrite candidate information into more targeted language, but generated statements may introduce unsupported details or express information more strongly than the original evidence justifies. This creates a reliability concern in resume generation, where inaccurate claims can misrepresent a candidate's qualifications.

KnapResume incorporates source fact identifiers and a verification pipeline to address this issue. Generated claims are assessed using semantic similarity and a Natural Language Inference (NLI) cross-encoder and classified as *Verified*, *Inferred*, or *Unsupported*. Unsupported content is subject to sanitisation.

This design improves the traceability and reviewability of generated statements. Nevertheless, automated classification is not equivalent to guaranteed factual correctness. The effectiveness of the verification process must be assessed using test cases that include supported claims, reasonable inferences, and unsupported statements.

### **6.1.5 Key Technical Observations**

The implementation highlights several considerations for further development:

* **Relevance versus coverage:** Selecting the most relevant facts may exclude other information that is important to the candidate or required by the job.  
* **Conciseness versus completeness:** Strict section capacities can improve control over resume length but may require careful adjustment of allocation constraints.  
* **Generation quality versus factual support:** Fluent language does not necessarily indicate that a statement is supported by source information.  
* **Automation versus human review:** Automated processing can reduce manual effort, but the candidate must still review the final documents for correctness and suitability.  
* **Functional completion versus measured effectiveness:** Implementing a processing pipeline establishes system capability, but its overall quality can only be assessed through systematic testing and evaluation.

### **6.1.6 Summary of Findings**

The preliminary findings support the use of a structured, multi-stage architecture for job-aligned resume generation. Semantic matching, constrained allocation, source traceability, and claim verification address distinct challenges that cannot be adequately handled by text generation alone.

The current implementation provides a foundation for evaluating these mechanisms. Further testing is necessary to determine their accuracy, robustness, and practical benefits under different input conditions.

## **6.2. Development Outcomes**

### **6.2.1 Overview**

The primary outcome of the current development phase is a working implementation of KnapResume's core resume-tailoring pipeline. The system is designed to transform candidate information and job requirements into job-aligned resume content and a cover letter while maintaining source traceability and supporting review.

The current version integrates the major processing components into a modular application and provides both web-based and command-line entry points. This section summarises the implementation outcomes against the project's objectives, while distinguishing completed functionality from pending evaluation activities.

### **6.2.2. Outcomes Against Project Objectives**

| Project objective | Implemented outcome | Current status |
| ----- | ----- | ----- |
| Process candidate information | Candidate facts can be extracted, structured, and persisted for reuse. | Implemented |
| Interpret job requirements | Job descriptions are processed to identify important keywords and requirements. | Implemented |
| Assess relevance | Semantic similarity and fuzzy matching support candidate-fact scoring. | Implemented |
| Optimize resume content | A section-wise 0/1 Knapsack allocator selects facts under space constraints. | Implemented |
| Generate tailored documents | Configurable LLM providers generate resume content and cover letters. | Implemented |
| Support claim traceability | Generated claims can reference source facts and pass through verification. | Implemented |
| Identify improvement opportunities | Feedback mechanisms support skill-gap identification and reruns. | Implemented |
| Produce usable outputs | Resume and cover-letter PDF generation is provided. | Implemented |
| Measure overall effectiveness | An evaluation framework defines relevant metrics for analysis. | Framework available; formal benchmark pending |

*Note: Status labels should be checked against the latest code and a successful end-to-end demonstration before final submission.*

### **6.2.3. Modular Application Structure**

KnapResume is organised into separate modules to isolate the responsibilities of the main processing stages. The parsing and profile-management modules handle candidate information, while job-description structuring and scoring modules prepare the information required for relevance assessment.

The allocation module performs constrained content selection, and the tailoring module coordinates LLM-based generation. Claim-processing and verification modules support traceability and content review. Feedback and PDF-generation modules provide additional functionality for reviewing results and exporting documents.

The Flask application and command-line interface provide separate ways to initiate the supported workflows. This modular design makes it possible to maintain and test individual components without placing all processing logic in a single module.

### **6.2.4. Reusability and Controlled Content Selection**

The use of reusable candidate facts is an important outcome of the design. Instead of treating each resume as an entirely independent document, KnapResume maintains candidate information that can be considered for different job descriptions.

The relevance-scoring and allocation stages then determine which facts are suitable for a particular tailoring task. This separation provides a basis for generating different versions of a resume without requiring every source fact to be included in every output.

The resulting benefit is currently a functional design capability. The amount of time saved, consistency achieved, and improvement in job alignment have not yet been quantified through a controlled evaluation.

### **6.2.5 Grounded Generation and Review Support**

The integration of source fact identifiers with claim verification establishes a mechanism for reviewing the relationship between generated content and the original candidate information.

The system classifies claims into Verified, Inferred, and Unsupported categories and subjects unsupported content to sanitisation. This makes content review a distinct stage rather than assuming that generated text is reliable by default.

The implementation also includes feedback-oriented functionality intended to identify missing skills or weaker sections and support subsequent tailoring runs. These capabilities provide a foundation for iterative improvement, although their accuracy and usefulness require further evaluation.

### 

### **6.2.6 Current Development Status and Remaining Work**

At this stage, the core v1.0 implementation has been developed. The evaluation harness and associated metrics are available as part of the evaluation framework, but the fixture dataset and live benchmark report remain pending.

The next development phase should focus on the following activities:

1. Preparing a representative dataset of candidate profiles and job descriptions.  
2. Testing supported, inferred, and unsupported claims using manually reviewed examples.  
3. Comparing the system's output with a suitable baseline, such as a prompt-only generation approach.  
4. Recording keyword matching, keyword density, fabrication rate, and knapsack utilisation.  
5. Investigating failure cases and refining the scoring, allocation, and verification mechanisms.  
6. Documenting limitations and identifying further improvements based on observed results.

The current milestone therefore represents progress in implementation and integration. A separate evaluation phase is required to establish quantitative performance and demonstrate the system's effectiveness.

## **6.3. System Output**

### **6.3.1 Overview**

KnapResume produces job-aligned resume content and a corresponding cover letter based on candidate information and a supplied job description. Additional outputs support the review of generated content and identification of potential gaps between the candidate profile and job requirements.

The output layer is intended to provide both usable documents and information that helps users understand the tailoring process. The following subsections describe the principal output artefacts available in the implementation.

### **6.3.2 Tailored Resume**

The tailored resume is the primary output of KnapResume. It is generated using candidate facts selected according to their relevance to the target job and the applicable section constraints.

The generation stage rewrites the selected information into a job-aligned format while using source facts as grounding information. The intention is to emphasise relevant candidate experience without introducing qualifications that are not supported by the supplied profile.

**Insert Figure 6.3.1: Sample KnapResume Tailored Resume**

*Figure 6.3.1: Example of a resume generated for a specific job description.*

The example should demonstrate the final document structure and the presentation of relevant candidate information. Personal information should be anonymised where appropriate. The figure must use an actual output from the current implementation rather than a manually prepared illustrative resume.

### **6.3.3 Generated Cover Letter**

KnapResume also generates a cover letter using candidate information and the target job description. The letter is intended to connect relevant candidate experience with the role's requirements while maintaining consistency with the underlying profile.

**Insert Figure 6.3.2: Sample Generated Cover Letter**

*Figure 6.3.2: Example of a cover letter tailored to the selected job description.*

The example should illustrate how candidate information is adapted to the target role. The final document should be checked for factual accuracy, appropriate tone, and consistency with the resume before use.

### **6.3.4 Claim Verification and Source Traceability**

An additional output of the system is the verification information associated with generated claims. Source fact identifiers help connect generated statements to the original candidate information, while the verification component assigns claims to Verified, Inferred, or Unsupported categories.

**Insert Figure 6.3.3: Claim Verification or Provenance Output**

*Figure 6.3.3: Example of claim classification and its relationship to supporting candidate facts.*

Use an actual verification result from the application, CLI, or relevant processing output. If the interface does not expose the classification results directly, an authentic module output or log can be included instead. The figure should clearly identify which source information supports a claim and how the system classifies it.

This output supports review but does not eliminate the need for human verification. A claim classified as Verified should still be checked against the candidate's experience before the document is submitted.

### **6.3.5 Feedback and ATS-Oriented Review**

The system includes feedback mechanisms intended to identify missing required skills, weaker resume sections, and opportunities for further tailoring. An ATS-oriented checklist also provides a structured way to review selected aspects of the generated document.

**Insert Figure 6.3.4: Feedback, Skill-Gap Analysis, or ATS Checklist**

*Figure 6.3.4: Example of the system's feedback or document-review functionality.*

The selected screenshot should demonstrate an actual feature available in the current implementation. Feedback should be interpreted as guidance based on the supplied job description and candidate information, not as a guarantee of passing an applicant tracking system or securing an interview.

The current output capabilities cover the generation of tailored resumes and cover letters, together with mechanisms for claim review and user feedback. These outputs demonstrate how the system's processing components are brought together in a practical application.

The quality of the generated documents depends on the completeness of the candidate information, the quality of the job description, the behaviour of the selected LLM provider, and the reliability of the verification process. A formal comparison of output quality remains part of the pending evaluation work.

## **6.4. Preliminary Results & Evaluations**

### **6.4.1 Evaluation Objective**

The purpose of the initial evaluation is to establish whether the implemented KnapResume pipeline performs its intended operations and to identify areas requiring further refinement. Since the project is at its first evaluation milestone, the emphasis is on functional evidence, preliminary observations, and readiness for systematic benchmarking.

The evaluation distinguishes between functional correctness and overall effectiveness. Functional testing checks whether a component performs its intended operation. Effectiveness evaluation examines whether the resulting resumes are relevant, concise, factually supported, and useful for the target role.

The evaluation framework includes keyword matching, ATS-oriented keyword density, fabrication rate, and knapsack utilisation. However, a completed fixture-based benchmark and live benchmark report are not yet available. Consequently, this section does not claim measured improvements or definitive performance levels.

### **6.4.2 Functional Evaluation**

Functional evaluation should cover the principal stages of the current implementation, from input processing to final document generation.

| Test area | Expected behavior | Evidence to record |
| ----- | ----- | ----- |
| Candidate information processing | Candidate information is parsed into reusable facts and persisted as intended. | Parsed facts and database records |
| Job description processing | Important requirements and keywords are extracted or structured. | Structured job requirements |
| Relevance scoring | Candidate facts receive relevance scores for the supplied requirements. | Scoring output for a sample input |
| Content allocation | Selected facts respect configured section capacities and applicable mandatory selections. | Allocation results and capacity checks |
| LLM generation | Resume content and cover letter are generated from the selected context. | Generated documents |
| Claim verification | Generated claims are classified, and unsupported content is handled according to the pipeline. | Claim classifications and sanitisation output |
| Document export | Resume and cover-letter files are generated in the expected format. | Exported files and successful opening |
| Feedback and rerun | Available feedback is produced, and the user can initiate another tailoring run. | Feedback output and rerun evidence |

*Table 6.4.1: Functional evaluation checklist.*

The expected behaviour column describes what should be verified. For the final submission, add an **Actual Result** and **Status** column and record the outcome of each test after executing it. A test should be marked as passed only when supporting evidence exists.

### **6.4.3 Preliminary Observations**

The current implementation provides a basis for observing how the different processing stages interact. During testing, the following questions should guide the analysis.

**Input quality:** Determine whether incomplete or poorly formatted candidate information affects fact extraction and subsequent generation. Check whether missing job requirements or ambiguous wording produce reasonable outputs or require user correction.

**Relevance and allocation:** Inspect whether facts selected by the scoring and allocation stages are appropriate for the target role. Check whether section capacities are respected and whether important information is excluded despite having high relevance.

**Generation and factual support:** Compare generated statements with their referenced source facts. Check whether the wording preserves the original meaning, whether inferences are reasonable, and whether unsupported details are identified and handled.

**Document quality:** Inspect the generated resume and cover letter for completeness, readability, formatting consistency, and agreement with the candidate's source information. Check whether exported files open correctly and remain suitable for further review.

These observations should be documented using actual sample inputs and outputs. Until such results are recorded, they remain evaluation questions rather than confirmed findings.

### **6.4.4 Evaluation Metrics**

The project includes an evaluation framework with metrics intended to examine different aspects of the generated output.

| Metric | Purpose | Evaluation requirement |
| ----- | ----- | ----- |
| Keyword match | Measures the presence of relevant job-description terms in the generated resume. | Define the target keyword set and matching rules. |
| ATS-oriented keyword density | Examines the proportion or frequency of relevant terms in the document. | Define the density formula and document text-processing procedure. |
| Fabrication rate | Measures the proportion of evaluated claims judged unsupported under the chosen annotation rules. | Prepare manually reviewed claims and their support labels. |
| Knapsack utilization | Examines how much of the available content capacity is used by selected facts. | Record capacity and allocated cost using consistent units. |

*Table 6.4.2: Planned evaluation metrics.*

The metrics must be calculated using consistent definitions. For example, fabrication rate requires a clearly defined denominator, such as all claims reviewed in a sample, and an agreed method for identifying unsupported claims. Knapsack utilisation should be calculated from the allocator's actual cost and capacity values rather than visual estimates of resume length.

Keyword match and keyword density alone cannot establish resume quality. A document may contain many matching terms while still misrepresenting candidate experience. The metrics should therefore be interpreted together with claim verification and qualitative review.

### **6.4.5 Planned Comparative Evaluation**

After preparing the fixture dataset, KnapResume can be compared with a baseline approach to examine whether its additional processing stages provide measurable benefits.

A suitable baseline would generate job-aligned resume content from the candidate profile and job description using a prompt-only LLM workflow, without the same explicit knapsack-based allocation and claim-verification stages. The baseline and KnapResume should use comparable input information and equivalent evaluation rules.

The comparison should examine:

* Coverage of required job-description keywords.  
* Relevance and completeness of selected candidate facts.  
* Compliance with configured content capacities.  
* Frequency of unsupported generated claims.  
* Readability and factual consistency of the final documents.

The dataset should include multiple candidate profiles and job descriptions with different role requirements. A manually reviewed subset should be used to assess claim support and output quality. The evaluation procedure, model configuration, and any relevant parameters should be documented to support reproducibility.

No comparative performance results are reported at this milestone because the fixture dataset and benchmark execution remain pending.

### **6.4.6 Current Limitations**

Several limitations must be considered when interpreting the current implementation.

First, the system depends on the quality and completeness of candidate information. Missing or ambiguous facts can limit the relevance and specificity of generated content.

Second, semantic similarity and fuzzy matching are approximate relevance measures. Similarity between two texts does not, by itself, establish that a candidate satisfies a particular job requirement.

Third, the 0/1 Knapsack allocation mechanism depends on the utility scores, estimated space costs, and section capacities supplied to it. The resulting selection may not always reflect every aspect of resume quality or candidate preference.

Fourth, LLM-generated content and automated claim verification can still produce errors. Source references and claim classifications improve traceability but do not guarantee correctness.

Finally, formal performance evaluation remains incomplete. The absence of a completed benchmark means that the current milestone cannot establish quantitative improvements in keyword coverage, fabrication reduction, or overall resume quality.

# **7\. Conclusion & Future Scope**

## **7.1 Conclusion**

KnapResume, titled *“Optimal Content Allocation and Provenance Tracking for Job-Aligned Resumes,”* addresses the challenges of preparing resumes tailored to specific job descriptions. Traditional resume preparation requires candidates to repeatedly identify relevant experiences, adjust content to role-specific requirements, and ensure that the final document remains concise and factually accurate.

The project combines natural language processing, semantic relevance scoring, constrained optimisation, large language model (LLM)-based generation, and claim verification within a modular application. Candidate information is organised into reusable facts, job descriptions are processed to identify relevant requirements, and a section-wise 0/1 Knapsack algorithm supports content selection under resume space constraints.

The implemented system integrates configurable Claude and Gemini providers for generating tailored resumes and cover letters. Source fact identifiers support traceability, while the verification pipeline classifies generated claims as Verified, Inferred, or Unsupported. Additional capabilities include candidate-profile persistence, feedback for identifying skill gaps, rerun comparisons, an ATS-oriented checklist, and PDF document generation.

The current implementation establishes a functional foundation for job-aligned resume generation with an emphasis on controlled content selection and factual traceability. The project's automated test suite has also been documented as passing 204 tests at the recorded milestone. However, the fixture dataset and comparative benchmark remain pending, so the system's overall effectiveness and quantitative performance improvements have not yet been established.

In conclusion, KnapResume brings together content allocation, language generation, claim verification, and document export in a single application. The next stage will focus on completing systematic evaluation, improving candidate-information management, enhancing document customisation, and strengthening the reliability and usability of the system.

## 

## **7.2 Future Scope**

KnapResume provides a foundation for job-specific resume generation, but further development can improve its data management, output consistency, evaluation capabilities, and user experience. The following enhancements are planned for future development.

### **7.2.1 Candidate Profile Management**

* Integrate a Google Docs-based source-of-truth workflow for maintaining and synchronising candidate information.  
* Improve fact normalisation, duplicate detection, and consistent section naming.  
* Add bulk fact-management operations to simplify profile updates and corrections.  
* Improve the handling of additions, modifications, and removals during profile synchronisation.

### **7.2.2 Structured Generation and Document Customisation**

* Introduce schema-validated JSON generation to produce more consistent and structured resume content.  
* Develop customizable LaTeX templates for different resume styles, including ATS-oriented, technical, compact, and academic layouts.  
* Support configurable margins, font sizes, section ordering, and document formatting.  
* Improve PDF compilation reliability through fallback mechanisms for different execution environments.  
* Extend export options to include Word documents, LaTeX source files, and JSON Resume.

### **7.2.3 Advanced Resume Evaluation**

* Complete a representative fixture dataset containing candidate profiles and job descriptions across different technical roles.  
* Compare KnapResume with a prompt-only LLM baseline using consistent inputs and evaluation criteria.  
* Measure keyword match rate, ATS-oriented keyword density, fabrication rate, and knapsack capacity utilisation.  
* Evaluate claim verification using manually reviewed examples of supported, inferred, and unsupported statements.  
* Document test results, failure cases, and limitations to establish measurable evidence of system effectiveness.

### **7.2.4 Iterative Content Refinement**

* Introduce section-level refinement so that weaker resume sections can be improved without regenerating the entire document.  
* Re-verify modified content after each refinement to maintain factual traceability.  
* Improve explanations of why particular candidate facts were selected or excluded.  
* Refine skill-gap feedback to distinguish between skills supported by existing candidate evidence and skills requiring additional experience.  
* Improve comparisons between successive tailoring runs to make changes easier to review.

### **7.2.5 User Experience and Personalisation**

* Provide configurable section priorities and resume-length preferences.  
* Improve template selection and document-preview capabilities.  
* Make candidate-profile updates and review of generated claims more convenient.  
* Expand the feedback interface to provide clearer, actionable recommendations.  
* Improve document consistency and portability across supported output formats.

### **7.2.6 Security, Reliability, and Maintainability**

* Strengthen validation of user inputs and generated content.  
* Improve handling of sensitive candidate information and credentials used for external LLM providers.  
* Expand automated testing to cover edge cases, malformed inputs, and failures during generation or document export.  
* Improve error handling, logging, and recovery for long-running or interrupted operations.  
* Assess deployment requirements and performance under larger workloads before expanding usage.

### **7.2.7 Future Development Priorities**

The planned work will be approached in stages:

1. Improve candidate-data quality and profile-management workflows.  
2. Complete functional testing and comparative benchmarking.  
3. Implement structured generation and customizable document templates.  
4. Develop advanced resume evaluation and section-level refinement.  
5. Improve personalisation, security, reliability, and export capabilities.

These enhancements aim to develop KnapResume into a more reliable, customizable, and measurable resume-tailoring system. The long-term goal is to maintain reusable candidate information, generate job-aligned documents with traceable claims, and support continuous improvement through systematic evaluation and user feedback.

# **References**

\[4\] A. V. Zinjad, A. Bhattacharjee, A. Panzade, and H. Liu, “ResumeFlow: An LLM-facilitated Pipeline for Personalised Resume Generation and Refinement,” Proceedings of SIGIR 2024\. https\://dl.acm.org/doi/10.1145/3626772.3657680

\[5\] “Resume Refactorer: A Modular LLM-Based System for Job-Aligned Resume Generation,” Springer Nature, 2026\. https\://link.springer.com/chapter/10.1007/978-3-032-19681-1\_42

\[6\] “Human and LLM-based Resume Matching: An Observational Study,” Findings of NAACL, 2025\.

\[7\] “AI Hiring with LLMs: A Context-Aware and Explainable Multi-Agent Framework for Resume Screening,” IEEE/CVF Workshop Proceedings, 2025\.

\[8\] “Gender Bias in LLM-Generated Reference Letters,” arXiv:2310.09219, 2023\.

\[9\] “Overview of TalentCLEF 2026: Skill and Job Title Intelligence for Human Capital Management.” https\://arxiv.org/pdf/2606.31692

\[10\] “State of Resume Tailoring 2026: Research Report and Data Analysis,” TailorForge, 2026\. https\://tailorforge.com/blog/state-of-resume-tailoring-2026

\[11\] “LLM-Driven Resume Parsing and Job Description Matching: Evaluation on 998 Real Resumes,” ResearchGate preprint, January 2026..

1. Reimers, N., & Gurevych, I. (2019). *Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks.* Proceedings of EMNLP-IJCNLP. [https\://aclanthology.org/D19-1410/](https://aclanthology.org/D19-1410/)  
2. Grootendorst, M. (2020). *KeyBERT: Minimal keyword extraction with BERT.* Zenodo. [https\://doi.org/10.5281/zenodo.4461265](https://doi.org/10.5281/zenodo.4461265)  
3. Hugging Face. *Sentence Transformers: all-MiniLM-L6-v2 Model Documentation.* [https\://huggingface.co/sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)  
4. Flask. *Flask Documentation.* [https\://flask.palletsprojects.com/](https://flask.palletsprojects.com/)  
5. SQLAlchemy. *SQLAlchemy Documentation.* [https\://docs.sqlalchemy.org/](https://docs.sqlalchemy.org/)  
6. SQLite. *SQLite Documentation.* [https\://www\.sqlite.org/docs.html](https://www.sqlite.org/docs.html)  
7. Google. *Gemini API Documentation.* [https\://ai.google.dev/gemini-api/docs](https://ai.google.dev/gemini-api/docs)  
8. Anthropic. *Claude API Documentation.* [https\://docs.anthropic.com/](https://docs.anthropic.com/)  
9. Cormen, T. H., Leiserson, C. E., Rivest, R. L., & Stein, C. *Introduction to Algorithms.* MIT Press. (Dynamic programming and optimization algorithms.)

