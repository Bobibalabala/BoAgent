"""CORS middleware integration tests."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from boagent.core.config import settings
from boagent.core.infra.database import DatabaseManager
from boagent.main import create_app


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    allowed_origin = 'http://localhost:7777'
    monkeypatch.setattr(settings, 'cors_origins', [allowed_origin])
    db = DatabaseManager(database_url='sqlite+aiosqlite:///:memory:')
    monkeypatch.setattr(DatabaseManager, '_instance', db)
    app = create_app()

    @asynccontextmanager
    async def test_lifespan(test_app: FastAPI):
        await db.astartup()
        try:
            yield
        finally:
            await db.ashutdown()

    app.router.lifespan_context = test_lifespan
    with TestClient(app) as test_client:
        yield test_client


def test_allowed_origin_receives_cors_header(client: TestClient) -> None:
    response = client.get('/health', headers={'Origin': 'http://localhost:7777'})

    assert response.status_code == 200
    assert response.headers['access-control-allow-origin'] == 'http://localhost:7777'


def test_preflight_allows_authorization_and_json(client: TestClient) -> None:
    response = client.options(
        '/api/v1/users/login',
        headers={
            'Origin': 'http://localhost:7777',
            'Access-Control-Request-Method': 'POST',
            'Access-Control-Request-Headers': 'authorization,content-type',
        },
    )

    assert response.status_code == 200
    assert response.headers['access-control-allow-origin'] == 'http://localhost:7777'
    assert 'POST' in response.headers['access-control-allow-methods']
    allowed_headers = response.headers['access-control-allow-headers'].lower()
    assert 'authorization' in allowed_headers
    assert 'content-type' in allowed_headers


def test_unlisted_origin_does_not_receive_allow_origin_header(client: TestClient) -> None:
    response = client.get('/health', headers={'Origin': 'http://evil.example'})

    assert response.status_code == 200
    assert 'access-control-allow-origin' not in response.headers
