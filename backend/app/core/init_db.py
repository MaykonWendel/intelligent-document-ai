from sqlalchemy import text

from app.core.database import Base, engine
from app import models  # noqa: F401 - garante que todos os modelos sejam registrados


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS pgcrypto"))
        await conn.run_sync(Base.metadata.create_all)