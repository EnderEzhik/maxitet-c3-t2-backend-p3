import pytest

from typing import Annotated

from fastapi import Depends

from sqlmodel import delete
from sqlmodel.ext.asyncio.session import AsyncSession

from sqlalchemy import NullPool
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from httpx import ASGITransport, AsyncClient

from app.core.database import get_session
from app.core.settings import settings
from app.models.job import JobDB
from app.main import app



test_engine = create_async_engine(
    url=settings.database_url_async,
    echo=settings.DB_ECHO,
    poolclass=NullPool)

TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False
)


async def override_get_session():
    async with TestSessionLocal() as session:
        yield session


@pytest.fixture(autouse=True)
async def clean_jobs_table():
    async with TestSessionLocal() as session:
        await session.exec(delete(JobDB))
        await session.commit()


@pytest.fixture
async def async_client():
    app.dependency_overrides[get_session] = override_get_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def mock_redis(monkeypatch):
    async def fake_get(*args, **kwargs): return None
    async def fake_set(*args, **kwargs): return True
    async def fake_expire(*args, **kwargs): return True
    async def fake_delete(*args, **kwargs): return 1

    monkeypatch.setattr(job_routes.redis_client, "get", fake_get)
    monkeypatch.setattr(job_routes.redis_client, "set", fake_set)
    monkeypatch.setattr(job_routes.redis_client, "expire", fake_expire)
    monkeypatch.setattr(job_routes.redis_client, "delete", fake_delete)


@pytest.fixture
def mock_celery(monkeypatch):
    calls = []

    async def fake_apply_async(*args, **kwargs): return pass

    monkeypatch.setattr()


# TestSessionDep = Annotated[AsyncSession, Depends(override_get_session)]
