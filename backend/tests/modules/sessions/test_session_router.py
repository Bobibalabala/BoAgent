"""Session query and filtering route tests."""

from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from boagent.core.http.handlers import register_exception_handlers
from boagent.modules.sessions.infrastructure.orm import TurnORM
from boagent.modules.sessions.presentation.deps import get_session_service
from boagent.modules.sessions.presentation.router import _turn_response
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


def test_turn_response_projects_attachment_without_object_key() -> None:
    turn = TurnORM(
        turn_id='turn.1',
        session_id='session.1',
        agent_id='agent.1',
        agent_version_id='version.1',
        turn_index=1,
        status='completed',
        query={'blocks': [{'type': 'image', 'file_id': 'file.1'}]},
        attachments=[{
            'file_id': 'file.1',
            'filename': 'photo.png',
            'mime_type': 'image/png',
            'size': 4,
            'object_key': 'sessions/session.1/attachments/file.1',
            'block_index': 1,
        }],
        started_at=1,
        created_at=1,
    )

    response = _turn_response(turn)

    assert response['attachments'][0]['filename'] == 'photo.png'
    assert response['attachments'][0]['block_index'] == 1
    assert 'object_key' not in response['attachments'][0]


def test_turn_response_projects_generated_assets_without_object_key() -> None:
    turn = TurnORM(
        turn_id='turn.asset',
        session_id='session.1',
        agent_id='agent.1',
        agent_version_id='version.1',
        turn_index=1,
        status='completed',
        query={'blocks': [{'type': 'text', 'text': 'draw'}]},
        assets=[{
            'asset_id': 'asset.1',
            'type': 'image',
            'source': 'image_generation',
            'filename': 'generated.png',
            'mime_type': 'image/png',
            'size': 10,
            'object_key': 'boagent/images/asset.1.png',
            'owner_id': 'user.1',
            'agent_id': 'agent.1',
        }],
        started_at=1,
        created_at=1,
    )

    response = _turn_response(turn)

    assert response['assets'] == [{
        'asset_id': 'asset.1',
        'type': 'image',
        'source': 'image_generation',
        'filename': 'generated.png',
        'mime_type': 'image/png',
        'size': 10,
    }]
    assert 'object_key' not in response['assets'][0]



    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: _User()
    calls: list[str] = []

    class _Service:
        async def alist_workspace_files(self, session_id: str, *, owner_id: str):
            calls.append(f'list:{session_id}:{owner_id}')
            return [SimpleNamespace(
                path='reports/summary.md',
                name='summary.md',
                size=8,
                media_type='text/markdown',
                modified_at=10,
            )]

        async def aread_workspace_file(self, session_id: str, *, owner_id: str, relative_path: str):
            calls.append(f'read:{session_id}:{owner_id}:{relative_path}')
            file = SimpleNamespace(
                path=relative_path,
                name='summary.md',
                size=8,
                media_type='text/markdown',
                modified_at=10,
            )
            return file, b'# report'

    app.dependency_overrides[get_session_service] = lambda: _Service()

    with TestClient(app) as client:
        listing = client.get('/api/v1/sessions/session.owned/workspace/files')
        content = client.get('/api/v1/sessions/session.owned/workspace/files/content?path=reports/summary.md')

    assert listing.status_code == 200
    assert listing.json()['data']['files'][0] == {
        'path': 'reports/summary.md',
        'name': 'summary.md',
        'size': 8,
        'media_type': 'text/markdown',
        'modified_at': 10,
    }
    assert content.content == b'# report'
    assert content.headers['content-disposition'].startswith('inline; filename="summary.md";')
    assert content.headers['x-content-type-options'] == 'nosniff'
    assert calls == [
        'list:session.owned:user.owner',
        'read:session.owned:user.owner:reports/summary.md',
    ]


def test_session_workspace_content_hides_missing_files() -> None:
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: _User()

    class _Service:
        async def aread_workspace_file(self, session_id: str, *, owner_id: str, relative_path: str):
            raise FileNotFoundError('outside details must not leak')

    app.dependency_overrides[get_session_service] = lambda: _Service()

    with TestClient(app) as client:
        response = client.get('/api/v1/sessions/session.owned/workspace/files/content?path=missing.txt')

    assert response.status_code == 404
    assert response.json()['message'] == 'workspace file not found'


def test_session_detail_includes_live_agent_name() -> None:
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: _User()

    class _Service:
        async def aget_session(self, session_id: str, **kwargs):
            class _Session:
                session_id = 'session.live'
                agent_id = 'agent.test'
                title = '测试会话'
                created_at = 1
                updated_at = 1
                last_turn_at = None

            return _Session(), [], 0, '测试Agent'

    app.dependency_overrides[get_session_service] = lambda: _Service()

    with TestClient(app) as client:
        response = client.get('/api/v1/sessions/session.live')

    assert response.status_code == 200
    assert response.json()['data']['agent_name'] == '测试Agent'
