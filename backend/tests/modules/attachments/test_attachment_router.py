"""Attachment content route tests."""

from types import SimpleNamespace

import pytest
from fastapi import Request

from boagent.modules.attachments.presentation import router as attachment_router


class _AgentService:
    async def aget(self, *_args, **_kwargs) -> None:
        return None


def _request() -> Request:
    request = Request({'type': 'http', 'method': 'GET', 'path': '/'})
    request.state.uow = SimpleNamespace(session=object())
    return request


@pytest.mark.asyncio
async def test_attachment_content_route_streams_owned_published_image(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, str]] = []

    async def validate_owned_session(*_args, **kwargs) -> None:
        calls.append(('session', kwargs['session_id']))

    class _AttachmentService:
        async def aget_content(self, file_id: str, **kwargs):
            calls.append(('attachment', file_id))
            assert kwargs == {
                'owner_id': 'user.1',
                'agent_id': 'agent.1',
                'session_id': 'session.1',
            }
            return SimpleNamespace(mime_type='image/png'), b'png-bytes'

    monkeypatch.setattr(
        attachment_router.PublicSessionsCapability,
        'validate_owned_session',
        validate_owned_session,
    )

    response = await attachment_router.get_attachment_content(
        agent_id='agent.1',
        session_id='session.1',
        file_id='file.1',
        request=_request(),
        mode='published',
        user=SimpleNamespace(user_id='user.1', role='user'),
        agents=_AgentService(),
        service=_AttachmentService(),
    )

    assert response.status_code == 200
    assert response.body == b'png-bytes'
    assert response.media_type == 'image/png'
    assert response.headers['content-disposition'] == 'inline'
    assert calls == [('session', 'session.1'), ('attachment', 'file.1')]


@pytest.mark.asyncio
async def test_attachment_content_route_validates_owned_debug_session(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    async def get_owned_session(*_args, **kwargs):
        calls.append(f"{kwargs['owner_id']}:{kwargs['agent_id']}:{_args[1]}")
        return SimpleNamespace(session_id='debug.1')

    class _AttachmentService:
        async def aget_content(self, file_id: str, **kwargs):
            assert file_id == 'file.1'
            assert kwargs['owner_id'] == 'user.1'
            assert kwargs['agent_id'] == 'agent.1'
            assert kwargs['session_id'] == 'debug.1'
            return SimpleNamespace(mime_type='image/jpeg'), b'jpeg-bytes'

    monkeypatch.setattr(
        attachment_router.PublicDebugSessionsCapability,
        'get_owned_session',
        get_owned_session,
    )

    response = await attachment_router.get_attachment_content(
        agent_id='agent.1',
        session_id='debug.1',
        file_id='file.1',
        request=_request(),
        mode='debug',
        user=SimpleNamespace(user_id='user.1', role='user'),
        agents=_AgentService(),
        service=_AttachmentService(),
    )

    assert response.status_code == 200
    assert response.body == b'jpeg-bytes'
    assert response.media_type == 'image/jpeg'
    assert calls == ['user.1:agent.1:debug.1']


@pytest.mark.asyncio
async def test_generated_asset_content_route_streams_owned_image(monkeypatch: pytest.MonkeyPatch) -> None:
    async def get_generated_asset(*_args, **kwargs):
        assert kwargs == {
            'session_id': 'session.1',
            'owner_id': 'user.1',
            'agent_id': 'agent.1',
            'asset_id': 'asset.1',
        }
        return {'object_key': 'boagent/images/asset.1.png', 'mime_type': 'image/png'}

    class _AttachmentService:
        async def aget_private_object(self, object_key: str) -> bytes:
            assert object_key == 'boagent/images/asset.1.png'
            return b'generated-png'

    monkeypatch.setattr(
        attachment_router.PublicSessionsCapability,
        'get_generated_asset',
        get_generated_asset,
    )

    response = await attachment_router.get_generated_asset_content(
        agent_id='agent.1',
        session_id='session.1',
        asset_id='asset.1',
        request=_request(),
        mode='published',
        user=SimpleNamespace(user_id='user.1', role='user'),
        agents=_AgentService(),
        service=_AttachmentService(),
    )

    assert response.status_code == 200
    assert response.body == b'generated-png'
    assert response.media_type == 'image/png'


@pytest.mark.asyncio
async def test_generated_asset_content_route_hides_unknown_asset(monkeypatch: pytest.MonkeyPatch) -> None:
    async def get_generated_asset(*_args, **_kwargs):
        raise Exception('asset not found')

    monkeypatch.setattr(
        attachment_router.PublicSessionsCapability,
        'get_generated_asset',
        get_generated_asset,
    )

    with pytest.raises(Exception, match='asset not found'):
        await attachment_router.get_generated_asset_content(
            agent_id='agent.1',
            session_id='session.1',
            asset_id='asset.unknown',
            request=_request(),
            mode='published',
            user=SimpleNamespace(user_id='user.1', role='user'),
            agents=_AgentService(),
            service=SimpleNamespace(),
        )
@pytest.mark.asyncio
@pytest.mark.parametrize('mode', ['invalid', 'asset'])
async def test_attachment_content_route_rejects_unsupported_mode(
    mode: str,
) -> None:
    class _AttachmentService:
        async def aget_content(self, *_args, **_kwargs):
            raise AssertionError('storage must not be accessed')

    with pytest.raises(Exception, match='unsupported attachment session mode'):
        await attachment_router.get_attachment_content(
            agent_id='agent.1',
            session_id='session.1',
            file_id='file.1',
            request=_request(),
            mode=mode,
            user=SimpleNamespace(user_id='user.1', role='user'),
            agents=_AgentService(),
            service=_AttachmentService(),
        )


def test_attachment_content_route_is_registered() -> None:
    paths = {route.path for route in attachment_router.router.routes}

    assert '/api/v1/agents/{agent_id}/sessions/{session_id}/attachments/{file_id}/content' in paths
