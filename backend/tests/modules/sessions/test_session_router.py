"""Session 查询与筛选路由测试。"""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from boagent.core.http.handlers import register_exception_handlers
from boagent.modules.sessions.presentation.deps import get_session_service
from boagent.modules.sessions.presentation.router import router
from boagent.modules.users.presentation.deps import get_current_user


class _User:
    user_id = 'user.owner'


def test_reversed_creation_range_returns_stable_client_error() -> None:
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: _User()
    app.dependency_overrides[get_session_service] = lambda: None

    with TestClient(app) as client:
        response = client.get('/api/v1/sessions?created_from=200&created_to=100')

    assert response.status_code == 400
    assert response.json()['code'] == 40020
