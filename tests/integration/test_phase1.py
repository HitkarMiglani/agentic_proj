import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from tests.integration.conftest import migrate, token_for


def make_group(client: TestClient, headers: dict[str, str], title: str = "Payments API") -> int:
    response = client.post("/groups", json={"kind": "project", "title": title}, headers=headers)
    assert response.status_code == 201
    return int(response.json()["id"])


def fact_payload(group_id: int, **over: object) -> dict[str, object]:
    base: dict[str, object] = {
        "group_id": group_id,
        "action_verb": "built",
        "what": "an ingestion API",
        "how": "with caching",
        "tools": ["FastAPI", "Redis"],
        "metric_text": "Cut p95 latency 40%.",
    }
    base.update(over)
    return base


def test_schema_upgrades_and_downgrades(server, admin_url: str) -> None:
    scratch = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with scratch.connect() as connection:
        connection.execute(text("CREATE DATABASE migration_check"))
    url = admin_url.rsplit("/", 1)[0] + "/migration_check"
    migrate(url, "head")
    assert {"facts", "groups", "resumes", "skill_aliases"} <= _tables(url)
    migrate(url, "base")
    assert "facts" not in _tables(url)
    scratch.dispose()


def _tables(url: str) -> set[str]:
    engine = create_engine(url)
    with engine.connect() as connection:
        rows = connection.execute(text("SELECT tablename FROM pg_tables WHERE schemaname='public'"))
        names = {r[0] for r in rows}
    engine.dispose()
    return names


def test_taxonomy_sync_is_idempotent_and_resolves_alias(client: TestClient, database: str) -> None:
    from apps.api.db import make_engine, open_session
    from apps.api.taxonomy_sync import load_taxonomy, sync_taxonomy

    engine = make_engine(database)

    def snapshot() -> list[tuple[object, ...]]:
        with engine.connect() as connection:
            skills = connection.execute(text("SELECT slug, name FROM skills ORDER BY slug")).all()
            aliases = connection.execute(
                text("SELECT alias, skill_id FROM skill_aliases ORDER BY alias")
            ).all()
        return [tuple(r) for r in skills + aliases]

    before = snapshot()
    with open_session(engine) as session:
        sync_taxonomy(session, load_taxonomy())
        sync_taxonomy(session, load_taxonomy())
    assert snapshot() == before
    with engine.connect() as connection:
        name = connection.execute(
            text(
                "SELECT s.name FROM skill_aliases a JOIN skills s ON s.id=a.skill_id WHERE alias='k8s'"
            )
        ).scalar_one()
    assert name == "Kubernetes"
    engine.dispose()


