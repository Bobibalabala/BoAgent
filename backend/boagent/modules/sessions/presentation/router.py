"""Session 查询与删除路由。"""

from urllib.parse import quote

from fastapi import APIRouter
from fastapi import Depends
from fastapi import Query
from fastapi import Request
from fastapi.responses import Response

from boagent.core.http.exceptions import BadRequestError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.http.responses import ok
from boagent.core.http.responses import page as page_response
from boagent.modules.attachments.application.service import AttachmentMetadata
from boagent.modules.sessions.application.service import SessionListItem
from boagent.modules.sessions.application.service import SessionService
from boagent.modules.sessions.application.service import SessionWorkspaceFile
from boagent.modules.sessions.infrastructure.orm import SessionORM
from boagent.modules.sessions.infrastructure.orm import TurnORM
from boagent.modules.sessions.presentation.deps import get_session_service
from boagent.modules.sessions.presentation.schemas import SessionDetailResponse
from boagent.modules.sessions.presentation.schemas import SessionResponse
from boagent.modules.sessions.presentation.schemas import TurnResponse
from boagent.modules.users.presentation.deps import get_current_user

router = APIRouter(prefix='/api/v1/sessions', tags=['sessions'])


def _session_response(
    session: SessionORM,
    *,
    agent_name: str = '已删除的 Agent',
    turn_count: int | None = None,
) -> dict[str, object]:
    return SessionResponse(
        session_id=session.session_id,
        agent_id=session.agent_id,
        agent_name=agent_name,
        title=session.title,
        turn_count=turn_count,
        created_at=session.created_at,
        updated_at=session.updated_at,
        last_turn_at=session.last_turn_at,
    ).model_dump()


def _session_list_response(item: SessionListItem) -> dict[str, object]:
    return _session_response(
        item.session,
        agent_name=item.agent_name,
        turn_count=item.turn_count,
    )


def _turn_response(turn: TurnORM) -> dict[str, object]:
    attachments = [
        {
            key: entry[key]
            for key in ('file_id', 'session_id', 'filename', 'mime_type', 'size', 'block_index')
            if key in entry
        }
        for entry in turn.attachments or []
    ]
    assets = [
        {
            key: entry[key]
            for key in ('asset_id', 'type', 'source', 'filename', 'mime_type', 'size')
            if key in entry
        }
        for entry in turn.assets or []
    ]
    return TurnResponse(
        turn_id=turn.turn_id,
        agent_id=turn.agent_id,
        agent_version_id=turn.agent_version_id,
        turn_index=turn.turn_index,
        status=turn.status,
        query=turn.query,
        attachments=attachments or None,
        assets=assets or None,
        answer=turn.answer,
        usage=turn.usage,
        error_code=turn.error_code,
        error_message=turn.error_message,
        started_at=turn.started_at,
        completed_at=turn.completed_at,
    ).model_dump()


@router.get('')
async def list_sessions(
    request: Request,
    agent_id: str | None = None,
    created_from: int | None = None,
    created_to: int | None = None,
    page: int = 1,
    page_size: int = 20,
    user=Depends(get_current_user),
    service: SessionService = Depends(get_session_service),
):
    """分页列出当前用户的 published Session。"""
    if created_from is not None and created_to is not None and created_from > created_to:
        raise BadRequestError(
            'created_from must be less than or equal to created_to',
            code=40020,
        )
    sessions, total = await service.alist_sessions(
        owner_id=user.user_id,
        agent_id=agent_id,
        created_from=created_from,
        created_to=created_to,
        page=page,
        page_size=page_size,
    )
    return page_response(
        request,
        [_session_list_response(item) for item in sessions],
        total,
    )


@router.get('/{session_id}/workspace/files')
async def list_session_workspace_files(
    request: Request,
    session_id: str,
    user=Depends(get_current_user),
    service: SessionService = Depends(get_session_service),
):
    """List files in an owned active published Session workspace."""
    files = await service.alist_workspace_files(session_id, owner_id=user.user_id)
    return ok(request, {'files': [
        {
            'path': file.path,
            'name': file.name,
            'size': file.size,
            'media_type': file.media_type,
            'modified_at': file.modified_at,
        }
        for file in files
    ]})


@router.get('/{session_id}/workspace/files/content')
async def get_session_workspace_file(
    session_id: str,
    request: Request,
    path: str = Query(min_length=1, max_length=4096),
    download: bool = False,
    user=Depends(get_current_user),
    service: SessionService = Depends(get_session_service),
) -> Response:
    """Read one file in an owned active published Session workspace."""
    try:
        metadata, content = await service.aread_workspace_file(
            session_id,
            owner_id=user.user_id,
            relative_path=path,
        )
    except FileNotFoundError as exc:
        raise NotFoundError('workspace file not found', code=40470) from exc
    except ValueError as exc:
        raise BadRequestError('workspace file exceeds size limit', code=40070) from exc
    return _workspace_content_response(metadata, content, download=download)


def _workspace_content_response(
    metadata: SessionWorkspaceFile,
    content: bytes,
    *,
    download: bool,
) -> Response:
    """Return a bounded workspace file with safe content headers."""
    inline = metadata.media_type in {
        'text/plain',
        'text/markdown',
        'text/csv',
        'image/png',
        'image/jpeg',
        'image/webp',
    }
    filename = metadata.name.replace('\\r', '').replace('\\n', '').replace('"', '') or 'download'
    fallback_name = ''.join(character if 32 <= ord(character) < 127 else '_' for character in filename)
    disposition = 'inline' if inline and not download else 'attachment'
    media_type = metadata.media_type if inline and not download else 'application/octet-stream'
    return Response(
        content=content,
        media_type=media_type,
        headers={
            'Cache-Control': 'private, no-store',
            'Content-Disposition': (
                f'{disposition}; filename="{fallback_name}"; '
                f"filename*=UTF-8''{quote(filename)}"
            ),
            'X-Content-Type-Options': 'nosniff',
        },
    )


@router.get('/{session_id}')
async def get_session(
    request: Request,
    session_id: str,
    page: int = 1,
    page_size: int = 50,
    user=Depends(get_current_user),
    service: SessionService = Depends(get_session_service),
):
    """读取当前用户 Session 及其 Turn 历史。"""
    session, turns, total, agent_name = await service.aget_session(
        session_id,
        owner_id=user.user_id,
        page=page,
        page_size=page_size,
    )
    detail = SessionDetailResponse(
        **_session_response(session, agent_name=agent_name),
        turns=[_turn_response(turn) for turn in turns],
        turn_total=total,
    )
    return ok(request, detail.model_dump())


@router.delete('/{session_id}')
async def delete_session(
    request: Request,
    session_id: str,
    user=Depends(get_current_user),
    service: SessionService = Depends(get_session_service),
):
    """软删除当前用户的 Session。"""
    await service.adelete_session(session_id, owner_id=user.user_id)
    return ok(request, {'session_id': session_id, 'deleted': True})
