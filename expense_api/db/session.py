from sqlalchemy.ext.asyncio import create_async_engine
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from expense_api.core.config import get_settings
from expense_api.db.models import Category, Expense, User  # noqa: F401

engine = create_async_engine(get_settings().database_url)

async def get_session():
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session

async def create_db_and_tables():
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    

