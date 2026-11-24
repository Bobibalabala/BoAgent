"""Public Redis-backed execution capability for isolated debug sessions."""

from dataclasses import dataclass
from typing import Any

from boagent.core.config.settings import settings
from boagent.core.infra.cache import RedisClient
from boagent.modules.execution.application.debug_session_service import DebugSessionRecord
from boagent.modules.execution.application.debug_session_service import DebugSessionService
from boagent.modules.execution.application.debug_session_service import DebugTurnContext
from boagent.modules.execution.application.debug_session_service import DebugTurnRecord
from boagent.modules.execution.infrastructure.workspace import WorkspaceFileService
from boagent.modules.execution.infrastructure.workspace import WorkspacePathResolver


@dataclass(frozen=True, slots=True)
class WorkspaceFileMetadata:
    """Safe display metadata for one workspace file."""

    path: str
    name: str
    size: int
    media_type: str
    modified_at: int


class PublicExecutionWorkspaceCapability:
    """Expose read-only files from an authorized Session workspace."""

    @classmethod
    def list_files(
        cls,
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
        mode: str,
    ) -> list[WorkspaceFileMetadata]:
        """List files under an already-authorized Session workspace."""
        resolver = WorkspacePathResolver(
            directory_name=(
                settings.workspace_debug_dir if mode == 'debug' else settings.workspace_dir
            ),
        )
        root = resolver.resolve(owner_id, agent_id, session_id)
        return [
            WorkspaceFileMetadata(
                path=file.path,
                name=file.name,
                size=file.size,
                media_type=file.media_type,
                modified_at=file.modified_at,
            )
            for file in WorkspaceFileService(root).list_files()
        ]

    @classmethod
    def read_file(
        cls,
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
        relative_path: str,
        mode: str,
    ) -> tuple[WorkspaceFileMetadata, bytes]:
        """Read a file under an already-authorized Session workspace."""
        resolver = WorkspacePathResolver(
            directory_name=(
                settings.workspace_debug_dir if mode == 'debug' else settings.workspace_dir
            ),
        )
        root = resolver.resolve(owner_id, agent_id, session_id)
        file, content = WorkspaceFileService(root).read_file(relative_path)
        return WorkspaceFileMetadata(
            path=file.path,
            name=file.name,
            size=file.size,
            media_type=file.media_type,
            modified_at=file.modified_at,
        ), content


class PublicDebugSessionsCapability:
    """Expose debug session and turn operations without SQL persistence."""

    @classmethod
    async def create_session(
        cls,
        cache: RedisClient,
        *,
        owner_id: str,
        agent_id: str,
    ) -> DebugSessionRecord:
        """Create an isolated draft debug session."""
        return await DebugSessionService(cache).acreate_session(
            owner_id=owner_id,
            agent_id=agent_id,
        )

    @classmethod
    async def get_owned_session(
        cls,
        cache: RedisClient,
        session_id: str | None,
        *,
        owner_id: str,
        agent_id: str,
    ) -> DebugSessionRecord:
        """Validate owner/Agent scope or create a first-use session."""
        return await DebugSessionService(cache).aget_or_create_session(
            session_id,
            owner_id=owner_id,
            agent_id=agent_id,
        )

    @classmethod
    async def record_pending_attachment(
        cls,
        cache: RedisClient,
        session_id: str,
        *,
        owner_id: str,
        agent_id: str,
        attachment: dict[str, Any],
    ) -> None:
        """Track an uploaded Debug file until it is attached to a submitted turn."""
        await DebugSessionService(cache).arecord_pending_attachment(
            session_id,
            owner_id=owner_id,
            agent_id=agent_id,
            attachment=attachment,
        )

    @classmethod
    async def get_attachment_snapshots(
        cls,
        cache: RedisClient,
        session_id: str,
        *,
        owner_id: str,
        agent_id: str,
        file_ids: list[str],
    ) -> dict[str, dict[str, Any]]:
        """Resolve reusable attachment metadata from an owned Redis session."""
        return await DebugSessionService(cache).aget_attachment_snapshots(
            session_id,
            owner_id=owner_id,
            agent_id=agent_id,
            file_ids=file_ids,
        )

    @classmethod
    async def prepare_turn(
        cls,
        cache: RedisClient,
        *,
        session_id: str | None,
        owner_id: str,
        agent_id: str,
        query: dict[str, Any],
        history_turns: int,
        attachments: list[dict[str, Any]],
    ) -> DebugTurnContext:
        """Create a Redis turn with inline attachment metadata."""
        return await DebugSessionService(cache).aprepare_turn(
            session_id=session_id,
            owner_id=owner_id,
            agent_id=agent_id,
            query=query,
            history_turns=history_turns,
            attachments=attachments,
        )

    @classmethod
    async def get_history(
        cls,
        cache: RedisClient,
        session_id: str,
        *,
        owner_id: str,
        agent_id: str,
    ) -> tuple[DebugSessionRecord, list[DebugTurnRecord]]:
        """Restore a bounded Redis debug conversation for its owner."""
        return await DebugSessionService(cache).aget_history(
            session_id,
            owner_id=owner_id,
            agent_id=agent_id,
        )

    @classmethod
    async def finalize_turn(
        cls,
        cache: RedisClient,
        turn_id: str,
        *,
        status: str,
        answer: dict[str, Any] | None,
        assets: list[dict[str, Any]] | None = None,
    ) -> DebugTurnRecord:
        """Persist a debug turn result in Redis."""
        return await DebugSessionService(cache).afinalize_turn(
            turn_id,
            status=status,
            answer=answer,
            assets=assets,
        )

    @classmethod
    async def get_generated_asset(
        cls,
        cache: RedisClient,
        session_id: str,
        *,
        owner_id: str,
        agent_id: str,
        asset_id: str,
    ) -> dict[str, Any]:
        """在 Redis debug 会话中解析生成资产。"""
        return await DebugSessionService(cache).aget_generated_asset(
            session_id,
            owner_id=owner_id,
            agent_id=agent_id,
            asset_id=asset_id,
        )

    @classmethod
    async def reset_session(
        cls,
        cache: RedisClient,
        session_id: str,
        *,
        owner_id: str,
        agent_id: str,
    ) -> None:
        """Clear the isolated debug session and enqueue its files for cleanup."""
        await DebugSessionService(cache).areset_session(
            session_id,
            owner_id=owner_id,
            agent_id=agent_id,
        )


__all__ = [
    'PublicDebugSessionsCapability',
    'PublicExecutionWorkspaceCapability',
    'WorkspaceFileMetadata',
]