def test_no_token_is_401_and_valid_token_creates_own_record(client: TestClient, alice) -> None:
    assert client.get("/me").status_code == 401
    assert client.get("/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    first = client.get("/me", headers=alice)
    assert first.status_code == 200
    assert client.get("/me", headers=alice).json()["id"] == first.json()["id"]


def test_expired_token_is_rejected(client: TestClient) -> None:
    assert client.get("/me", headers=token_for("old", expires_in=-10)).status_code == 401


def test_candidate_cannot_read_anothers_facts(client: TestClient, alice, bob) -> None:
    group = make_group(client, alice)
    fact = client.post("/facts", json=fact_payload(group), headers=alice).json()
    assert client.get(f"/facts/{fact['id']}", headers=alice).status_code == 200
    assert client.get(f"/facts/{fact['id']}", headers=bob).status_code == 404
    assert client.get("/facts", headers=bob).json() == []
    assert client.delete(f"/facts/{fact['id']}", headers=bob).status_code == 404
    assert client.post("/facts", json=fact_payload(group), headers=bob).status_code == 404


def test_row_level_security_hides_rows_even_without_repository_filter(
    client: TestClient, alice, bob, database: str
) -> None:
    group = make_group(client, alice)
    client.post("/facts", json=fact_payload(group), headers=alice)
    bob_id = client.get("/me", headers=bob).json()["id"]
    alice_id = client.get("/me", headers=alice).json()["id"]
    engine = create_engine(database)
    with engine.begin() as connection:
        connection.execute(
            text("SELECT set_config('app.candidate_id', :c, true)"), {"c": str(bob_id)}
        )
        assert connection.execute(text("SELECT count(*) FROM facts")).scalar_one() == 0
    with engine.begin() as connection:
        connection.execute(
            text("SELECT set_config('app.candidate_id', :c, true)"), {"c": str(alice_id)}
        )
        assert connection.execute(text("SELECT count(*) FROM facts")).scalar_one() >= 1
    with engine.begin() as connection:
        assert connection.execute(text("SELECT count(*) FROM facts")).scalar_one() == 0
    engine.dispose()


def test_fact_without_approved_verb_is_422_and_stores_nothing(client: TestClient, alice) -> None:
    group = make_group(client, alice)
    response = client.post(
        "/facts", json=fact_payload(group, action_verb="responsible for"), headers=alice
    )
    assert response.status_code == 422
    assert client.get("/facts", headers=alice).json() == []


def test_fact_missing_required_field_is_422(client: TestClient, alice) -> None:
    group = make_group(client, alice)
    payload = fact_payload(group)
    del payload["what"]
    assert client.post("/facts", json=payload, headers=alice).status_code == 422


def test_deleting_group_deletes_its_facts(client: TestClient, alice) -> None:
    group = make_group(client, alice)
    client.post("/facts", json=fact_payload(group), headers=alice)
    assert client.delete(f"/groups/{group}", headers=alice).status_code == 204
    assert client.get("/facts", headers=alice).json() == []


def test_saved_fact_has_384d_vector(client: TestClient, alice, database: str) -> None:
    group = make_group(client, alice)
    fact = client.post("/facts", json=fact_payload(group), headers=alice).json()
    assert fact["indexed"] is True
    engine = create_engine(database)
    with engine.begin() as connection:
        connection.execute(
            text("SELECT set_config('app.candidate_id', :c, true)"),
            {"c": str(client.get("/me", headers=alice).json()["id"])},
        )
        dims = connection.execute(
            text("SELECT vector_dims(embedding) FROM facts WHERE id=:i"), {"i": fact["id"]}
        ).scalar_one()
    engine.dispose()
    assert dims == 384


def test_embedder_failure_saves_fact_unindexed(client: TestClient, alice, broken_embedder) -> None:
    group = make_group(client, alice)
    response = client.post("/facts", json=fact_payload(group), headers=alice)
    assert response.status_code == 201
    assert response.json()["indexed"] is False


def test_typo_tool_is_proposed_and_unconfirmed_tag_is_not_trusted(
    client: TestClient, alice
) -> None:
    group = make_group(client, alice)
    fact = client.post(
        "/facts",
        json=fact_payload(group, tools=["Kubernets", "k8s"], what="a deploy tool"),
        headers=alice,
    ).json()
    tags = client.get(f"/facts/{fact['id']}/tags", headers=alice).json()
    assert [(t["name"], t["confirmed"]) for t in tags] == [("Kubernetes", False)]

    confirmed = client.post(
        f"/facts/{fact['id']}/tags/confirm",
        json={"skill_ids": [tags[0]["skill_id"]]},
        headers=alice,
    ).json()
    assert confirmed[0]["confirmed"] is True
    rejected = client.post(
        f"/facts/{fact['id']}/tags/confirm", json={"skill_ids": [999999]}, headers=alice
    )
    assert rejected.status_code == 422


def test_skills_endpoint_resolves_alias_and_rejects_unknown(client: TestClient, alice) -> None:
    assert client.put("/skills", json={"name": "golang"}, headers=alice).json()["name"] == "Go"
    assert client.put("/skills", json={"name": "cobol-9000"}, headers=alice).status_code == 422
    assert [s["name"] for s in client.get("/skills", headers=alice).json()] == ["Go"]


def test_education_and_section_items_crud(client: TestClient, alice) -> None:
    edu = client.post(
        "/education", json={"institution": "Test University", "degree": "BSc"}, headers=alice
    ).json()
    assert (
        client.put(
            f"/education/{edu['id']}",
            json={"institution": "Test University", "degree": "MSc"},
            headers=alice,
        ).json()["degree"]
        == "MSc"
    )
    item = client.post(
        "/section-items",
        json={"section": "certificate", "text": "AWS Certified Developer"},
        headers=alice,
    ).json()
    assert item["indexed"] is True
    assert client.delete(f"/section-items/{item['id']}", headers=alice).status_code == 204
    assert client.delete(f"/education/{edu['id']}", headers=alice).status_code == 204


@pytest.mark.parametrize("path", ["/groups", "/facts", "/education", "/section-items", "/skills"])
def test_every_collection_requires_auth(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 401
