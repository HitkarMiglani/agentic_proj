import time

from fastapi.testclient import TestClient

from tests.seed import JOB_TEXT, job_description


def bearer(response) -> dict[str, str]:
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def email() -> str:
    return f"user{time.time_ns()}@example.com"


def test_signup_then_login_return_working_tokens(client: TestClient) -> None:
    address = email()
    signup = client.post("/auth/signup", json={"email": address, "password": "correct horse"})
    assert signup.status_code == 201
    me = client.get("/me", headers=bearer(signup)).json()
    assert me["email"] == address

    login = client.post("/auth/login", json={"email": address.upper(), "password": "correct horse"})
    assert login.status_code == 200
    assert client.get("/me", headers=bearer(login)).json()["id"] == me["id"]


def test_duplicate_signup_is_409(client: TestClient) -> None:
    address = email()
    body = {"email": address, "password": "correct horse"}
    assert client.post("/auth/signup", json=body).status_code == 201
    assert client.post("/auth/signup", json=body).status_code == 409


def test_wrong_password_and_unknown_email_look_the_same(client: TestClient) -> None:
    address = email()
    client.post("/auth/signup", json={"email": address, "password": "correct horse"})
    wrong = client.post("/auth/login", json={"email": address, "password": "nope nope"})
    unknown = client.post("/auth/login", json={"email": email(), "password": "nope nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_short_password_and_bad_email_are_rejected(client: TestClient) -> None:
    assert (
        client.post("/auth/signup", json={"email": email(), "password": "short"}).status_code == 422
    )
    assert (
        client.post("/auth/signup", json={"email": "nope", "password": "correct horse"}).status_code
        == 422
    )


def test_jobs_are_listed_newest_first_and_scoped(client: TestClient, alice, bob, llm) -> None:
    llm.jd, llm.down = job_description(), False
    first = client.post("/jobs", json={"raw_text": JOB_TEXT}, headers=alice).json()
    second = client.post("/jobs", json={"raw_text": JOB_TEXT}, headers=alice).json()
    listed = client.get("/jobs", headers=alice).json()
    assert [j["id"] for j in listed] == [second["id"], first["id"]]
    assert client.get("/jobs", headers=bob).json() == []
    assert client.get(f"/jobs/{first['id']}/resumes", headers=alice).json() == []
    assert client.get(f"/jobs/{first['id']}/resumes", headers=bob).status_code == 404
