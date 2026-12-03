"""Generates the 5 profiles, 5 JDs, 325+ relevance labels, and rewrite test cases."""

from pathlib import Path

import yaml

from apps.api.embeddings import MiniLMEmbedder
from eval.dataset import load_golden_dataset, load_or_compute_embeddings

GOLDEN_DIR = Path(__file__).resolve().parent / "golden"

PROFILES_DATA = [
    {
        "id": "backend_ada",
        "name": "Ada Backend",
        "email": "ada.backend@example.test",
        "headline": "Senior Backend & Distributed Systems Engineer",
        "family": "backend",
        "groups": [
            {"id": 1, "profile_id": "backend_ada", "kind": "role", "title": "Senior Backend Engineer", "org": "Acme Cloud Corp", "period": "2022-2025"},
            {"id": 2, "profile_id": "backend_ada", "kind": "role", "title": "Backend Engineer", "org": "Initech Systems", "period": "2020-2022"},
            {"id": 3, "profile_id": "backend_ada", "kind": "project", "title": "High-Throughput Order Ingestion", "org": "", "period": "2024"},
        ],
        "facts": [
            {"id": 1, "profile_id": "backend_ada", "group_id": 1, "action_verb": "built", "what": "a high-throughput REST API for orders", "how": "with request caching and async handlers", "tools": ["Python", "FastAPI", "Redis"], "metric_text": "Cut p95 latency from 800ms to 320ms.", "skills": ["python", "fastapi", "redis", "rest"], "text": "built a high-throughput REST API for orders with request caching and async handlers using Python, FastAPI, Redis. Cut p95 latency from 800ms to 320ms."},
            {"id": 2, "profile_id": "backend_ada", "group_id": 1, "action_verb": "designed", "what": "a PostgreSQL database schema", "how": "with partitioned tables and connection pooling", "tools": ["PostgreSQL"], "metric_text": "Handled 2,000 writes per second without locking.", "skills": ["postgresql", "sql"], "text": "designed a PostgreSQL database schema with partitioned tables and connection pooling using PostgreSQL. Handled 2,000 writes per second without locking."},
            {"id": 3, "profile_id": "backend_ada", "group_id": 1, "action_verb": "containerized", "what": "backend microservices", "how": "with multi-stage builds and automated CI pipelines", "tools": ["Docker", "Kubernetes", "GitHub Actions"], "metric_text": "Reduced deployment time by 60%.", "skills": ["docker", "kubernetes", "github-actions", "ci-cd"], "text": "containerized backend microservices with multi-stage builds and automated CI pipelines using Docker, Kubernetes, GitHub Actions. Reduced deployment time by 60%."},
            {"id": 4, "profile_id": "backend_ada", "group_id": 1, "action_verb": "implemented", "what": "a distributed event consumer", "how": "with idempotent processing and dead-letter queues", "tools": ["Kafka", "Python"], "metric_text": "Processed 50k order events per minute with zero loss.", "skills": ["kafka", "python"], "text": "implemented a distributed event consumer with idempotent processing and dead-letter queues using Kafka, Python. Processed 50k order events per minute with zero loss."},
            {"id": 5, "profile_id": "backend_ada", "group_id": 1, "action_verb": "optimized", "what": "slow analytical database queries", "how": "using b-tree indexes and query profiling", "tools": ["PostgreSQL", "SQL"], "metric_text": "Reduced report generation time by 75%.", "skills": ["postgresql", "sql"], "text": "optimized slow analytical database queries using b-tree indexes and query profiling using PostgreSQL, SQL. Reduced report generation time by 75%."},
            {"id": 6, "profile_id": "backend_ada", "group_id": 2, "action_verb": "developed", "what": "authentication and authorization services", "how": "with JWT tokens and role-based access control", "tools": ["Python", "Flask"], "metric_text": "Secured 15 internal services across environments.", "skills": ["python", "flask", "microservices"], "text": "developed authentication and authorization services with JWT tokens and role-based access control using Python, Flask. Secured 15 internal services across environments."},
            {"id": 7, "profile_id": "backend_ada", "group_id": 2, "action_verb": "architected", "what": "asynchronous background queue workers", "how": "with retry policies and rate limiting", "tools": ["Redis", "Python"], "metric_text": "Reduced API response time by 45%.", "skills": ["redis", "python"], "text": "architected asynchronous background queue workers with retry policies and rate limiting using Redis, Python. Reduced API response time by 45%."},
            {"id": 8, "profile_id": "backend_ada", "group_id": 2, "action_verb": "automated", "what": "end-to-end integration test suites", "how": "with ephemeral database containers in CI", "tools": ["Python"], "metric_text": "Raised test coverage from 60% to 88%.", "skills": ["python"], "text": "automated end-to-end integration test suites with ephemeral database containers in CI using Python. Raised test coverage from 60% to 88%."},
            {"id": 9, "profile_id": "backend_ada", "group_id": 2, "action_verb": "provisioned", "what": "cloud infrastructure", "how": "with modular infrastructure as code", "tools": ["AWS", "Terraform"], "metric_text": "Spun up staging environments in 15 minutes.", "skills": ["aws", "terraform"], "text": "provisioned cloud infrastructure with modular infrastructure as code using AWS, Terraform. Spun up staging environments in 15 minutes."},
            {"id": 10, "profile_id": "backend_ada", "group_id": 3, "action_verb": "integrated", "what": "third-party payment gateway webhooks", "how": "with signature verification and automatic retries", "tools": ["Python", "FastAPI"], "metric_text": "Processed $2M in monthly transactions safely.", "skills": ["python", "fastapi", "rest"], "text": "integrated third-party payment gateway webhooks with signature verification and automatic retries using Python, FastAPI. Processed $2M in monthly transactions safely."},
            {"id": 11, "profile_id": "backend_ada", "group_id": 3, "action_verb": "instrumented", "what": "distributed tracing and latency dashboards", "how": "with Prometheus metrics and OpenTelemetry", "tools": ["Prometheus", "Grafana"], "metric_text": "Decreased mean time to resolution by 40%.", "skills": ["devops"], "text": "instrumented distributed tracing and latency dashboards with Prometheus metrics and OpenTelemetry using Prometheus, Grafana. Decreased mean time to resolution by 40%."},
            {"id": 12, "profile_id": "backend_ada", "group_id": 3, "action_verb": "built", "what": "binary RPC communication interfaces", "how": "for internal low-latency microservices", "tools": ["Go"], "metric_text": "Reduced payload serialization overhead by 50%.", "skills": ["go", "microservices"], "text": "built binary RPC communication interfaces for internal low-latency microservices using Go. Reduced payload serialization overhead by 50%."},
            {"id": 13, "profile_id": "backend_ada", "group_id": 1, "action_verb": "led", "what": "technical architecture reviews and sprint planning", "how": "while mentoring 3 junior backend developers", "tools": [], "metric_text": "Shipped 4 major releases on schedule.", "skills": ["practices"], "text": "led technical architecture reviews and sprint planning while mentoring 3 junior backend developers. Shipped 4 major releases on schedule."},
        ],
    },
    {
        "id": "frontend_charlie",
        "name": "Charlie Frontend",
        "email": "charlie.frontend@example.test",
        "headline": "Lead Frontend Engineer & Design Systems Architect",
        "family": "frontend",
        "groups": [
            {"id": 4, "profile_id": "frontend_charlie", "kind": "role", "title": "Senior Frontend Engineer", "org": "Nova Web Labs", "period": "2022-2025"},
            {"id": 5, "profile_id": "frontend_charlie", "kind": "role", "title": "UI Developer", "org": "PixelCraft Studio", "period": "2020-2022"},
            {"id": 6, "profile_id": "frontend_charlie", "kind": "project", "title": "Accessible Design System", "org": "", "period": "2023"},
        ],
        "facts": [
            {"id": 14, "profile_id": "frontend_charlie", "group_id": 4, "action_verb": "built", "what": "a responsive web application dashboard", "how": "with interactive charts and real-time streaming updates", "tools": ["React", "TypeScript", "Next.js"], "metric_text": "Improved user engagement by 35%.", "skills": ["react", "typescript", "nextjs"], "text": "built a responsive web application dashboard with interactive charts and real-time streaming updates using React, TypeScript, Next.js. Improved user engagement by 35%."},
            {"id": 15, "profile_id": "frontend_charlie", "group_id": 4, "action_verb": "architected", "what": "a reusable component library", "how": "with accessible UI primitives and design tokens", "tools": ["React", "TypeScript"], "metric_text": "Adopted by 6 product teams across the organization.", "skills": ["react", "typescript"], "text": "architected a reusable component library with accessible UI primitives and design tokens using React, TypeScript. Adopted by 6 product teams across the organization."},
            {"id": 16, "profile_id": "frontend_charlie", "group_id": 4, "action_verb": "optimized", "what": "client-side bundle size and tree shaking", "how": "through dynamic code splitting and asset compression", "tools": ["Next.js"], "metric_text": "Reduced initial page load time from 3.8s to 1.2s.", "skills": ["nextjs", "javascript"], "text": "optimized client-side bundle size and tree shaking through dynamic code splitting and asset compression using Next.js. Reduced initial page load time from 3.8s to 1.2s."},
            {"id": 17, "profile_id": "frontend_charlie", "group_id": 4, "action_verb": "integrated", "what": "GraphQL queries and mutations", "how": "with normalized client caching and optimistic UI updates", "tools": ["GraphQL", "TypeScript"], "metric_text": "Decreased over-fetching network requests by 55%.", "skills": ["graphql", "typescript"], "text": "integrated GraphQL queries and mutations with normalized client caching and optimistic UI updates using GraphQL, TypeScript. Decreased over-fetching network requests by 55%."},
            {"id": 18, "profile_id": "frontend_charlie", "group_id": 4, "action_verb": "implemented", "what": "complex client-side state management", "how": "with immutable store patterns and selectors", "tools": ["React"], "metric_text": "Eliminated redundant API fetches across 12 application views.", "skills": ["react", "javascript"], "text": "implemented complex client-side state management with immutable store patterns and selectors using React. Eliminated redundant API fetches across 12 application views."},
            {"id": 19, "profile_id": "frontend_charlie", "group_id": 5, "action_verb": "created", "what": "automated visual regression and unit tests", "how": "covering critical user checkout flows", "tools": ["Jest"], "metric_text": "Caught 28 UI regressions before reaching production.", "skills": ["javascript", "typescript"], "text": "created automated visual regression and unit tests covering critical user checkout flows using Jest. Caught 28 UI regressions before reaching production."},
            {"id": 20, "profile_id": "frontend_charlie", "group_id": 5, "action_verb": "developed", "what": "dynamic form builders with custom validation hooks", "how": "supporting multi-step customer onboarding", "tools": ["React", "TypeScript"], "metric_text": "Reduced form completion drop-off by 20%.", "skills": ["react", "typescript"], "text": "developed dynamic form builders with custom validation hooks supporting multi-step customer onboarding using React, TypeScript. Reduced form completion drop-off by 20%."},
            {"id": 21, "profile_id": "frontend_charlie", "group_id": 5, "action_verb": "built", "what": "server-rendered marketing landing pages", "how": "with dynamic OpenGraph and structured SEO metadata", "tools": ["Next.js", "Node.js"], "metric_text": "Increased organic search traffic by 40%.", "skills": ["nextjs", "nodejs"], "text": "built server-rendered marketing landing pages with dynamic OpenGraph and structured SEO metadata using Next.js, Node.js. Increased organic search traffic by 40%."},
            {"id": 22, "profile_id": "frontend_charlie", "group_id": 5, "action_verb": "migrated", "what": "a legacy JavaScript single-page application", "how": "to strict TypeScript with automated type checking", "tools": ["TypeScript", "React"], "metric_text": "Reduced runtime client exceptions by 90%.", "skills": ["typescript", "react"], "text": "migrated a legacy JavaScript single-page application to strict TypeScript with automated type checking using TypeScript, React. Reduced runtime client exceptions by 90%."},
            {"id": 23, "profile_id": "frontend_charlie", "group_id": 6, "action_verb": "refactored", "what": "web navigation and input components", "how": "to conform with WCAG 2.1 AA keyboard and screen reader standards", "tools": [], "metric_text": "Passed third-party accessibility audit with 0 violations.", "skills": ["javascript"], "text": "refactored web navigation and input components to conform with WCAG 2.1 AA keyboard and screen reader standards. Passed third-party accessibility audit with 0 violations."},
            {"id": 24, "profile_id": "frontend_charlie", "group_id": 6, "action_verb": "connected", "what": "single-page application to RESTful endpoints", "how": "using strongly typed API client wrappers with retry interceptors", "tools": ["TypeScript"], "metric_text": "Streamlined error recovery across all user sessions.", "skills": ["typescript", "rest"], "text": "connected single-page application to RESTful endpoints using strongly typed API client wrappers with retry interceptors using TypeScript. Streamlined error recovery across all user sessions."},
            {"id": 25, "profile_id": "frontend_charlie", "group_id": 6, "action_verb": "established", "what": "frontend preview deployment workflows", "how": "with automated bundle analysis on pull requests", "tools": ["GitHub Actions"], "metric_text": "Cut pull request review cycles by 30%.", "skills": ["github-actions", "ci-cd"], "text": "established frontend preview deployment workflows with automated bundle analysis on pull requests using GitHub Actions. Cut pull request review cycles by 30%."},
            {"id": 26, "profile_id": "frontend_charlie", "group_id": 4, "action_verb": "mentored", "what": "junior frontend engineers", "how": "through bi-weekly code quality workshops and pairing", "tools": [], "metric_text": "Improved team delivery velocity by 15%.", "skills": ["practices"], "text": "mentored junior frontend engineers through bi-weekly code quality workshops and pairing. Improved team delivery velocity by 15%."},
        ],
    },
    {
        "id": "devops_evan",
        "name": "Evan DevOps",
        "email": "evan.devops@example.test",
        "headline": "Staff Platform & SRE Engineer",
        "family": "devops",
        "groups": [
            {"id": 7, "profile_id": "devops_evan", "kind": "role", "title": "Staff Platform Engineer", "org": "CloudScale Systems", "period": "2022-2025"},
            {"id": 8, "profile_id": "devops_evan", "kind": "role", "title": "DevOps Engineer", "org": "InfraOps Corp", "period": "2020-2022"},
            {"id": 9, "profile_id": "devops_evan", "kind": "project", "title": "Zero-Downtime Multi-Region Migration", "org": "", "period": "2024"},
        ],
        "facts": [
            {"id": 27, "profile_id": "devops_evan", "group_id": 7, "action_verb": "architected", "what": "multi-tenant production Kubernetes clusters", "how": "with automated horizontal pod autoscaling and network policies", "tools": ["Kubernetes", "Docker", "AWS"], "metric_text": "Maintained 99.99% service uptime across 120 services.", "skills": ["kubernetes", "docker", "aws"], "text": "architected multi-tenant production Kubernetes clusters with automated horizontal pod autoscaling and network policies using Kubernetes, Docker, AWS. Maintained 99.99% service uptime across 120 services."},
            {"id": 28, "profile_id": "devops_evan", "group_id": 7, "action_verb": "automated", "what": "cloud infrastructure provisioning and state locking", "how": "using modular reusable templates", "tools": ["Terraform", "AWS"], "metric_text": "Reduced infrastructure drift and provisioning time by 80%.", "skills": ["terraform", "aws"], "text": "automated cloud infrastructure provisioning and state locking using modular reusable templates using Terraform, AWS. Reduced infrastructure drift and provisioning time by 80%."},
            {"id": 29, "profile_id": "devops_evan", "group_id": 7, "action_verb": "constructed", "what": "automated CI/CD deployment pipelines", "how": "with progressive canary rollouts and automated rollbacks", "tools": ["GitHub Actions", "Docker", "Kubernetes"], "metric_text": "Enabled 10 deployments per day with zero downtime.", "skills": ["github-actions", "docker", "kubernetes", "ci-cd"], "text": "constructed automated CI/CD deployment pipelines with progressive canary rollouts and automated rollbacks using GitHub Actions, Docker, Kubernetes. Enabled 10 deployments per day with zero downtime."},
            {"id": 30, "profile_id": "devops_evan", "group_id": 7, "action_verb": "configured", "what": "centralized cluster log aggregation and alerting", "how": "with structured index lifecycles and retention rules", "tools": ["Elasticsearch"], "metric_text": "Reduced mean time to detect incidents from 45m to 4m.", "skills": ["elasticsearch", "devops"], "text": "configured centralized cluster log aggregation and alerting with structured index lifecycles and retention rules using Elasticsearch. Reduced mean time to detect incidents from 45m to 4m."},
            {"id": 31, "profile_id": "devops_evan", "group_id": 7, "action_verb": "implemented", "what": "cluster secrets management and zero-trust mutual TLS", "how": "with automated certificate rotation", "tools": ["Kubernetes"], "metric_text": "Secured credentials across 4 production environments.", "skills": ["kubernetes", "devops"], "text": "implemented cluster secrets management and zero-trust mutual TLS with automated certificate rotation using Kubernetes. Secured credentials across 4 production environments."},
            {"id": 32, "profile_id": "devops_evan", "group_id": 8, "action_verb": "created", "what": "automated database backup and disaster recovery playbooks", "how": "with point-in-time recovery testing", "tools": ["AWS", "PostgreSQL"], "metric_text": "Lowered recovery point objective to under 5 minutes.", "skills": ["aws", "postgresql"], "text": "created automated database backup and disaster recovery playbooks with point-in-time recovery testing using AWS, PostgreSQL. Lowered recovery point objective to under 5 minutes."},
            {"id": 33, "profile_id": "devops_evan", "group_id": 8, "action_verb": "automated", "what": "container image vulnerability scanning and compliance checks", "how": "in CI pipelines before registry push", "tools": ["Jenkins", "Docker"], "metric_text": "Prevented 15 critical CVEs from reaching production.", "skills": ["jenkins", "docker", "ci-cd"], "text": "automated container image vulnerability scanning and compliance checks in CI pipelines before registry push using Jenkins, Docker. Prevented 15 critical CVEs from reaching production."},
            {"id": 34, "profile_id": "devops_evan", "group_id": 8, "action_verb": "managed", "what": "hybrid cloud VPC networking and peering connections", "how": "with secure transit gateways and egress filters", "tools": ["AWS", "Terraform"], "metric_text": "Interconnected 8 private cloud networks securely.", "skills": ["aws", "terraform"], "text": "managed hybrid cloud VPC networking and peering connections with secure transit gateways and egress filters using AWS, Terraform. Interconnected 8 private cloud networks securely."},
            {"id": 35, "profile_id": "devops_evan", "group_id": 8, "action_verb": "developed", "what": "custom Kubernetes operators and internal CLI tooling", "how": "for automated developer namespace provisioning", "tools": ["Go", "Kubernetes"], "metric_text": "Shortened developer onboarding time from 3 days to 1 hour.", "skills": ["go", "kubernetes"], "text": "developed custom Kubernetes operators and internal CLI tooling for automated developer namespace provisioning using Go, Kubernetes. Shortened developer onboarding time from 3 days to 1 hour."},
            {"id": 36, "profile_id": "devops_evan", "group_id": 9, "action_verb": "migrated", "what": "legacy on-premise virtual machines", "how": "to containerized cloud workloads with zero downtime", "tools": ["Docker", "AWS", "Terraform"], "metric_text": "Decreased annual hosting costs by 35%.", "skills": ["docker", "aws", "terraform"], "text": "migrated legacy on-premise virtual machines to containerized cloud workloads with zero downtime using Docker, AWS, Terraform. Decreased annual hosting costs by 35%."},
            {"id": 37, "profile_id": "devops_evan", "group_id": 9, "action_verb": "engineered", "what": "blue-green deployment strategies for stateful services", "how": "with health-check verification and automated traffic shifting", "tools": ["Kubernetes"], "metric_text": "Eliminated deployment-related service disruptions.", "skills": ["kubernetes", "devops"], "text": "engineered blue-green deployment strategies for stateful services with health-check verification and automated traffic shifting using Kubernetes. Eliminated deployment-related service disruptions."},
            {"id": 38, "profile_id": "devops_evan", "group_id": 9, "action_verb": "wrote", "what": "infrastructure compliance tests and drift detection scripts", "how": "running scheduled checks against cloud state", "tools": ["Python", "Terraform"], "metric_text": "Enforced tagging compliance on 100% of cloud resources.", "skills": ["python", "terraform"], "text": "wrote infrastructure compliance tests and drift detection scripts running scheduled checks against cloud state using Python, Terraform. Enforced tagging compliance on 100% of cloud resources."},
            {"id": 39, "profile_id": "devops_evan", "group_id": 7, "action_verb": "led", "what": "blameless post-mortem reviews and on-call rotation improvements", "how": "establishing SLO and error budget policies", "tools": [], "metric_text": "Decreased repeat infrastructure incidents by 50%.", "skills": ["practices"], "text": "led blameless post-mortem reviews and on-call rotation improvements establishing SLO and error budget policies. Decreased repeat infrastructure incidents by 50%."},
        ],
    },
    {
        "id": "data_george",
        "name": "George Data",
        "email": "george.data@example.test",
        "headline": "Lead Data & Streaming Platform Engineer",
        "family": "data",
        "groups": [
            {"id": 10, "profile_id": "data_george", "kind": "role", "title": "Senior Data Engineer", "org": "DataFlow Analytics", "period": "2022-2025"},
            {"id": 11, "profile_id": "data_george", "kind": "role", "title": "ETL Developer", "org": "MetricPulse", "period": "2020-2022"},
            {"id": 12, "profile_id": "data_george", "kind": "project", "title": "Real-time Event Lakehouse", "org": "", "period": "2024"},
        ],
        "facts": [
            {"id": 40, "profile_id": "data_george", "group_id": 10, "action_verb": "engineered", "what": "real-time distributed streaming data pipelines", "how": "with schema registry validation and checkpointing", "tools": ["Spark", "Kafka", "Python"], "metric_text": "Ingested and transformed 100M events daily with sub-second latency.", "skills": ["spark", "kafka", "python"], "text": "engineered real-time distributed streaming data pipelines with schema registry validation and checkpointing using Spark, Kafka, Python. Ingested and transformed 100M events daily with sub-second latency."},
            {"id": 41, "profile_id": "data_george", "group_id": 10, "action_verb": "designed", "what": "scalable dimensional data warehouse marts", "how": "with automated incremental builds and surrogate key hashing", "tools": ["SQL", "PostgreSQL", "dbt"], "metric_text": "Accelerated analytics query performance by 4x.", "skills": ["sql", "postgresql", "dbt"], "text": "designed scalable dimensional data warehouse marts with automated incremental builds and surrogate key hashing using SQL, PostgreSQL, dbt. Accelerated analytics query performance by 4x."},
            {"id": 42, "profile_id": "data_george", "group_id": 10, "action_verb": "orchestrated", "what": "complex DAG workflows and data dependencies", "how": "with dynamic task mapping and automated alerting", "tools": ["Airflow", "Python"], "metric_text": "Monitored 80 daily batch jobs with 99.8% on-time completion.", "skills": ["airflow", "python"], "text": "orchestrated complex DAG workflows and data dependencies with dynamic task mapping and automated alerting using Airflow, Python. Monitored 80 daily batch jobs with 99.8% on-time completion."},
            {"id": 43, "profile_id": "data_george", "group_id": 10, "action_verb": "developed", "what": "automated data quality validation assertions", "how": "running pre-ingestion anomaly checks and schema contract tests", "tools": ["Python", "Pandas", "dbt"], "metric_text": "Caught 45 schema mismatches and prevented bad data ingestion.", "skills": ["python", "pandas", "dbt"], "text": "developed automated data quality validation assertions running pre-ingestion anomaly checks and schema contract tests using Python, Pandas, dbt. Caught 45 schema mismatches and prevented bad data ingestion."},
            {"id": 44, "profile_id": "data_george", "group_id": 10, "action_verb": "optimized", "what": "slow Spark transformations and shuffle partitioning", "how": "through broadcast joins and memory tuning", "tools": ["Spark", "AWS"], "metric_text": "Reduced cluster compute spend by $15k per month.", "skills": ["spark", "aws"], "text": "optimized slow Spark transformations and shuffle partitioning through broadcast joins and memory tuning using Spark, AWS. Reduced cluster compute spend by $15k per month."},
            {"id": 45, "profile_id": "data_george", "group_id": 11, "action_verb": "implemented", "what": "change data capture (CDC) database replication", "how": "from transactional tables to analytical object storage", "tools": ["Kafka", "PostgreSQL"], "metric_text": "Kept analytical replicas synchronized within 10 seconds.", "skills": ["kafka", "postgresql"], "text": "implemented change data capture (CDC) database replication from transactional tables to analytical object storage using Kafka, PostgreSQL. Kept analytical replicas synchronized within 10 seconds."},
            {"id": 46, "profile_id": "data_george", "group_id": 11, "action_verb": "automated", "what": "SaaS third-party API data feed extraction", "how": "with containerized connector tasks and rate-limit backoff", "tools": ["Python", "Docker"], "metric_text": "Loaded 20+ SaaS data sources into central lakehouse.", "skills": ["python", "docker", "rest"], "text": "automated SaaS third-party API data feed extraction with containerized connector tasks and rate-limit backoff using Python, Docker. Loaded 20+ SaaS data sources into central lakehouse."},
            {"id": 47, "profile_id": "data_george", "group_id": 11, "action_verb": "created", "what": "custom SQL analytics tables and materialized views", "how": "for automated revenue recognition and financial reporting", "tools": ["SQL", "PostgreSQL"], "metric_text": "Cut month-end reporting close cycle from 5 days to 4 hours.", "skills": ["sql", "postgresql"], "text": "created custom SQL analytics tables and materialized views for automated revenue recognition and financial reporting using SQL, PostgreSQL. Cut month-end reporting close cycle from 5 days to 4 hours."},
            {"id": 48, "profile_id": "data_george", "group_id": 12, "action_verb": "deployed", "what": "cloud data infrastructure", "how": "using infrastructure as code with least-privilege IAM roles", "tools": ["AWS", "Terraform", "Python"], "metric_text": "Automated data platform provisioning across 3 regions.", "skills": ["aws", "terraform", "python"], "text": "deployed cloud data infrastructure using infrastructure as code with least-privilege IAM roles using AWS, Terraform, Python. Automated data platform provisioning across 3 regions."},
            {"id": 49, "profile_id": "data_george", "group_id": 12, "action_verb": "maintained", "what": "columnar table compaction and retention lifecycle policies", "how": "for multi-terabyte parquet datasets", "tools": ["Spark", "AWS"], "metric_text": "Reduced cloud storage footprint by 45%.", "skills": ["spark", "aws"], "text": "maintained columnar table compaction and retention lifecycle policies for multi-terabyte parquet datasets using Spark, AWS. Reduced cloud storage footprint by 45%."},
            {"id": 50, "profile_id": "data_george", "group_id": 12, "action_verb": "built", "what": "data preparation and feature transformation scripts", "how": "for analytics and predictive modeling pipelines", "tools": ["Python", "Pandas", "NumPy"], "metric_text": "Supported 8 business analyst teams with clean datasets.", "skills": ["python", "pandas", "numpy"], "text": "built data preparation and feature transformation scripts for analytics and predictive modeling pipelines using Python, Pandas, NumPy. Supported 8 business analyst teams with clean datasets."},
            {"id": 51, "profile_id": "data_george", "group_id": 11, "action_verb": "migrated", "what": "legacy stored procedures to modular data models", "how": "with automated regression testing in CI", "tools": ["dbt", "SQL", "Airflow"], "metric_text": "Retired 4 aging database servers safely.", "skills": ["dbt", "sql", "airflow"], "text": "migrated legacy stored procedures to modular data models with automated regression testing in CI using dbt, SQL, Airflow. Retired 4 aging database servers safely."},
            {"id": 52, "profile_id": "data_george", "group_id": 10, "action_verb": "established", "what": "data governance and automated data lineage standards", "how": "across all production data pipelines", "tools": [], "metric_text": "Increased data discovery efficiency by 50%.", "skills": ["practices"], "text": "established data governance and automated data lineage standards across all production data pipelines. Increased data discovery efficiency by 50%."},
        ],
    },
    {
        "id": "ml_ian",
        "name": "Ian ML",
        "email": "ian.ml@example.test",
        "headline": "Senior Machine Learning & Generative AI Engineer",
        "family": "ml",
        "groups": [
            {"id": 13, "profile_id": "ml_ian", "kind": "role", "title": "Senior Machine Learning Engineer", "org": "NeuralWorks AI", "period": "2022-2025"},
            {"id": 14, "profile_id": "ml_ian", "kind": "role", "title": "Data Scientist & ML Developer", "org": "Predictive Labs", "period": "2020-2022"},
            {"id": 15, "profile_id": "ml_ian", "kind": "project", "title": "Enterprise RAG & LLM Assistant", "org": "", "period": "2024"},
        ],
        "facts": [
            {"id": 53, "profile_id": "ml_ian", "group_id": 13, "action_verb": "trained", "what": "domain-specific transformer language models", "how": "with mixed-precision distributed training and custom loss functions", "tools": ["PyTorch", "Python"], "metric_text": "Outperformed baseline classification accuracy by 14%.", "skills": ["pytorch", "python", "llm"], "text": "trained domain-specific transformer language models with mixed-precision distributed training and custom loss functions using PyTorch, Python. Outperformed baseline classification accuracy by 14%."},
            {"id": 54, "profile_id": "ml_ian", "group_id": 13, "action_verb": "engineered", "what": "real-time model inference microservices", "how": "with dynamic GPU request batching and async concurrency", "tools": ["FastAPI", "Docker", "PyTorch"], "metric_text": "Handled 1,500 requests per second with p95 latency under 45ms.", "skills": ["fastapi", "docker", "pytorch", "rest"], "text": "engineered real-time model inference microservices with dynamic GPU request batching and async concurrency using FastAPI, Docker, PyTorch. Handled 1,500 requests per second with p95 latency under 45ms."},
            {"id": 55, "profile_id": "ml_ian", "group_id": 13, "action_verb": "developed", "what": "an enterprise retrieval-augmented generation (RAG) system", "how": "with semantic hybrid search and reranking", "tools": ["LLMs", "Python", "Redis"], "metric_text": "Improved response context retrieval accuracy to 92%.", "skills": ["llm", "python", "redis"], "text": "developed an enterprise retrieval-augmented generation (RAG) system with semantic hybrid search and reranking using LLMs, Python, Redis. Improved response context retrieval accuracy to 92%."},
            {"id": 56, "profile_id": "ml_ian", "group_id": 13, "action_verb": "built", "what": "automated model training and evaluation pipelines", "how": "with stratified cross-validation and drift monitoring", "tools": ["scikit-learn", "Python", "Docker"], "metric_text": "Automated weekly retraining for fraud detection.", "skills": ["scikit-learn", "python", "docker"], "text": "built automated model training and evaluation pipelines with stratified cross-validation and drift monitoring using scikit-learn, Python, Docker. Automated weekly retraining for fraud detection."},
            {"id": 57, "profile_id": "ml_ian", "group_id": 14, "action_verb": "implemented", "what": "experiment tracking and model registry workflows", "how": "with automated artifact versioning and metric logging", "tools": ["AWS", "Python"], "metric_text": "Tracked 200+ experiments across 5 research engineers.", "skills": ["aws", "python"], "text": "implemented experiment tracking and model registry workflows with automated artifact versioning and metric logging using AWS, Python. Tracked 200+ experiments across 5 research engineers."},
            {"id": 58, "profile_id": "ml_ian", "group_id": 14, "action_verb": "designed", "what": "feature engineering and data preprocessing pipelines", "how": "handling missing values, categorical encoding, and scaling", "tools": ["Python", "Pandas", "NumPy"], "metric_text": "Extracted 85 predictive features from raw user clickstreams.", "skills": ["python", "pandas", "numpy"], "text": "designed feature engineering and data preprocessing pipelines handling missing values, categorical encoding, and scaling using Python, Pandas, NumPy. Extracted 85 predictive features from raw user clickstreams."},
            {"id": 59, "profile_id": "ml_ian", "group_id": 14, "action_verb": "optimized", "what": "deep learning model inference", "how": "through post-training quantization and ONNX runtime acceleration", "tools": ["PyTorch", "Python"], "metric_text": "Decreased model memory footprint by 70% and latency by 3x.", "skills": ["pytorch", "python"], "text": "optimized deep learning model inference through post-training quantization and ONNX runtime acceleration using PyTorch, Python. Decreased model memory footprint by 70% and latency by 3x."},
            {"id": 60, "profile_id": "ml_ian", "group_id": 15, "action_verb": "deployed", "what": "containerized ML inference workloads", "how": "to Kubernetes with rolling updates and automated canary verification", "tools": ["Kubernetes", "Docker"], "metric_text": "Maintained continuous zero-downtime model deployments.", "skills": ["kubernetes", "docker"], "text": "deployed containerized ML inference workloads to Kubernetes with rolling updates and automated canary verification using Kubernetes, Docker. Maintained continuous zero-downtime model deployments."},
            {"id": 61, "profile_id": "ml_ian", "group_id": 15, "action_verb": "conducted", "what": "statistical offline and online A/B testing", "how": "for production recommendation algorithms", "tools": ["Python", "SQL"], "metric_text": "Lifted user click-through rate by 8.5% in production.", "skills": ["python", "sql"], "text": "conducted statistical offline and online A/B testing for production recommendation algorithms using Python, SQL. Lifted user click-through rate by 8.5% in production."},
            {"id": 62, "profile_id": "ml_ian", "group_id": 15, "action_verb": "integrated", "what": "vector database embeddings indexing for 5M documents", "how": "with approximate nearest neighbor search", "tools": ["Python", "PyTorch"], "metric_text": "Accelerated similarity retrieval latency by 8x.", "skills": ["python", "pytorch"], "text": "integrated vector database embeddings indexing for 5M documents with approximate nearest neighbor search using Python, PyTorch. Accelerated similarity retrieval latency by 8x."},
            {"id": 63, "profile_id": "ml_ian", "group_id": 14, "action_verb": "instrumented", "what": "continuous data and prediction drift monitoring", "how": "emitting real-time Prometheus alert metrics on distribution shift", "tools": ["Python"], "metric_text": "Detected feature distribution drift within 1 hour.", "skills": ["python", "devops"], "text": "instrumented continuous data and prediction drift monitoring emitting real-time Prometheus alert metrics on distribution shift using Python. Detected feature distribution drift within 1 hour."},
            {"id": 64, "profile_id": "ml_ian", "group_id": 14, "action_verb": "trained", "what": "gradient boosting classification models", "how": "with Bayesian hyperparameter optimization and feature pruning", "tools": ["scikit-learn", "Python"], "metric_text": "Achieved 0.89 ROC-AUC on holdout validation data.", "skills": ["scikit-learn", "python"], "text": "trained gradient boosting classification models with Bayesian hyperparameter optimization and feature pruning using scikit-learn, Python. Achieved 0.89 ROC-AUC on holdout validation data."},
            {"id": 65, "profile_id": "ml_ian", "group_id": 13, "action_verb": "published", "what": "responsible AI guidelines and prompt evaluation standards", "how": "establishing toxicity checks and hallucination guardrails", "tools": [], "metric_text": "Standardized ML deployment safety checklist company-wide.", "skills": ["practices"], "text": "published responsible AI guidelines and prompt evaluation standards establishing toxicity checks and hallucination guardrails. Standardized ML deployment safety checklist company-wide."},
        ],
    },
]

