from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.init_db import init_db
from app.core.redis_client import check_redis
from app.api.auth import router as auth_router
from app.api.documents import router as documents_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Plataforma RAG para perguntas sobre documentos com citações verificáveis.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
app.include_router(documents_router)


@app.get("/", tags=["Root"])
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    postgres_status = "error"
    pgvector_status = "error"
    redis_status = "error"

    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
            postgres_status = "ok"

            result = await session.execute(
                text("SELECT extname FROM pg_extension WHERE extname = 'vector'")
            )
            if result.scalar_one_or_none() == "vector":
                pgvector_status = "ok"
    except Exception as exc:
        postgres_status = f"error: {exc}"

    try:
        if await check_redis():
            redis_status = "ok"
    except Exception as exc:
        redis_status = f"error: {exc}"

    overall = (
        "ok"
        if postgres_status == "ok" and pgvector_status == "ok" and redis_status == "ok"
        else "degraded"
    )

    return {
        "status": overall,
        "services": {
            "postgres": postgres_status,
            "pgvector": pgvector_status,
            "redis": redis_status,
        },
    }