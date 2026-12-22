from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.routers import analytics, ask, employees, reference

FRONTEND_BUILD = Path(__file__).resolve().parent.parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(engine)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="ACME Salary Management", lifespan=lifespan)
    for module in (employees, analytics, ask, reference):
        app.include_router(module.router, prefix="/api")
    if FRONTEND_BUILD.is_dir():
        app.mount("/", StaticFiles(directory=FRONTEND_BUILD, html=True))
    return app


app = create_app()