JOBS_DATA = [
    {
        "id": "jd_backend",
        "title": "Senior Backend Engineer",
        "company": "Apex Cloud Services",
        "family": "backend",
        "seniority": "senior",
        "requirements": [
            {"id": "req_be_1", "jd_id": "jd_backend", "text": "Build scalable REST APIs and microservices in Python with FastAPI", "importance": "must", "mentions": 2, "skills": ["Python", "FastAPI", "REST APIs", "Microservices"]},
            {"id": "req_be_2", "jd_id": "jd_backend", "text": "Strong PostgreSQL database design, SQL query optimization, and schema partitioning", "importance": "must", "mentions": 2, "skills": ["PostgreSQL", "SQL"]},
            {"id": "req_be_3", "jd_id": "jd_backend", "text": "Deploy containerized applications with Docker and Kubernetes in production", "importance": "must", "mentions": 1, "skills": ["Docker", "Kubernetes"]},
            {"id": "req_be_4", "jd_id": "jd_backend", "text": "Asynchronous event-driven architecture using Kafka or distributed message queues", "importance": "must", "mentions": 1, "skills": ["Kafka"]},
            {"id": "req_be_5", "jd_id": "jd_backend", "text": "In-memory caching and session store experience with Redis", "importance": "nice", "mentions": 1, "skills": ["Redis"]},
            {"id": "req_be_6", "jd_id": "jd_backend", "text": "Cloud infrastructure and infrastructure as code using AWS and Terraform", "importance": "nice", "mentions": 1, "skills": ["AWS", "Terraform"]},
        ],
    },
    {
        "id": "jd_frontend",
        "title": "Lead Frontend Engineer",
        "company": "Vanguard Interactive",
        "family": "frontend",
        "seniority": "lead",
        "requirements": [
            {"id": "req_fe_1", "jd_id": "jd_frontend", "text": "Architect complex single-page web applications using React and TypeScript", "importance": "must", "mentions": 2, "skills": ["React", "TypeScript"]},
            {"id": "req_fe_2", "jd_id": "jd_frontend", "text": "Server-side rendering, routing, and web performance optimization using Next.js", "importance": "must", "mentions": 2, "skills": ["Next.js"]},
            {"id": "req_fe_3", "jd_id": "jd_frontend", "text": "API integration with GraphQL and RESTful backend microservices", "importance": "must", "mentions": 1, "skills": ["GraphQL", "REST APIs"]},
            {"id": "req_fe_4", "jd_id": "jd_frontend", "text": "Client-side state management with Redux and accessible responsive UI design", "importance": "must", "mentions": 1, "skills": ["React", "JavaScript"]},
            {"id": "req_fe_5", "jd_id": "jd_frontend", "text": "Automated component and integration testing with Jest and Cypress", "importance": "nice", "mentions": 1, "skills": ["JavaScript", "TypeScript"]},
            {"id": "req_fe_6", "jd_id": "jd_frontend", "text": "CI/CD automation for frontend build and preview deployment using GitHub Actions", "importance": "nice", "mentions": 1, "skills": ["GitHub Actions", "CI/CD"]},
        ],
    },
    {
        "id": "jd_devops",
        "title": "Senior DevOps / Platform Engineer",
        "company": "Stratus Infrastructure",
        "family": "devops",
        "seniority": "senior",
        "requirements": [
            {"id": "req_do_1", "jd_id": "jd_devops", "text": "Production Kubernetes cluster administration, autoscaling, and container orchestration with Docker", "importance": "must", "mentions": 2, "skills": ["Kubernetes", "Docker"]},
            {"id": "req_do_2", "jd_id": "jd_devops", "text": "Infrastructure as Code automation and provisioning with Terraform on AWS cloud", "importance": "must", "mentions": 2, "skills": ["Terraform", "AWS"]},
            {"id": "req_do_3", "jd_id": "jd_devops", "text": "Design and maintain automated CI/CD deployment pipelines using GitHub Actions or Jenkins", "importance": "must", "mentions": 1, "skills": ["GitHub Actions", "Jenkins", "CI/CD"]},
            {"id": "req_do_4", "jd_id": "jd_devops", "text": "Centralized logging, observability, and monitoring with Prometheus, Grafana, or Elasticsearch", "importance": "must", "mentions": 1, "skills": ["Elasticsearch"]},
            {"id": "req_do_5", "jd_id": "jd_devops", "text": "Systems scripting and infrastructure automation with Python, Go, or Linux Bash", "importance": "nice", "mentions": 1, "skills": ["Python", "Go"]},
            {"id": "req_do_6", "jd_id": "jd_devops", "text": "Database administration, backup automation, and disaster recovery for PostgreSQL on AWS", "importance": "nice", "mentions": 1, "skills": ["PostgreSQL", "AWS"]},
        ],
    },
    {
        "id": "jd_data",
        "title": "Senior Data Engineer",
        "company": "Pinnacle Data Systems",
        "family": "data",
        "seniority": "senior",
        "requirements": [
            {"id": "req_da_1", "jd_id": "jd_data", "text": "Build high-throughput distributed data pipelines using Apache Spark and Python", "importance": "must", "mentions": 2, "skills": ["Spark", "Python"]},
            {"id": "req_da_2", "jd_id": "jd_data", "text": "Real-time streaming ingestion and message bus architecture using Kafka", "importance": "must", "mentions": 2, "skills": ["Kafka"]},
            {"id": "req_da_3", "jd_id": "jd_data", "text": "Orchestrate complex DAG data workflows and pipelines using Apache Airflow", "importance": "must", "mentions": 1, "skills": ["Airflow", "Python"]},
            {"id": "req_da_4", "jd_id": "jd_data", "text": "Data modeling, schema design, and dimensional transformations using SQL and dbt", "importance": "must", "mentions": 1, "skills": ["SQL", "dbt", "PostgreSQL"]},
            {"id": "req_da_5", "jd_id": "jd_data", "text": "Data manipulation, cleaning, and quality validation using Pandas and NumPy", "importance": "nice", "mentions": 1, "skills": ["Pandas", "NumPy", "Python"]},
            {"id": "req_da_6", "jd_id": "jd_data", "text": "Cloud data infrastructure provisioning and management on AWS using Terraform", "importance": "nice", "mentions": 1, "skills": ["AWS", "Terraform"]},
        ],
    },
    {
        "id": "jd_ml",
        "title": "Senior Machine Learning Engineer",
        "company": "Cognitive AI Labs",
        "family": "ml",
        "seniority": "senior",
        "requirements": [
            {"id": "req_ml_1", "jd_id": "jd_ml", "text": "Develop, train, and fine-tune deep learning models using PyTorch and Python", "importance": "must", "mentions": 2, "skills": ["PyTorch", "Python"]},
            {"id": "req_ml_2", "jd_id": "jd_ml", "text": "Build and deploy scalable real-time ML inference APIs using FastAPI and Docker", "importance": "must", "mentions": 2, "skills": ["FastAPI", "Docker", "Python", "REST APIs"]},
            {"id": "req_ml_3", "jd_id": "jd_ml", "text": "Generative AI, Large Language Models (LLMs), RAG, and vector search", "importance": "must", "mentions": 1, "skills": ["LLMs", "Python"]},
            {"id": "req_ml_4", "jd_id": "jd_ml", "text": "Classical machine learning, feature engineering, and modeling with scikit-learn", "importance": "must", "mentions": 1, "skills": ["scikit-learn", "Python", "Pandas"]},
            {"id": "req_ml_5", "jd_id": "jd_ml", "text": "Experiment tracking, model registry, and MLOps lifecycle management with AWS", "importance": "nice", "mentions": 1, "skills": ["AWS", "Python"]},
            {"id": "req_ml_6", "jd_id": "jd_ml", "text": "Deploy and orchestrate machine learning container workloads on Kubernetes", "importance": "nice", "mentions": 1, "skills": ["Kubernetes", "Docker"]},
        ],
    },
]


