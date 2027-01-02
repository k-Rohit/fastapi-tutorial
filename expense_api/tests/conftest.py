import os

os.environ["EXPENSE_DATABASE_URL"] = (
    "postgresql+asyncpg://postgres:postgres@localhost:5432/test_expenses"
)
os.environ["EXPENSE_SECRET_KEY"] = "test-secret-key-not-real"

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from expense_api.db.models import Category, Expense, User
from expense_api.db.session import get_session
from expense_api.main import app

pytest_plugins = ["anyio"]

@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"

@pytest.fixture(scope="session")
def test_engine():
    return create_async_engine(
        os.environ["EXPENSE_DATABASE_URL"],
        poolclass=NullPool,
    )

@pytest.fixture(scope="session")
async def setup_database(test_engine, anyio_backend):
    async with test_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
    await test_engine.dispose()
    
@pytest.fixture
async def session(test_engine, setup_database):
    connection = await test_engine.connect()
    transaction = await connection.begin()

    test_session = AsyncSession(
        bind=connection,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",  # turn commits into savepoints
    )
    try:
        yield test_session
    finally:
        await test_session.close()
        await transaction.rollback()
        await connection.close()


@pytest.fixture
async def client(session):
    async def override_get_session():
        yield session
    
    app.dependency_overrides[get_session] = override_get_session
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport,
                           base_url="http://test") as c:
        yield c
    
    app.dependency_overrides.clear()


DEFAULT_EMAIL = "test@example.com"
DEFAULT_PASSWORD = "test-password-123"

async def create_test_user(client, email=DEFAULT_EMAIL, password=DEFAULT_PASSWORD):
    resp = await client.post("/api/v1/users/",
                            json={"email":email,"password":password})
    assert resp.status_code == 201, resp.text
    return resp.json()

async def login_user(client, email=DEFAULT_EMAIL, password=DEFAULT_PASSWORD):
    resp = await client.post(
        "/api/v1/auth/token",
        data={"username":email, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]

def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}

