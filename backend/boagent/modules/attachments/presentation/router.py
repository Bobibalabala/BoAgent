"""Attachment upload and authorized content routes."""

from fastapi import APIRouter
from fastapi import Depends
from fastapi import File
from fastapi import Form
from fastapi import Request
from fastapi import UploadFile
from fastapi.responses import Response

from boagent.core.http.exceptions import BadRequestError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.http.responses import ok
from boagent.core.infra.cache import RedisClient
from boagent.modules.agents.application.service import AgentService
from boagent.modules.agents.presentation.deps import get_agent_service
from boagent.modules.attachments.application.service import AttachmentService
from boagent.modules.attachments.domain.models import AttachmentStorageMode
from boagent.modules.attachments.presentation.deps import get_attachment_service
from boagent.modules.attachments.presentation.schemas import AttachmentResponse
from boagent.modules.shared import PublicAttachmentsCapability
from boagent.modules.shared import PublicDebugSessionsCapability
from boagent.modules.sessions.public import PublicSessionsCapability
from boagent.modules.users.presentation.deps import get_current_user

router = APIRouter(prefix='/api/v1/agents/{agent_id}/sessions', tags=['attachments'])


@router.post('/attachments')
async def upload_attachment(
    agent_id: str,
    request: Request,
    file: UploadFile = File(...),
    session_id: str | None = Form(default=None),
    mode: str = Form(default='published'),
    user=Depends(get_current_user),
    agents: AgentService = Depends(get_agent_service),
    service: AttachmentService = Depends(get_attachment_service),
):
    """Upload one attachment for an owned Agent Session."""
    await agents.aget(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    if mode == 'debug':
        debug_session = await PublicDebugSessionsCapability.get_owned_session(
            RedisClient(),
            session_id,
            owner_id=user.user_id,
            agent_id=agent_id,
        )
        session_id = debug_session.session_id
    elif mode == 'published':
        uow = request.state.uow
        if session_id is None:
            session_id = await PublicSessionsCapability.create_session_for_attachments(
                uow.session,
                owner_id=user.user_id,
                agent_id=agent_id,
            )
        else:
            await PublicSessionsCapability.validate_owned_session(
                uow.session,
                owner_id=user.user_id,
                agent_id=agent_id,
                session_id=session_id,
            )
    else:
        raise BadRequestError('unsupported attachment session mode', code=40065)
    content = await file.read(10 * 1024 * 1024 + 1)
    metadata = await service.aupload(
        owner_id=user.user_id,
        agent_id=agent_id,
        session_id=session_id,
        filename=file.filename or 'attachment',
        content=content,
        ttl_seconds=24 * 60 * 60,
        mode=(
            AttachmentStorageMode.DEBUG
            if mode == 'debug'
            else AttachmentStorageMode.PUBLISHED
        ),
    )
    if mode == 'debug':
        await PublicDebugSessionsCapability.record_pending_attachment(
            RedisClient(),
            session_id,
            owner_id=user.user_id,
            agent_id=agent_id,
            attachment=metadata.turn_dict(block_index=0),
        )
    return ok(request, AttachmentResponse(
        file_id=metadata.file_id,
        session_id=session_id,
        filename=metadata.filename,
        mime_type=metadata.mime_type,
        size=metadata.size,
    ).model_dump())


@router.get('/{session_id}/assets/{asset_id}/content')
async def get_generated_asset_content(
    agent_id: str,
    session_id: str,
    asset_id: str,
    request: Request,
    mode: str = 'published',
    user=Depends(get_current_user),
    agents: AgentService = Depends(get_agent_service),
    service: AttachmentService = Depends(get_attachment_service),
) -> Response:
    """Stream a generated image after resolving it through Turn assets."""
    await agents.aget(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    if mode == 'debug':
        await PublicDebugSessionsCapability.get_owned_session(
            RedisClient(),
            session_id,
            owner_id=user.user_id,
            agent_id=agent_id,
        )
        asset = await PublicDebugSessionsCapability.get_generated_asset(
            RedisClient(),
            session_id,
            owner_id=user.user_id,
            agent_id=agent_id,
            asset_id=asset_id,
        )
    elif mode == 'published':
        asset = await PublicSessionsCapability.get_generated_asset(
            request.state.uow.session,
            session_id=session_id,
            owner_id=user.user_id,
            agent_id=agent_id,
            asset_id=asset_id,
        )
    else:
        raise BadRequestError('unsupported asset session mode', code=40065)
    content = await service.aget_private_object(str(asset['object_key']))
    mime_type = str(asset.get('mime_type', ''))
    if mime_type not in {'image/png', 'image/jpeg', 'image/webp'}:
        raise NotFoundError('asset not found', code=40460)
    return Response(
        content=content,
        media_type=mime_type,
        headers={
            'Cache-Control': 'private, max-age=60',
            'X-Content-Type-Options': 'nosniff',
            'Content-Disposition': 'inline',
        },
    )



@router.get('/{session_id}/attachments/{file_id}/content')
async def get_attachment_content(
    agent_id: str,
    session_id: str,
    file_id: str,
    request: Request,
    mode: str = 'published',
    user=Depends(get_current_user),
    agents: AgentService = Depends(get_agent_service),
    service: AttachmentService = Depends(get_attachment_service),
) -> Response:
    """Stream attachment content after owner and session checks."""
    await agents.aget(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    if mode == 'debug':
        await PublicDebugSessionsCapability.get_owned_session(
            RedisClient(),
            session_id,
            owner_id=user.user_id,
            agent_id=agent_id,
        )
    elif mode == 'published':
        await PublicSessionsCapability.validate_owned_session(
            request.state.uow.session,
            owner_id=user.user_id,
            agent_id=agent_id,
            session_id=session_id,
        )
    else:
        raise BadRequestError('unsupported attachment session mode', code=40065)
    try:
        metadata, content = await service.aget_content(
            file_id,
            owner_id=user.user_id,
            agent_id=agent_id,
            session_id=session_id,
        )
        mime_type = metadata.mime_type
    except NotFoundError:
        if mode != 'published':
            raise
        snapshots = await PublicSessionsCapability.get_attachment_snapshots(
            request.state.uow.session,
            session_id=session_id,
            owner_id=user.user_id,
            file_ids=[file_id],
        )
        snapshot = snapshots[file_id]
        content = await service.aget_formal_snapshot_content(
            snapshot,
            owner_id=user.user_id,
            agent_id=agent_id,
            session_id=session_id,
        )
        mime_type = str(snapshot['mime_type'])
    if mime_type not in {'image/png', 'image/jpeg', 'image/webp'}:
        raise NotFoundError('attachment not found', code=40460)
    return Response(
        content=content,
        media_type=mime_type,
        headers={
            'Cache-Control': 'private, max-age=60',
            'X-Content-Type-Options': 'nosniff',
            'Content-Disposition': 'inline',
        },
    )
