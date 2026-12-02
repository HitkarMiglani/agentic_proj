"""Signs up a new synthetic user on a running API, loads a dummy profile, and generates a resume."""

import sys
from pathlib import Path

import httpx

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
EMAIL = "demo-test@example.test"
PASSWORD = "Demo-pass-123"

HEADER = {
    "name": "Riya Sample",
    "email": "riya.sample@example.test",
    "phone": "+1 555 010 0142",
    "headline": "AI Developer",
    "location": "Springfield",
}

EDUCATION = [
    {
        "institution": "Example Institute of Technology",
        "degree": "MSc Artificial Intelligence",
        "period": "2018-2020",
    },
    {
        "institution": "Test State University",
        "degree": "BSc Computer Science",
        "period": "2014-2018",
    },
]

SECTION_ITEMS = [
    ("certificate", "Example Cloud Certified Machine Learning Specialist"),
    ("certificate", "Example Deep Learning Specialization"),
    ("certificate", "Certified Kubernetes Application Developer"),
    ("publication", "Retrieval-augmented agents at scale, Example AI Journal 2024"),
    ("publication", "Cutting inference latency with quantization, Sample ML Conf 2023"),
    ("achievement", "Won internal hackathon for agent evaluation tooling"),
]

# (kind, title, org, period, facts); fact = (verb, what, how, tools, metric)
GROUPS = [
    (
        "role", "AI Engineer", "Acme Test Labs", "2022-2025",
        [
            ("built", "an LLM agent platform", "with tool calling and memory",
             ["Python", "LangChain", "FastAPI"], "Served 40k requests per day."),
            ("designed", "a retrieval-augmented generation service", "with hybrid search",
             ["Python", "PostgreSQL", "pgvector"], "Raised answer accuracy from 71% to 89%."),
            ("led", "a team of 4 engineers", "through three releases", [],
             "Shipped 3 releases on schedule."),
            ("deployed", "model services to the cloud", "with CI pipelines",
             ["Docker", "Kubernetes", "AWS"], "Reduced deploy time by 60%."),
        ],
    ),
    (
        "role", "Software Developer", "Initech Test", "2020-2022",
        [
            ("developed", "internal ML tooling", "for analysts", ["Python", "Flask"],
             "Saved 10 hours per week."),
            ("tested", "data validation flows", "with automated suites", ["Python"],
             "Raised coverage to 88%."),
            ("automated", "model retraining jobs", "with scheduled pipelines",
             ["Python", "Docker"], "Cut manual effort by 70%."),
            ("integrated", "a third-party scoring API", "with retries and caching",
             ["Python", "Redis"], "Cut error rate by 45%."),
        ],
    ),
    (
        "project", "Core AI Agent Framework", "", "2024",
        [
            ("architected", "a modular agent framework", "with pluggable tools",
             ["Python", "LangChain"], "Adopted by 5 internal teams."),
            ("implemented", "multi-step planning and tool routing", "with typed outputs",
             ["Python", "Pydantic"], "Completed 92% of benchmark tasks."),
            ("built", "an evaluation harness for agents", "with regression suites",
             ["Python", "pytest"], "Caught 30 regressions before release."),
            ("designed", "a memory layer for agents", "with vector search",
             ["pgvector", "PostgreSQL"], "Lifted recall by 25%."),
            ("documented", "the framework APIs", "with runnable examples", [],
             "Cut onboarding from 3 days to 1 day."),
        ],
    ),
    (
        "project", "Software Performance Upgrade", "", "2023",
        [
            ("optimized", "slow SQL queries", "using indexes and caching",
             ["PostgreSQL", "SQL", "Redis"], "Sped up reports 5x."),
            ("refactored", "a monolithic service", "into async workers",
             ["Python", "FastAPI"], "Cut p95 latency from 800ms to 320ms."),
            ("reduced", "cloud costs", "by right-sizing containers",
             ["Docker", "Kubernetes", "AWS"], "Saved 35% of monthly spend."),
            ("monitored", "service health", "with dashboards and alerts",
             ["Grafana", "Prometheus"], "Lowered incident time by 50%."),
        ],
    ),
    (
        "project", "Data Platform Pipelines", "", "2022",
        [
            ("built", "streaming ingestion pipelines", "with exactly-once handling",
             ["Kafka", "Python", "Spark"], "Processed 50k events per minute."),
            ("designed", "a PostgreSQL warehouse schema", "with partitioned tables",
             ["PostgreSQL", "SQL"], "Handled 2,000 writes per second."),
            ("implemented", "data quality checks", "with automated alerts",
             ["Python", "Airflow"], "Cut bad records by 80%."),
            ("deployed", "the pipeline to the cloud", "with infrastructure as code",
             ["AWS", "Terraform"], "Cut setup time from 2 days to 2 hours."),
        ],
    ),
    (
        "project", "ML Churn Prediction", "", "2021",
        [
            ("developed", "a gradient boosted churn model", "with feature engineering",
             ["Python", "scikit-learn", "XGBoost"], "Reached 0.91 AUC."),
            ("engineered", "150 behavioral features", "from event logs",
             ["Python", "pandas", "SQL"], "Improved recall by 18%."),
            ("deployed", "the model behind an API", "with monitoring",
             ["FastAPI", "Docker"], "Served predictions in under 50ms."),
            ("analyzed", "model drift", "with scheduled reports", ["Python", "pandas"],
             "Triggered retraining 3 weeks sooner."),
        ],
    ),
    (
        "project", "Computer Vision Quality Inspection", "", "2020",
        [
            ("developed", "a defect detection model", "with transfer learning",
             ["Python", "PyTorch"], "Hit 96% precision."),
            ("optimized", "inference", "with quantization and batching",
             ["PyTorch", "ONNX"], "Cut latency by 4x."),
            ("built", "a labeling workflow", "with active learning", ["Python"],
             "Reduced labeling effort by 40%."),
            ("deployed", "models to edge devices", "with containers", ["Docker"],
             "Ran on 200 devices."),
        ],
    ),
    (
        "project", "Multilingual NLP Assistant", "", "2019",
        [
            ("improved", "a transformer for intent detection", "with domain data",
             ["Python", "PyTorch", "Hugging Face"], "Raised F1 from 0.78 to 0.90."),
            ("built", "a chat backend", "with streaming responses",
             ["Python", "FastAPI"], "Supported 500 concurrent chats."),
            ("created", "an annotation guide", "for 3 languages", [],
             "Reached 0.85 annotator agreement."),
            ("tested", "model robustness", "with adversarial inputs", ["Python", "pytest"],
             "Fixed 12 failure patterns."),
        ],
    ),
]