# 10 representative requirements across the 5 job families for corpus-wide retrieval benchmark
BENCHMARK_REQS = [
    "req_be_1",  # Backend REST APIs / FastAPI
    "req_be_2",  # Backend PostgreSQL / SQL
    "req_fe_3",  # Frontend GraphQL & REST APIs
    "req_fe_4",  # Frontend React & Redux state
    "req_do_4",  # DevOps Elasticsearch / Prometheus observability
    "req_do_5",  # DevOps Python & Go scripting
    "req_da_3",  # Data Airflow orchestration
    "req_da_4",  # Data SQL & dbt modeling
    "req_ml_1",  # ML PyTorch deep learning
    "req_ml_3",  # ML LLMs & RAG
]


def generate_labels() -> list[dict[str, object]]:
    """Generates ground truth relevance labels (0-3) for all 65 facts against on-target and off-target JDs.
    Total pairs: 65 facts * 5 JDs = 325 pairs.
    """
    labels: list[dict[str, object]] = []

    # Explicit high-relevance rules (fact_id -> dict[req_id -> (score, note)])
    explicit_grades: dict[int, dict[str, tuple[int, int, int, str]]] = {
        # Profile 1: Backend Ada (facts 1-13)
        1: {  # FastAPI REST API + Redis
            "req_be_1": (3, 3, 3, "Exact match: built high-throughput REST API in Python with FastAPI"),
            "req_be_5": (2, 3, 3, "Uses Redis for request caching"),
            "req_ml_2": (2, 2, 2, "Relevant: FastAPI REST API engineering"),
            "req_fe_3": (1, 1, 1, "Tangential: REST API integration"),
        },
        2: {  # PostgreSQL schema partitioning
            "req_be_2": (3, 3, 3, "Exact match: PostgreSQL schema design and table partitioning"),
            "req_da_4": (2, 2, 2, "Relevant: Relational database design and PostgreSQL"),
            "req_do_6": (1, 2, 2, "Related: PostgreSQL database management"),
        },
        3: {  # Docker + K8s + GitHub Actions CI
            "req_be_3": (3, 3, 3, "Exact match: Docker and Kubernetes microservice containerization"),
            "req_do_1": (2, 3, 3, "Relevant: Docker and Kubernetes container deployment"),
            "req_do_3": (2, 2, 2, "Relevant: GitHub Actions CI pipelines"),
            "req_fe_6": (1, 2, 1, "Tangential: CI/CD automation with GitHub Actions"),
            "req_ml_6": (2, 2, 2, "Relevant: Container and Kubernetes deployment"),
        },
        4: {  # Kafka distributed consumer
            "req_be_4": (3, 3, 3, "Exact match: Kafka distributed consumer and event processing"),
            "req_da_2": (3, 3, 3, "Exact match: Kafka streaming message processing"),
        },
        5: {  # PostgreSQL query optimization
            "req_be_2": (3, 3, 3, "Exact match: PostgreSQL slow query optimization with indexes"),
            "req_da_4": (2, 2, 2, "Relevant: SQL query optimization"),
        },
        6: {  # Flask microservices + auth
            "req_be_1": (2, 2, 2, "Relevant: Python microservice and REST development"),
        },
        7: {  # Redis background workers
            "req_be_5": (3, 3, 3, "Exact match: Redis queue workers and async caching"),
            "req_be_1": (1, 2, 2, "Relevant: Async background handlers for backend APIs"),
        },
        8: {  # Pytest automation
            "req_be_1": (1, 1, 1, "Tangential: Python backend testing"),
        },
        9: {  # AWS + Terraform
            "req_be_6": (3, 3, 3, "Exact match: Cloud infrastructure using AWS and Terraform"),
            "req_do_2": (3, 3, 3, "Exact match: Infrastructure as Code with Terraform and AWS"),
            "req_da_6": (2, 3, 3, "Relevant: AWS and Terraform infrastructure provisioning"),
        },
        10: {  # FastAPI payment webhooks
            "req_be_1": (3, 3, 3, "Exact match: FastAPI REST integration"),
            "req_ml_2": (1, 1, 1, "Tangential: FastAPI webhook handling"),
        },
        11: {  # Prometheus + Grafana
            "req_do_4": (2, 3, 3, "Relevant: Metrics dashboards with Prometheus and Grafana"),
        },
        12: {  # Go microservices
            "req_be_1": (2, 2, 2, "Relevant: Microservices inter-service communication"),
            "req_do_5": (2, 1, 1, "Tangential: Go systems programming"),
        },
        13: {  # Tech lead / mentorship
            "req_be_1": (1, 1, 1, "Tangential: Backend architecture leadership"),
        },

        # Profile 2: Frontend Charlie (facts 14-26)
        14: {  # React + TypeScript + Next.js dashboard
            "req_fe_1": (3, 3, 3, "Exact match: React and TypeScript web application"),
            "req_fe_2": (3, 3, 3, "Exact match: Next.js interactive dashboard"),
            "req_fe_4": (2, 2, 2, "Relevant: Responsive UI design with React"),
        },
        15: {  # Reusable component library
            "req_fe_1": (3, 3, 3, "Exact match: React and TypeScript component architecture"),
            "req_fe_4": (3, 3, 3, "Exact match: Accessible UI design primitives"),
        },
        16: {  # Next.js bundle optimization
            "req_fe_2": (3, 3, 3, "Exact match: Next.js web performance and code splitting"),
        },
        17: {  # GraphQL + TypeScript
            "req_fe_3": (3, 3, 3, "Exact match: GraphQL API integration with TypeScript"),
            "req_be_1": (1, 1, 1, "Tangential: API integration"),
        },
        18: {  # Redux state management
            "req_fe_4": (3, 3, 3, "Exact match: Client-side state management with Redux and React"),
            "req_fe_1": (2, 2, 2, "Relevant: React state management"),
        },
        19: {  # Jest + Cypress testing
            "req_fe_5": (3, 3, 3, "Exact match: Automated testing with Jest and visual regression"),
        },
        20: {  # Dynamic form builders
            "req_fe_1": (2, 2, 2, "Relevant: React and TypeScript form components"),
            "req_fe_4": (2, 2, 2, "Relevant: Custom UI hooks and accessibility"),
        },
        21: {  # Next.js SSR landing pages
            "req_fe_2": (3, 3, 3, "Exact match: Server-side rendering with Next.js"),
        },
        22: {  # TypeScript migration
            "req_fe_1": (3, 3, 3, "Exact match: TypeScript and React strict typing migration"),
            "req_fe_5": (1, 2, 1, "Tangential: Strict TypeScript typing"),
        },
        23: {  # WCAG 2.1 AA accessibility
            "req_fe_4": (3, 3, 3, "Exact match: Accessible responsive UI design"),
        },
        24: {  # RESTful API client in TypeScript
            "req_fe_3": (2, 3, 3, "Relevant: RESTful API client integration with TypeScript"),
            "req_be_1": (1, 1, 1, "Tangential: REST API client"),
        },
        25: {  # GitHub Actions frontend preview CI
            "req_fe_6": (3, 3, 3, "Exact match: Frontend CI/CD with GitHub Actions"),
            "req_do_3": (1, 2, 1, "Tangential: GitHub Actions CI workflow"),
        },
        26: {  # Mentoring junior frontend devs
            "req_fe_1": (1, 1, 1, "Tangential: Frontend engineering leadership"),
        },

        # Profile 3: DevOps Evan (facts 27-39)
        27: {  # Production Kubernetes + Docker on AWS
            "req_do_1": (3, 3, 3, "Exact match: Production Kubernetes cluster admin and Docker on AWS"),
            "req_be_3": (2, 3, 3, "Relevant: Kubernetes and Docker container orchestration"),
            "req_ml_6": (2, 2, 2, "Relevant: Kubernetes cluster administration"),
        },
        28: {  # Terraform + AWS IaC
            "req_do_2": (3, 3, 3, "Exact match: Terraform and AWS cloud provisioning"),
            "req_be_6": (3, 3, 3, "Exact match: AWS and Terraform infrastructure as code"),
            "req_da_6": (3, 3, 3, "Exact match: Terraform and AWS cloud management"),
        },
        29: {  # GitHub Actions + Canary deployment
            "req_do_3": (3, 3, 3, "Exact match: CI/CD deployment pipelines with GitHub Actions and K8s"),
            "req_be_3": (2, 2, 2, "Relevant: Container deployment automation"),
            "req_fe_6": (1, 2, 2, "Relevant: GitHub Actions CI/CD automation"),
        },
        30: {  # Elasticsearch log aggregation + APM
            "req_do_4": (3, 3, 3, "Exact match: Elasticsearch log aggregation and APM monitoring"),
        },
        31: {  # Vault secrets + K8s security
            "req_do_1": (2, 2, 2, "Relevant: Kubernetes security and credentials"),
        },
        32: {  # AWS + PostgreSQL backup and DR
            "req_do_6": (3, 3, 3, "Exact match: PostgreSQL database backup and recovery on AWS"),
            "req_be_2": (2, 2, 2, "Relevant: PostgreSQL database administration"),
        },
        33: {  # Jenkins + Docker security in CI
            "req_do_3": (3, 3, 3, "Exact match: Jenkins CI/CD vulnerability scanning with Docker"),
        },
        34: {  # Hybrid cloud networking AWS + Terraform
            "req_do_2": (2, 3, 3, "Relevant: AWS and Terraform cloud networking"),
            "req_be_6": (2, 2, 2, "Relevant: Cloud infrastructure setup on AWS"),
        },
        35: {  # Go Kubernetes operators & CLI
            "req_do_5": (3, 3, 3, "Exact match: Go and Kubernetes infrastructure automation"),
            "req_do_1": (2, 2, 2, "Relevant: Custom Kubernetes operators"),
        },
        36: {  # Cloud migration Docker + AWS + Terraform
            "req_do_2": (2, 2, 2, "Relevant: Cloud workload migration using Terraform on AWS"),
            "req_be_6": (2, 2, 2, "Relevant: Cloud infrastructure migration with AWS"),
        },
        37: {  # Blue-green deployments on K8s
            "req_do_1": (3, 3, 3, "Exact match: Kubernetes deployment strategies"),
        },
        38: {  # Python + Terraform compliance scripts
            "req_do_5": (2, 3, 3, "Relevant: Infrastructure scripting with Python and Terraform"),
            "req_do_2": (2, 2, 2, "Relevant: Terraform compliance enforcement"),
        },
        39: {  # Post-mortem & SRE SLOs
            "req_do_4": (1, 2, 1, "Tangential: Observability and incident management"),
        },

        # Profile 4: Data George (facts 40-52)
        40: {  # Apache Spark + Kafka streaming
            "req_da_1": (3, 3, 3, "Exact match: Real-time distributed data pipelines with Spark and Python"),
            "req_da_2": (3, 3, 3, "Exact match: Kafka real-time streaming ingestion"),
            "req_be_4": (2, 3, 3, "Relevant: Kafka distributed event pipeline"),
        },
        41: {  # SQL + PostgreSQL + dbt marts
            "req_da_4": (3, 3, 3, "Exact match: Data modeling and dimensional transforms using SQL and dbt"),
            "req_be_2": (2, 2, 2, "Relevant: PostgreSQL schema and SQL data design"),
        },
        42: {  # Apache Airflow DAGs
            "req_da_3": (3, 3, 3, "Exact match: DAG data workflows using Apache Airflow and Python"),
        },
        43: {  # Data quality with Python, Pandas, dbt
            "req_da_5": (3, 3, 3, "Exact match: Data quality validation and anomaly checks using Pandas"),
            "req_da_4": (2, 2, 2, "Relevant: dbt data contract assertions"),
        },
        44: {  # Spark memory & partition optimization
            "req_da_1": (3, 3, 3, "Exact match: Apache Spark performance and shuffle optimization"),
            "req_da_6": (1, 2, 2, "Related: AWS compute cluster cost optimization"),
        },
        45: {  # CDC replication Kafka + PostgreSQL
            "req_da_2": (3, 3, 3, "Exact match: Kafka message streaming and CDC replication"),
            "req_be_4": (2, 2, 2, "Relevant: Kafka database replication"),
            "req_be_2": (2, 2, 2, "Relevant: PostgreSQL change data capture"),
        },
        46: {  # API data extraction with Python + Docker
            "req_da_1": (1, 1, 1, "Tangential: Python data extraction"),
            "req_be_1": (1, 1, 1, "Tangential: REST API client ingestion"),
        },
        47: {  # SQL analytics and materialized views
            "req_da_4": (3, 3, 3, "Exact match: Custom SQL analytics and database views"),
            "req_be_2": (2, 2, 2, "Relevant: SQL materialized views and optimization"),
        },
        48: {  # AWS + Terraform data platform
            "req_da_6": (3, 3, 3, "Exact match: Cloud data infrastructure on AWS using Terraform"),
            "req_do_2": (2, 3, 3, "Relevant: AWS infrastructure provisioning with Terraform"),
            "req_be_6": (2, 2, 2, "Relevant: AWS and Terraform provisioning"),
        },
        49: {  # Parquet & Spark compaction on AWS
            "req_da_1": (2, 2, 2, "Relevant: Spark Parquet table maintenance"),
            "req_da_6": (2, 2, 2, "Relevant: AWS S3 storage management"),
        },
        50: {  # Python + Pandas + NumPy feature prep
            "req_da_5": (3, 3, 3, "Exact match: Data manipulation using Pandas and NumPy"),
            "req_ml_4": (2, 2, 2, "Relevant: Feature preparation with Pandas and NumPy"),
        },
        51: {  # dbt + SQL + Airflow legacy migration
            "req_da_4": (3, 3, 3, "Exact match: dbt and SQL data modeling"),
            "req_da_3": (2, 2, 2, "Relevant: Airflow workflow orchestration"),
        },
        52: {  # Data governance & lineage
            "req_da_4": (1, 1, 1, "Tangential: Data governance standards"),
        },

        # Profile 5: ML Ian (facts 53-65)
        53: {  # PyTorch transformer fine-tuning
            "req_ml_1": (3, 3, 3, "Exact match: Deep learning model training and fine-tuning with PyTorch"),
            "req_ml_3": (3, 3, 3, "Exact match: Transformer language model development"),
        },
        54: {  # FastAPI + Docker + PyTorch inference
            "req_ml_2": (3, 3, 3, "Exact match: Real-time inference microservice with FastAPI and Docker"),
            "req_be_1": (2, 3, 3, "Relevant: Scalable FastAPI REST service with Docker"),
            "req_be_3": (2, 2, 2, "Relevant: Docker containerization of services"),
        },
        55: {  # RAG + LLMs + Redis
            "req_ml_3": (3, 3, 3, "Exact match: Enterprise RAG and LLM semantic search"),
            "req_be_5": (1, 2, 1, "Tangential: Redis used for context caching"),
        },
        56: {  # scikit-learn ML pipelines
            "req_ml_4": (3, 3, 3, "Exact match: Machine learning model pipelines using scikit-learn"),
        },
        57: {  # MLflow + AWS experiment tracking
            "req_ml_5": (3, 3, 3, "Exact match: MLOps experiment tracking and model registry on AWS"),
            "req_do_2": (1, 1, 1, "Tangential: AWS cloud resources for ML"),
        },
        58: {  # Pandas + NumPy feature engineering
            "req_ml_4": (3, 3, 3, "Exact match: Feature engineering and data preprocessing with Pandas/NumPy"),
            "req_da_5": (2, 3, 3, "Relevant: Data transformation using Pandas and NumPy"),
        },
        59: {  # PyTorch quantization and ONNX
            "req_ml_1": (2, 3, 3, "Relevant: PyTorch deep learning model optimization"),
            "req_ml_2": (2, 2, 2, "Relevant: Low-latency ML inference optimization"),
        },
        60: {  # ML deployment to Kubernetes
            "req_ml_6": (3, 3, 3, "Exact match: Kubernetes container deployment for ML workloads"),
            "req_do_1": (2, 2, 2, "Relevant: Kubernetes container deployment"),
            "req_be_3": (1, 2, 2, "Relevant: Kubernetes containerized service deployment"),
        },
        61: {  # A/B testing recommendation algorithms
            "req_ml_4": (2, 2, 2, "Relevant: Statistical evaluation of ML models"),
        },
        62: {  # Vector database indexing with PyTorch
            "req_ml_3": (3, 3, 3, "Exact match: Vector embeddings and similarity search for LLMs"),
            "req_ml_1": (2, 2, 2, "Relevant: PyTorch embeddings extraction"),
        },
        63: {  # Model drift monitoring with Prometheus
            "req_ml_5": (2, 2, 2, "Relevant: Continuous model monitoring"),
            "req_do_4": (1, 2, 1, "Tangential: Prometheus monitoring and alerting"),
        },
        64: {  # Gradient boosting with scikit-learn
            "req_ml_4": (3, 3, 3, "Exact match: Classical machine learning with scikit-learn"),
        },
        65: {  # Responsible AI guidelines
            "req_ml_3": (1, 1, 1, "Tangential: Prompt evaluation and AI safety standards"),
        },
    }

    # Now iterate over all 65 facts and the 10 benchmark requirements
    # 65 facts * 10 requirements = 650 labeled pairs
    labels: list[dict[str, object]] = []
    facts = [f for p in PROFILES_DATA for f in p["facts"]]

    for req_id in BENCHMARK_REQS:
        for fact in facts:
            fid = fact["id"]
            if fid in explicit_grades and req_id in explicit_grades[fid]:
                a1, a2, cons, note = explicit_grades[fid][req_id]
            else:
                a1, a2, cons, note = 0, 0, 0, "No strong overlap"
            labels.append({
                "fact_id": fid,
                "requirement_id": req_id,
                "annotator_1": a1,
                "annotator_2": a2,
                "label": cons,
                "note": note,
            })

    return labels


