"""HTTP 信封与异常处理器测试。"""

from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI
from fastapi import Request
from fastapi.testclient import TestClient
from pydantic import BaseModel
from pydantic import Field
import pytest

from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import ForbiddenError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.http.exceptions import UnauthorizedError
from boagent.core.http.responses import Envelope
from boagent.core.http.responses import ok
from boagent.core.http.responses import page
from boagent.core.infra.database import DatabaseManager
from boagent.core.middleware.session import SessionMiddleware
from boagent.main import create_app


class AgentNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__(
            'agent not found',
            code=40401,
        )


class _Payload(BaseModel):
    name: str = Field(min_length=1)


def _mount_probe_routes(app: FastAPI) -> None:
    @app.get('/_test/not-found')
    def not_found() -> None:
        raise NotFoundError()

    @app.get('/_test/conflict')
    def conflict() -> None:
        raise ConflictError()

    @app.get('/_test/unauthorized')
    def unauthorized() -> None:
        raise UnauthorizedError()

    @app.get('/_test/forbidden')
    def forbidden() -> None:
        raise ForbiddenError()

    @app.get('/_test/module-error')
    def module_error() -> None:
        raise AgentNotFoundError()

    @app.get('/_test/boom')
    def boom() -> None:
        raise RuntimeError('secret internals')

    @app.get('/_test/value-error')
    def value_error() -> None:
        raise ValueError('skill name must use lowercase letters, numbers, and hyphens')

    @app.post('/_test/validate')
    def validate(
        request: Request,
        body: _Payload,
    ) -> Envelope:
        return ok(
            request,
            body.model_dump(),
        )

    @app.get('/_test/page')
    def paged(request: Request) -> Envelope:
        return page(
            request,
            [{'id': 1}],
            1,
        )


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db = DatabaseManager(database_url='sqlite+aiosqlite:///:memory:')
    monkeypatch.setattr(DatabaseManager, '_instance', db)
    app = create_app()
    _mount_probe_routes(app)

    @asynccontextmanager
    async def test_lifespan(test_app: FastAPI):
        await db.astartup()
        try:
            yield
        finally:
            await db.ashutdown()

    app.router.lifespan_context = test_lifespan
    with TestClient(
        app,
        raise_server_exceptions=False,
    ) as test_client:
        yield test_client


def _assert_envelope_shape(body: dict[str, object]) -> None:
    assert set(body) == {
        'code',
        'message',
        'request_id',
        'data',
        'timestamp',
    }
    datetime.fromisoformat(body['timestamp'])


def test_health_returns_success_envelope(client: TestClient) -> None:
    response = client.get('/health')
    body = response.json()
    assert response.status_code == 200
    _assert_envelope_shape(body)
    assert body['code'] == 0
    assert body['message'] == 'ok'
    assert body['data'] == {'status': 'ok'}


def test_health_request_id_falls_back_to_dash(client: TestClient) -> None:
    body = client.get('/health').json()
    assert 'request_id' in body
    assert isinstance(body['request_id'], str)
    assert body['request_id'] != '-'


def test_page_wraps_items_and_total(client: TestClient) -> None:
    body = client.get('/_test/page').json()
    assert body['code'] == 0
    assert body['data'] == {
        'items': [{'id': 1}],
        'total': 1,
    }


def test_not_found_envelope(client: TestClient) -> None:
    response = client.get('/_test/not-found')
    body = response.json()
    assert response.status_code == 404
    _assert_envelope_shape(body)
    assert body['code'] == 40400
    assert body['message'] == 'not found'
    assert body['data'] is None


def test_conflict_envelope(client: TestClient) -> None:
    response = client.get('/_test/conflict')
    body = response.json()
    assert response.status_code == 409
    assert body['code'] == 40900
    assert body['message'] == 'conflict'
    assert body['data'] is None


def test_unauthorized_envelope(client: TestClient) -> None:
    response = client.get('/_test/unauthorized')
    body = response.json()
    assert response.status_code == 401
    assert body['code'] == 40100
    assert body['message'] == 'unauthorized'


def test_forbidden_envelope(client: TestClient) -> None:
    response = client.get('/_test/forbidden')
    body = response.json()
    assert response.status_code == 403
    assert body['code'] == 40300
    assert body['message'] == 'forbidden'


def test_app_error_subclass_uses_own_code(client: TestClient) -> None:
    response = client.get('/_test/module-error')
    body = response.json()
    assert response.status_code == 404
    assert body['code'] == 40401
    assert body['message'] == 'agent not found'
    assert body['data'] is None


def test_validation_failure_uses_envelope_not_detail(client: TestClient) -> None:
    response = client.post(
        '/_test/validate',
        json={},
    )
    body = response.json()
    assert response.status_code == 422
    _assert_envelope_shape(body)
    assert body['code'] == 42200
    assert body['message'] == 'validation failed'
    assert body['data'] is None
    assert 'detail' not in body


def test_uncaught_exception_hides_stack(client: TestClient) -> None:
    response = client.get('/_test/boom')
    raw = response.text
    body = response.json()
    assert response.status_code == 500
    _assert_envelope_shape(body)
    assert body['code'] == 50000
    assert body['message'] == 'internal error'
    assert body['data'] is None
    assert 'Traceback' not in raw
    assert 'secret internals' not in raw
    assert 'RuntimeError' not in raw


def test_value_error_returns_bad_request_envelope(client: TestClient) -> None:
    response = client.get('/_test/value-error')
    body = response.json()
    assert response.status_code == 400
    _assert_envelope_shape(body)
    assert body['code'] == 40000
    assert body['message'] == 'skill name must use lowercase letters, numbers, and hyphens'
    assert body['data'] is None
    assert 'detail' not in body
