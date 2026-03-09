"""Shared test fixtures for API tests."""

import os
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Set required env vars before importing app modules.
# DATABASE_URL must look like a real asyncpg URL so that app.database
# can create its engine at import time (it won't actually connect).
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-testing-only")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost:5432/test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")

from app.database import get_db_session  # noqa: E402
from app.models.base import Base  # noqa: E402
from app.redis import redis_client  # noqa: E402
from main import app  # noqa: E402

# Use in-memory SQLite for actual test queries
TEST_DATABASE_URL = "sqlite+aiosqlite://"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionFactory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


@pytest_asyncio.fixture(autouse=True)
async def setup_database():
    """Create tables before each test, drop after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with TestSessionFactory() as session:
        yield session


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """HTTP client with overridden DB dependency and mocked Redis."""

    async def override_db():
        try:
            yield db_session
            await db_session.commit()
        except Exception:
            await db_session.rollback()
            raise

    # Mock Redis so tests don't need a real Redis server
    mock_redis = AsyncMock()
    redis_client._client = mock_redis

    app.dependency_overrides[get_db_session] = override_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_tokens(client: AsyncClient) -> dict:
    """Register a test user and return tokens."""
    response = await client.post(
        "/api/auth/register",
        json={
            "merchant_name": "Test Store",
            "email": "test@example.com",
            "password": "securepassword123",
            "name": "Test User",
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest_asyncio.fixture
def auth_headers(auth_tokens: dict) -> dict:
    """Authorization headers with access token."""
    return {"Authorization": f"Bearer {auth_tokens['access_token']}"}
