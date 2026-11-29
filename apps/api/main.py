from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from apps.api.db import make_engine, open_session
from apps.api.deps import Services
from apps.api.embeddings import EmbeddingProvider, MiniLMEmbedder
from apps.api.llm import LLMClient, OpenAIGateway
from apps.api.params_loader import load_params
from apps.api.renderer import PdfRenderer, TypstRenderer
from apps.api.routes import auth as auth_routes
from apps.api.routes import facts, jobs, profile
from apps.api.settings import Settings
from apps.api.taxonomy_sync import load_taxonomy, sync_taxonomy
from engine.errors import KnapError

STATUS_BY_CODE = {
    "UNAUTHORIZED": 401,
    "NOT_FOUND": 404,
    "CONFLICT": 409,
    "INVALID_FACT": 422,
    "ILP_INFEASIBLE": 409,
    "LLM_UNAVAILABLE": 503,
}


def create_app(
    settings: Settings | None = None,
    embedder: EmbeddingProvider | None = None,
    llm: LLMClient | None = None,
    renderer: PdfRenderer | None = None,
) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        taxonomy = load_taxonomy()
        engine = make_engine(settings.database_url)
        with open_session(engine) as session:
            sync_taxonomy(session, taxonomy)
        app.state.services = Services(
            settings=settings,
            engine=engine,
            taxonomy=taxonomy,
            params=load_params(),
            embedder=embedder or MiniLMEmbedder(settings.embedding_model),
            llm=llm or OpenAIGateway(settings),
            renderer=renderer or TypstRenderer(),
        )
        yield
        engine.dispose()

    app = FastAPI(title="KnapResume", lifespan=lifespan)

    @app.exception_handler(KnapError)
    async def knap_error(_: Request, error: KnapError) -> JSONResponse:
        status = STATUS_BY_CODE.get(error.code, 400)
        return JSONResponse({"code": error.code, "message": error.message}, status_code=status)

    app.include_router(auth_routes.router)
    app.include_router(profile.router)
    app.include_router(facts.router)
    app.include_router(jobs.router)
    return app