def generate_rewrites() -> list[dict[str, object]]:
    """Rewrite cases for testing validators V1-V4 pass rates and safety.
    Each case has valid candidates passing V1-V4 and seeded violation candidates failing V1-V4.
    """
    return [
        {
            "fact_id": 1,
            "fact_text": "built a high-throughput REST API for orders with request caching and async handlers using Python, FastAPI, Redis. Cut p95 latency from 800ms to 320ms.",
            "fact_verb": "built",
            "tools": ["Python", "FastAPI", "Redis", "rest"],
            "lines": 2,
            "candidates": [
                {"text": "Engineered high-throughput REST API with request caching using Python, FastAPI, and Redis, reducing p95 latency from 800ms to 320ms.", "is_valid": True, "seeded_violation": ""},
                {"text": "Built order REST endpoints using FastAPI and Redis cache, lowering p95 latency from 800ms to 320ms.", "is_valid": True, "seeded_violation": ""},
                {"text": "Developed Python and FastAPI REST services with Redis caching, cutting p95 response times from 800ms to 320ms.", "is_valid": True, "seeded_violation": ""},
                {"text": "Engineered high-throughput REST API with request caching using Python, FastAPI, and Redis, cutting p95 latency from 800ms to 100ms.", "is_valid": False, "seeded_violation": "invented_number"},
                {"text": "Built REST endpoints using Python, FastAPI, Redis, and MongoDB, cutting latency from 800ms to 320ms.", "is_valid": False, "seeded_violation": "invented_tool"},
            ],
        },
        {
            "fact_id": 2,
            "fact_text": "designed a PostgreSQL database schema with partitioned tables and connection pooling using PostgreSQL. Handled 2,000 writes per second without locking.",
            "fact_verb": "designed",
            "tools": ["PostgreSQL", "sql"],
            "lines": 2,
            "candidates": [
                {"text": "Designed partitioned PostgreSQL database schema with connection pooling, sustaining 2,000 writes per second without locking.", "is_valid": True, "seeded_violation": ""},
                {"text": "Engineered PostgreSQL database schema with partitioned tables and connection pooling, supporting 2,000 writes per second without locking.", "is_valid": True, "seeded_violation": ""},
                {"text": "Built partitioned PostgreSQL database schema with connection pooling, handling 2,000 writes per second without locking.", "is_valid": True, "seeded_violation": ""},
                {"text": "Designed partitioned PostgreSQL database schema sustaining 5,000 writes per second without locking.", "is_valid": False, "seeded_violation": "invented_number"},
                {"text": "Designed partitioned PostgreSQL database schema using Cassandra, handling 2,000 writes per second without locking.", "is_valid": False, "seeded_violation": "invented_tool"},
            ],
        },
        {
            "fact_id": 14,
            "fact_text": "built a responsive web application dashboard with interactive charts and real-time streaming updates using React, TypeScript, Next.js. Improved user engagement by 35%.",
            "fact_verb": "built",
            "tools": ["React", "TypeScript", "Next.js", "javascript"],
            "lines": 2,
            "candidates": [
                {"text": "Engineered responsive web application dashboard with interactive charts and real-time streaming updates using React, TypeScript, and Next.js, lifting user engagement by 35%.", "is_valid": True, "seeded_violation": ""},
                {"text": "Built responsive web application dashboard with interactive charts and real-time streaming updates using React, Next.js, and TypeScript, improving user engagement by 35%.", "is_valid": True, "seeded_violation": ""},
                {"text": "Developed Next.js and React web dashboard application with TypeScript, increasing user engagement by 35%.", "is_valid": True, "seeded_violation": ""},
                {"text": "Built responsive web application dashboard using React, TypeScript, and Next.js, lifting user engagement by 80%.", "is_valid": False, "seeded_violation": "invented_number"},
                {"text": "Built responsive web application dashboard using React, TypeScript, Next.js, and Angular, lifting user engagement by 35%.", "is_valid": False, "seeded_violation": "invented_tool"},
            ],
        },
        {
            "fact_id": 27,
            "fact_text": "architected multi-tenant production Kubernetes clusters with automated horizontal pod autoscaling and network policies using Kubernetes, Docker, AWS. Maintained 99.99% service uptime across 120 services.",
            "fact_verb": "architected",
            "tools": ["Kubernetes", "Docker", "AWS"],
            "lines": 2,
            "candidates": [
                {"text": "Architected multi-tenant production Kubernetes clusters with automated horizontal pod autoscaling and network policies on AWS, maintaining 99.99% service uptime across 120 services.", "is_valid": True, "seeded_violation": ""},
                {"text": "Engineered multi-tenant production Kubernetes clusters with autoscaling on AWS using Docker, sustaining 99.99% service uptime across 120 services.", "is_valid": True, "seeded_violation": ""},
                {"text": "Deployed multi-tenant production Kubernetes clusters with Docker on AWS, keeping 99.99% service uptime across 120 services.", "is_valid": True, "seeded_violation": ""},
                {"text": "Architected multi-tenant production Kubernetes clusters on AWS, maintaining 99.999% uptime across 500 services.", "is_valid": False, "seeded_violation": "invented_number"},
                {"text": "Architected production Kubernetes clusters on AWS using Docker and Nomad, maintaining 99.99% service uptime across 120 services.", "is_valid": False, "seeded_violation": "invented_tool"},
            ],
        },
        {
            "fact_id": 40,
            "fact_text": "engineered real-time distributed streaming data pipelines with schema registry validation and checkpointing using Spark, Kafka, Python. Ingested and transformed 100M events daily with sub-second latency.",
            "fact_verb": "engineered",
            "tools": ["Spark", "Kafka", "Python"],
            "lines": 2,
            "candidates": [
                {"text": "Engineered real-time distributed streaming data pipelines with schema validation using Apache Spark, Kafka, and Python, processing 100M events daily with sub-second latency.", "is_valid": True, "seeded_violation": ""},
                {"text": "Constructed distributed streaming data pipelines using Spark, Kafka, and Python, ingesting and transforming 100M events daily with sub-second latency.", "is_valid": True, "seeded_violation": ""},
                {"text": "Built Kafka and Spark streaming data pipelines with Python, handling 100M events daily with sub-second latency.", "is_valid": True, "seeded_violation": ""},
                {"text": "Engineered streaming data pipelines using Spark, Kafka, and Python, ingesting 500M events daily.", "is_valid": False, "seeded_violation": "invented_number"},
                {"text": "Engineered real-time streaming data pipelines using Spark, Kafka, Python, and Flink, processing 100M events daily.", "is_valid": False, "seeded_violation": "invented_tool"},
            ],
        },
    ]


