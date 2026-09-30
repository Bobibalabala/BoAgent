"""请求级数据库事务中间件测试。"""

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from boagent.core.http.exceptions import ConflictError
from boagent.core.http.handlers import register_exception_handlers
from boagent.core.middleware import session as session_middleware
from boagent.core.middleware.session import SessionMiddleware


class _FakeSession:
    async def close(self) -> None:
        self.closed = True

    def __init__(self) -> None:
        self.closed = False


class _FakeUnitOfWork:
    instances: list['_FakeUnitOfWork'] = []

    def __init__(self) -> None:
        self.session: _FakeSession | None = None
        self.commits = 0
        self.rollbacks = 0
        self.__class__.instances.append(self)

    async def __aenter__(self) -> '_FakeUnitOfWork':
        self.session = _FakeSession()
        return self

    async def acommit(self) -> None:
        self.commits += 1

    async def arollback(self) -> None:
        self.rollbacks += 1


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    _FakeUnitOfWork.instances = []
    monkeypatch.setattr(session_middleware, 'UnitOfWork', _FakeUnitOfWork)
    app = FastAPI()
    app.add_middleware(SessionMiddleware)
    register_exception_handlers(app)

    @app.get('/success')
    async def success() -> dict[str, str]:
        return {'status': 'ok'}

    @app.get('/conflict')
    async def conflict() -> None:
        raise ConflictError()

    @app.get('/boom')
    async def boom() -> None:
        raise RuntimeError('failure')

    return TestClient(app, raise_server_exceptions=False)


def test_success_response_commits_and_closes_uow(client: TestClient) -> None:
    response = client.get('/success')
    uow = _FakeUnitOfWork.instances[-1]

    assert response.status_code == 200
    assert uow.commits == 1
    assert uow.rollbacks == 0
    assert uow.session is not None and uow.session.closed


def test_app_error_response_rolls_back_and_closes_uow(client: TestClient) -> None:
    response = client.get('/conflict')
    uow = _FakeUnitOfWork.instances[-1]

    assert response.status_code == 409
    assert uow.commits == 0
    assert uow.rollbacks == 1
    assert uow.session is not None and uow.session.closed


def test_uncaught_exception_rolls_back_and_closes_uow(client: TestClient) -> None:
    response = client.get('/boom')
    uow = _FakeUnitOfWork.instances[-1]

    assert response.status_code == 500
    assert uow.commits == 0
    assert uow.rollbacks == 1
    assert uow.session is not None and uow.session.closed
