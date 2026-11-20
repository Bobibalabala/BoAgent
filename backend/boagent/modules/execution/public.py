"""Public Redis-backed execution capability for isolated debug sessions."""

from typing import Any

from boagent.core.infra.cache import RedisClient
from boagent.modules.execution.application.debug_session_service import DebugSessionRecord
from boagent.modules.execution.application.debug_session_service import DebugSessionService
from boagent.modules.execution.application.debug_session_service import DebugTurnContext
from boagent.modules.execution.application.debug_session_service import DebugTurnRecord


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
    ) -> DebugTurnRecord:
        """Persist a debug turn result in Redis."""
        return await DebugSessionService(cache).afinalize_turn(
            turn_id,
            status=status,
            answer=answer,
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


__all__ = ['PublicDebugSessionsCapability']
