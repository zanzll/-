import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import async_sessionmaker
from starlette.concurrency import run_in_threadpool

from .auth import router as auth_router
from .chat import router as chat_router
from .config import BACKEND, database_url, jwt_secret
from .db import make_engine
from .security import passwords


log = logging.getLogger("uvicorn.error")


def create_app(url: str | None = None, key: str | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.key = key if key is not None else jwt_secret()
        app.state.dummy_password = await run_in_threadpool(passwords.hash, "not-a-user-password")
        engine = make_engine(url if url is not None else database_url())
        app.state.sessions = async_sessionmaker(engine, expire_on_commit=False)
        try:
            yield
        finally:
            await engine.dispose()

    app = FastAPI(title="ИТ-поддержка", version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.include_router(auth_router)
    app.include_router(chat_router)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        details = [{key: item[key] for key in ("loc", "msg", "type")} for item in exc.errors()]
        return JSONResponse({"detail": details}, status_code=422)

    @app.middleware("http")
    async def audit(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        start = perf_counter()
        try:
            response = await call_next(request)
        except Exception as exc:
            log.error("%s %s 500 %s", request.method, request.url.path, type(exc).__name__)
            return JSONResponse({"detail": "Ошибка сервера"}, status_code=500)
        log.info("%s %s %d %.0fms", request.method, request.url.path,
                 response.status_code, (perf_counter() - start) * 1000)
        return response

    frontend = BACKEND.parent / "frontend"
    if frontend.is_dir():
        app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
    return app


app = create_app()
