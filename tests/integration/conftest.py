import time
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import jwt
import pgserver
import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from alembic import command
from apps.api.embeddings import MiniLMEmbedder
from apps.api.main import create_app
from apps.api.renderer import TypstRenderer
from apps.api.settings import Settings
from tests.fakes import FakeLLM

ROOT = Path(__file__).resolve().parents[2]
SECRET = "test-secret-with-at-least-32-bytes!!"
APP_PASSWORD = "app_pw"


@pytest.fixture(scope="session")
def server(tmp_path_factory: pytest.TempPathFactory) -> Iterator[pgserver.PostgresServer]:
    instance = pgserver.get_server(tmp_path_factory.mktemp("pgdata"))
    yield instance
    instance.cleanup()


@pytest.fixture(scope="session")
def admin_url(server: pgserver.PostgresServer) -> str:
    return server.get_uri().replace("postgresql://", "postgresql+psycopg://", 1)


@pytest.fixture(scope="session")
def app_url(admin_url: str) -> str:
    # Row-level security does not apply to superusers, so the API runs as a plain role.
    return admin_url.replace("postgres:@", f"knap_app:{APP_PASSWORD}@", 1)


def migrate(admin_url: str, revision: str) -> None:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "alembic"))
    config.set_main_option("sqlalchemy.url", admin_url)
    command.upgrade(config, revision) if revision == "head" else command.downgrade(config, revision)


@pytest.fixture(scope="session")
def database(admin_url: str, app_url: str) -> str:
    admin = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(
            text(f"CREATE ROLE knap_app LOGIN PASSWORD '{APP_PASSWORD}' NOSUPERUSER NOBYPASSRLS")
        )
    migrate(admin_url, "head")
    with admin.connect() as connection:
        connection.execute(text("GRANT ALL ON ALL TABLES IN SCHEMA public TO knap_app"))
        connection.execute(text("GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO knap_app"))
    admin.dispose()
    return app_url


@pytest.fixture(scope="session")
def embedder() -> MiniLMEmbedder:
    return MiniLMEmbedder("sentence-transformers/all-MiniLM-L6-v2")


@pytest.fixture(scope="session")
def llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture(scope="session")
def client(database: str, embedder: MiniLMEmbedder, llm: FakeLLM) -> Iterator[TestClient]:
    settings = Settings(database_url=database, jwt_secret=SECRET)
    app = create_app(settings, embedder=embedder, llm=llm, renderer=TypstRenderer())
    with TestClient(app) as test_client:
        yield test_client


def token_for(subject: str, expires_in: int = 3600) -> dict[str, str]:
    claims = {"sub": subject, "exp": int(time.time()) + expires_in}
    return {"Authorization": f"Bearer {jwt.encode(claims, SECRET, algorithm='HS256')}"}


@pytest.fixture
def alice(client: TestClient) -> dict[str, str]:
    return token_for(f"alice-{time.time_ns()}")


@pytest.fixture
def bob(client: TestClient) -> dict[str, str]:
    return token_for(f"bob-{time.time_ns()}")


@pytest.fixture
def broken_embedder(client: TestClient) -> Iterator[None]:
    class Failing:
        def embed(self, texts: object) -> None:
            raise RuntimeError("embedder down")

    original = client.app.state.services  # type: ignore[attr-defined]
    client.app.state.services = replace(original, embedder=Failing())  # type: ignore[attr-defined]
    yield
    client.app.state.services = original  # type: ignore[attr-defined]
