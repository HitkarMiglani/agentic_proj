import io
import json
import logging
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy import create_engine, text
from structlog.testing import capture_logs

from tests.fakes import FakeLLM
from tests.seed import HEADER, JOB_TEXT, SECTION_ITEMS, job_description, seed_profile


@pytest.fixture
def seeded(client: TestClient, alice: dict[str, str], llm: FakeLLM) -> dict[str, object]:
    llm.jd, llm.rewrites, llm.down = job_description(), {}, False
    ids = seed_profile(client, alice)
    job = client.post("/jobs", json={"raw_text": JOB_TEXT}, headers=alice)
    assert job.status_code == 201, job.text
    return {"ids": ids, "job": job.json()}


def generate(client: TestClient, headers: dict[str, str], job_id: int, **body: list[int]) -> dict:
    response = client.post(f"/jobs/{job_id}/resumes", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_job_table_has_weights_that_sum_to_one(seeded) -> None:
    requirements = seeded["job"]["parsed"]["requirements"]
    assert sum(r["weight"] for r in requirements) == pytest.approx(1.0, abs=1e-3)
    assert requirements[1]["weight"] > requirements[0]["weight"]  # repeated must-have weighs more


def test_fact_entry_to_pdf_download_without_ui(client, alice, seeded) -> None:
    resume = generate(client, alice, seeded["job"]["id"])
    pdf = client.get(f"/resumes/{resume['id']}/pdf", headers=alice)
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf"
    assert len(PdfReader(io.BytesIO(pdf.content)).pages) == 1
    snapshot = resume["snapshot"]
    assert snapshot["ats_text_recoverable"] is True
    assert 0 < resume["coverage"] <= 100
    reasons = {g["requirement"]: g["reason"] for g in snapshot["coverage"]["gaps"]}
    assert reasons["Haskell for internal tools"] == "no stored fact covers this"


def test_every_bullet_is_a_stored_fact_with_explanation_and_passing_validators(
    client, alice, seeded
) -> None:
    snapshot = generate(client, alice, seeded["job"]["id"])["snapshot"]
    stored = {f["id"]: f for f in client.get("/facts", headers=alice).json()}
    bullets = [b for g in snapshot["groups"] for b in g["bullets"]]
    assert bullets
    for bullet in bullets:
        assert bullet["id"] in stored
        assert bullet["text"] == bullet["original"]  # no LLM rewrite was offered
        assert bullet["closest_requirement"]["signal"] in {"tag", "keyword", "meaning"}
        assert all(bullet["validators"].values())
    assert any(b["covers"] for b in bullets)


def test_resume_has_at_most_four_bullets_per_group_and_six_groups(client, alice, seeded) -> None:
    snapshot = generate(client, alice, seeded["job"]["id"])["snapshot"]
    assert len(snapshot["groups"]) <= 6
    assert all(len(g["bullets"]) <= 4 for g in snapshot["groups"])


def test_valid_rewrite_is_used_and_invented_number_falls_back(
    client, alice, seeded, llm: FakeLLM
) -> None:
    facts = client.get("/facts", headers=alice).json()
    api = next(f for f in facts if "REST API" in f["what"])
    sql = next(f for f in facts if "SQL queries" in f["what"])
    llm.rewrites = {
        api["canonical_text"]: [
            "Developed a REST API for orders with request caching using Python, FastAPI, Redis. Cut p95 latency from 800ms to 320ms."
        ],
        sql["canonical_text"]: [
            "Optimized slow SQL queries using indexes using PostgreSQL, SQL. Sped up reports 9x."
        ],
    }
    snapshot = generate(client, alice, seeded["job"]["id"])["snapshot"]
    by_id = {b["id"]: b for g in snapshot["groups"] for b in g["bullets"]}
    assert by_id[api["id"]]["source"] == "rewritten"
    assert by_id[sql["id"]]["source"] == "original" and "9x" not in by_id[sql["id"]]["text"]


def test_stopped_llm_falls_back_for_every_bullet_and_run_succeeds(
    client, alice, seeded, llm: FakeLLM
) -> None:
    llm.down = True
    snapshot = generate(client, alice, seeded["job"]["id"])["snapshot"]
    bullets = [b for g in snapshot["groups"] for b in g["bullets"]]
    assert bullets and all(b["source"] == "original" for b in bullets)


def test_job_parsing_with_stopped_llm_is_a_clean_503(client, alice, llm: FakeLLM) -> None:
    llm.down = True
    response = client.post("/jobs", json={"raw_text": JOB_TEXT}, headers=alice)
    assert response.status_code == 503 and response.json()["code"] == "LLM_UNAVAILABLE"
    llm.down = False


def test_pin_and_exclude_are_honoured_on_next_generation(client, alice, seeded) -> None:
    job_id = seeded["job"]["id"]
    first = generate(client, alice, job_id)["snapshot"]
    chosen = {b["id"] for g in first["groups"] for b in g["bullets"]}
    unselected = next(f for f in seeded["ids"]["facts"] if f not in chosen)
    victim = sorted(chosen)[0]
    second = generate(client, alice, job_id, pins=[unselected], excludes=[victim])["snapshot"]
    after = {b["id"] for g in second["groups"] for b in g["bullets"]}
    assert unselected in after and victim not in after


def test_infeasible_pins_return_clear_409(client, alice, seeded) -> None:
    response = client.post(
        f"/jobs/{seeded['job']['id']}/resumes",
        json={"pins": [seeded["ids"]["facts"][0]], "excludes": [seeded["ids"]["facts"][0]]},
        headers=alice,
    )
    assert response.status_code == 409 and "pinned and excluded" in response.json()["message"]


def test_regeneration_creates_new_version_and_past_resume_is_immutable(
    client, alice, seeded
) -> None:
    job_id = seeded["job"]["id"]
    first = generate(client, alice, job_id)
    original_pdf = client.get(f"/resumes/{first['id']}/pdf", headers=alice).content
    services = client.app.state.services
    client.app.state.services = replace(
        services, params=services.params.model_copy(update={"beta": 0.9, "version": 2})
    )
    try:
        second = generate(client, alice, job_id)
        assert second["version"] == first["version"] + 1
        assert second["snapshot"]["generator"]["params_version"] == 2
        assert client.get(f"/resumes/{first['id']}/pdf", headers=alice).content == original_pdf
        assert (
            client.get(f"/resumes/{first['id']}", headers=alice).json()["snapshot"]
            == first["snapshot"]
        )
    finally:
        client.app.state.services = services


def test_other_candidate_cannot_read_resume_or_job(client, alice, bob, seeded) -> None:
    resume = generate(client, alice, seeded["job"]["id"])
    assert client.get(f"/resumes/{resume['id']}/pdf", headers=bob).status_code == 404
    assert client.get(f"/jobs/{seeded['job']['id']}", headers=bob).status_code == 404
    assert (
        client.post(f"/jobs/{seeded['job']['id']}/resumes", json={}, headers=bob).status_code == 404
    )


def test_generation_needs_facts(client, bob, llm: FakeLLM) -> None:
    llm.jd, llm.down = job_description(), False
    job = client.post("/jobs", json={"raw_text": JOB_TEXT}, headers=bob).json()
    assert client.post(f"/jobs/{job['id']}/resumes", json={}, headers=bob).status_code == 422


def test_no_seeded_pii_or_fact_text_in_logs(client, alice, seeded, caplog) -> None:
    caplog.set_level(logging.DEBUG)
    with capture_logs() as events:
        generate(client, alice, seeded["job"]["id"])
    haystack = json.dumps(events, default=str) + caplog.text
    forbidden = [
        HEADER["name"],
        HEADER["email"],
        HEADER["phone"],
        "REST API for orders",
        "ingestion",
    ]
    forbidden += [text for _, text in SECTION_ITEMS]
    assert not [s for s in forbidden if s in haystack]
    assert {e["phase"] for e in events if e["event"] == "phase"} >= {
        "score",
        "ilp",
        "rewrite",
        "fit",
    }


def test_export_then_delete_leaves_zero_rows(client, alice, seeded, database) -> None:
    generate(client, alice, seeded["job"]["id"])
    export = client.get("/me/export", headers=alice).json()
    assert len(export["facts"]) == len(seeded["ids"]["facts"]) and export["education"]
    candidate_id = client.get("/me", headers=alice).json()["id"]
    assert client.delete("/me", headers=alice).status_code == 204

    engine = create_engine(database)
    with engine.begin() as connection:
        connection.execute(
            text("SELECT set_config('app.candidate_id', :c, true)"), {"c": str(candidate_id)}
        )
        for table in (
            "education",
            "groups",
            "facts",
            "fact_skills",
            "candidate_skills",
            "section_items",
            "jobs",
            "resumes",
        ):
            assert connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one() == 0, (
                table
            )
        remaining = connection.execute(
            text("SELECT count(*) FROM candidates WHERE id=:i"), {"i": candidate_id}
        )
        assert remaining.scalar_one() == 0
    engine.dispose()
