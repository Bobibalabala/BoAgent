"""请求级数据库事务中间件测试。"""

from collections.abc import Awaitable
from collections.abc import Callable

from fastapi import FastAPI
from fastapi import Request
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


def test_registered_commit_callback_observes_commit_failure(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    class CallbackUnitOfWork(_FakeUnitOfWork):
        callbacks: list[Callable[[bool], Awaitable[None]]] = []

        def __init__(self) -> None:
            super().__init__()
            self.outcomes: list[bool] = []

        @property
        def has_commit_callbacks(self) -> bool:
            return bool(self.callbacks)

        def aon_commit(self, callback: Callable[[bool], Awaitable[None]]) -> None:
            self.callbacks.append(callback)

        async def _notify_commit_outcome(self, committed: bool) -> None:
            self.outcomes.append(committed)
            for callback in self.callbacks:
                await callback(committed)

        async def acommit(self) -> None:
            self.commits += 1
            raise RuntimeError('database unavailable')

    CallbackUnitOfWork.callbacks = []
    monkeypatch.setattr(session_middleware, 'UnitOfWork', CallbackUnitOfWork)
    app = FastAPI()
    app.add_middleware(SessionMiddleware)
    register_exception_handlers(app)

    @app.get('/stream')
    async def stream(request: Request) -> dict[str, str]:
        uow = request.state.uow
        async def record_outcome(committed: bool) -> None:
            app.state.outcomes.append(committed)
        uow.aon_commit(record_outcome)
        return {'status': 'ok'}

    app.state.outcomes = []
    response = TestClient(app, raise_server_exceptions=False).get('/stream')

    assert response.status_code == 200
    assert app.state.outcomes == [False]
    assert 'request database commit failed' in caplog.text
    uow = CallbackUnitOfWork.instances[-1]
    assert uow.rollbacks == 1
    assert uow.session is not None and uow.session.closed


def test_uncaught_exception_rolls_back_and_closes_uow(client: TestClient) -> None:
    response = client.get('/boom')
    uow = _FakeUnitOfWork.instances[-1]

    assert response.status_code == 500
    assert uow.commits == 0
    assert uow.rollbacks == 1
    assert uow.session is not None and uow.session.closed