JOB_TEXT = """AI Developer - Example Robotics Software

We are hiring an AI Developer to build LLM-powered agents and machine learning services.

Responsibilities:
- Build and ship LLM agents and retrieval-augmented generation (RAG) systems in Python.
- Design APIs with FastAPI and deploy services with Docker and Kubernetes on AWS.
- Train, evaluate and monitor machine learning models using PyTorch or scikit-learn.
- Build data pipelines and optimize PostgreSQL queries and service performance.
- Work with vector databases such as pgvector for semantic search.

Requirements:
- Strong Python and 3+ years of experience building AI or ML applications.
- Experience with LangChain or similar agent frameworks.
- Solid SQL and PostgreSQL skills.
- Nice to have: Kafka, Spark, Terraform, publications in machine learning.
"""


def check(response: httpx.Response, expected: int = 200) -> httpx.Response:
    if response.status_code not in (expected, 200, 201):
        raise SystemExit(f"{response.request.method} {response.request.url}: "
                         f"{response.status_code} {response.text[:300]}")
    return response


def load_profile(client: httpx.Client) -> None:
    check(client.patch("/me", json=HEADER))
    for row in EDUCATION:
        check(client.post("/education", json=row))
    for section, text in SECTION_ITEMS:
        check(client.post("/section-items", json={"section": section, "text": text}))

    fact_count = 0
    for kind, title, org, period, facts in GROUPS:
        group_id = check(client.post(
            "/groups", json={"kind": kind, "title": title, "org": org, "period": period}
        )).json()["id"]
        for verb, what, how, tools, metric in facts:
            fact = check(client.post("/facts", json={
                "group_id": group_id, "action_verb": verb, "what": what, "how": how,
                "tools": tools, "metric_text": metric,
            }))
            fact_id = fact.json()["id"]
            tags = check(client.get(f"/facts/{fact_id}/tags")).json()
            check(client.post(f"/facts/{fact_id}/tags/confirm",
                              json={"skill_ids": [t["skill_id"] for t in tags]}))
            fact_count += 1
    for name in ("Python", "SQL", "PyTorch", "FastAPI"):
        check(client.put("/skills", json={"name": name}))
    print(f"loaded {len(GROUPS)} groups, {fact_count} facts")


def authenticate(client: httpx.Client) -> bool:
    """Logs in if the demo user exists; otherwise signs up. Returns True when the user is new."""
    credentials = {"email": EMAIL, "password": PASSWORD}
    login = client.post("/auth/login", json=credentials)
    is_new = login.status_code != 200
    token_response = (
        client.post("/auth/signup", json={**credentials, "name": HEADER["name"]})
        if is_new
        else login
    )
    client.headers["Authorization"] = f"Bearer {check(token_response).json()['access_token']}"
    print(f"{'signed up' if is_new else 'logged in'} {EMAIL}")
    return is_new


def main() -> None:
    with httpx.Client(base_url=BASE_URL, timeout=300) as client:
        if authenticate(client):
            load_profile(client)
        else:
            print("profile exists, skipping fill")

        jobs = check(client.get("/jobs")).json()
        job = jobs[0] if jobs else check(client.post("/jobs", json={"raw_text": JOB_TEXT})).json()
        print(f"job {job['id']}: family={job['family']} seniority={job['seniority']}")
        resume = check(client.post(f"/jobs/{job['id']}/resumes", json={})).json()
        print(f"resume {resume['id']} v{resume['version']}")

        pdf = check(client.get(f"/resumes/{resume['id']}/pdf")).content
        out = Path(__file__).resolve().parent.parent / "demo_resume.pdf"
        out.write_bytes(pdf)
        print(f"saved {out} ({len(pdf)} bytes)")


if __name__ == "__main__":
    main()