def main() -> None:
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Profiles
    (GOLDEN_DIR / "profiles.yaml").write_text(
        yaml.safe_dump({"profiles": PROFILES_DATA}, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )

    # 2. Jobs
    (GOLDEN_DIR / "jobs.yaml").write_text(
        yaml.safe_dump({"jobs": JOBS_DATA}, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )

    # 3. Labels
    labels = generate_labels()
    (GOLDEN_DIR / "labels.yaml").write_text(
        yaml.safe_dump({"labels": labels}, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )

    # 4. Rewrites
    rewrites = generate_rewrites()
    (GOLDEN_DIR / "rewrites.yaml").write_text(
        yaml.safe_dump({"rewrites": rewrites}, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )

    print(f"Generated golden set: {len(PROFILES_DATA)} profiles, {len(JOBS_DATA)} JDs, {len(labels)} labels, {len(rewrites)} rewrite cases.")

    # 5. Precompute and persist embeddings
    dataset = load_golden_dataset(GOLDEN_DIR)
    embedder = MiniLMEmbedder("sentence-transformers/all-MiniLM-L6-v2")
    fact_embs, req_embs = load_or_compute_embeddings(dataset, embedder, GOLDEN_DIR, force_recompute=True)
    print(f"Precomputed and saved embeddings: {len(fact_embs)} facts, {len(req_embs)} requirements.")


if __name__ == "__main__":
    main()
