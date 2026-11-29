"""Synthetic candidate data only; no real person or employer appears in any fixture."""

from fastapi.testclient import TestClient

from engine.models import Importance, ParsedJD, Requirement

HEADER = {
    "name": "Ada Example",
    "email": "ada.example@example.test",
    "phone": "+1 555 010 0199",
    "headline": "Backend Engineer",
    "location": "Springfield",
}

GROUPS = [
    ("role", "Backend Engineer", "Acme Test Co", "2022-2025"),
    ("role", "Junior Developer", "Initech Test", "2020-2022"),
    ("project", "Event Pipeline", "", "2024"),
    ("project", "Infra Toolkit", "", "2023"),
]

FACTS = [
    (
        0,
        "built",
        "a REST API for orders",
        "with request caching",
        ["Python", "FastAPI", "Redis"],
        "Cut p95 latency from 800ms to 320ms.",
    ),
    (
        0,
        "designed",
        "a PostgreSQL schema",
        "with partitioned tables",
        ["PostgreSQL"],
        "Handled 2,000 writes per second.",
    ),
    (
        0,
        "migrated",
        "batch jobs to containers",
        "with CI pipelines",
        ["Docker", "Kubernetes"],
        "Reduced deploy time by 60%.",
    ),
    (
        0,
        "led",
        "a team of 4 engineers",
        "through two releases",
        [],
        "Shipped 2 releases on schedule.",
    ),
    (
        0,
        "optimized",
        "slow SQL queries",
        "using indexes",
        ["PostgreSQL", "SQL"],
        "Sped up reports 5x.",
    ),
    (
        1,
        "developed",
        "internal admin tooling",
        "for support staff",
        ["Python", "Flask"],
        "Saved 10 hours per week.",
    ),
    (1, "tested", "payment flows", "with automated suites", ["Python"], "Raised coverage to 85%."),
    (1, "maintained", "legacy PHP scripts", "during a rewrite", [], ""),
    (
        2,
        "implemented",
        "a streaming consumer",
        "with exactly-once handling",
        ["Kafka", "Python"],
        "Processed 50k events per minute.",
    ),
    (
        2,
        "deployed",
        "the pipeline to the cloud",
        "with infrastructure as code",
        ["AWS", "Terraform"],
        "",
    ),
    (2, "built", "dashboards", "for pipeline health", ["Grafana"], ""),
    (
        3,
        "automated",
        "environment setup",
        "with shell scripts",
        ["Docker"],
        "Cut onboarding from 2 days to 2 hours.",
    ),
    (3, "wrote", "a Kubernetes operator", "for tenant provisioning", ["Go", "Kubernetes"], ""),
    (3, "created", "a CLI", "for log analysis", ["Go"], "Parsed 1GB of logs in 12 seconds."),
]

SECTION_ITEMS = [
    ("certificate", "AWS Certified Developer Associate"),
    ("certificate", "Certified Kubernetes Application Developer"),
    ("achievement", "Won internal hackathon for pipeline observability"),
    ("publication", "Practical event-driven design, Example Journal 2024"),
]

JOB_TEXT = (
    "Backend engineer wanted: Python REST APIs, PostgreSQL, Docker and Kubernetes, AWS, Kafka."
)


def job_description() -> ParsedJD:
    must, nice = Importance.MUST, Importance.NICE
    return ParsedJD(
        title="Backend Engineer",
        family="backend",
        seniority="mid",
        requirements=(
            Requirement(
                text="Build REST APIs in Python", importance=must, skills=("Python", "REST APIs")
            ),
            Requirement(
                text="Strong PostgreSQL experience",
                importance=must,
                mentions=2,
                skills=("PostgreSQL",),
            ),
            Requirement(
                text="Deploy with Docker and Kubernetes",
                importance=must,
                skills=("Docker", "Kubernetes"),
            ),
            Requirement(text="AWS cloud experience", importance=nice, skills=("AWS",)),
            Requirement(text="Kafka streaming", importance=nice, skills=("Kafka",)),
            Requirement(text="Haskell for internal tools", importance=nice, skills=("Haskell",)),
        ),
    )


def seed_profile(client: TestClient, headers: dict[str, str]) -> dict[str, list[int]]:
    """Creates the profile and confirms every proposed tag; returns created ids."""
    assert client.patch("/me", json=HEADER, headers=headers).status_code == 200
    client.post(
        "/education",
        json={
            "institution": "Test University",
            "degree": "BSc Computer Science",
            "period": "2016-2020",
        },
        headers=headers,
    )
    group_ids = [
        client.post(
            "/groups", json={"kind": k, "title": t, "org": o, "period": p}, headers=headers
        ).json()["id"]
        for k, t, o, p in GROUPS
    ]
    fact_ids = []
    for group_index, verb, what, how, tools, metric in FACTS:
        response = client.post(
            "/facts",
            json={
                "group_id": group_ids[group_index],
                "action_verb": verb,
                "what": what,
                "how": how,
                "tools": tools,
                "metric_text": metric,
            },
            headers=headers,
        )
        assert response.status_code == 201, response.text
        fact_id = response.json()["id"]
        fact_ids.append(fact_id)
        tags = client.get(f"/facts/{fact_id}/tags", headers=headers).json()
        client.post(
            f"/facts/{fact_id}/tags/confirm",
            json={"skill_ids": [t["skill_id"] for t in tags]},
            headers=headers,
        )
    for section, text in SECTION_ITEMS:
        client.post("/section-items", json={"section": section, "text": text}, headers=headers)
    for name in ("Python", "Go", "SQL"):
        client.put("/skills", json={"name": name}, headers=headers)
    return {"groups": group_ids, "facts": fact_ids}
