"""Точка входа ServiceDesk Core: сборка роутеров и зависимостей."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.database import Base, engine
from app.core.event_bus import register_default_handlers
from app.modules.notifications.router import router as notifications_router
from app.modules.sla.router import router as sla_router
from app.modules.tickets.router import router as tickets_router
from app.modules.users.router import auth_router, users_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("servicedesk")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Создание таблиц (для разработки; в проде — миграции Alembic)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    register_default_handlers()
    logger.info("ServiceDesk Core запущен")
    yield
    await engine.dispose()


app = FastAPI(
    title="ServiceDesk Core",
    version="1.0.0",
    description="Модульная система управления заявками ИТ-поддержки (модульный монолит)",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(tickets_router)
app.include_router(sla_router)
app.include_router(notifications_router)


# ---------- Единая обработка ошибок ----------


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Ошибка валидации входных данных",
            "errors": jsonable_encoder(exc.errors()),
        },
    )


@app.get("/health", tags=["System"])
async def health() -> dict:
    return {"status": "ok"}
