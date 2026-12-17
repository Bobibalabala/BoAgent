"""Execution turn 编排和事件生成。"""

from collections.abc import Awaitable
from collections.abc import AsyncIterator
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.config.settings import settings
from boagent.core.aicore.agent import AgentResult
from boagent.core.aicore.agent import RuntimeEvent
from boagent.core.aicore.workspace import LocalWorkspace
from boagent.core.aicore.workspace import WorkspaceRuntime
from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import BadRequestError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.infra.cache import RedisClient
from boagent.core.infra.storage import S3Client
from boagent.modules.attachments.domain.models import AttachmentStorageMode
from boagent.modules.execution.application.assembler import AgentAssembler
from boagent.modules.execution.application.image_generation import EditableImage
from boagent.modules.execution.application.image_generation import ImageEditingContext
from boagent.modules.execution.application.image_generation import ImageGenerationContext
from boagent.modules.execution.application.context import ContextManager
from boagent.modules.execution.domain.errors import RuntimeConfigurationError
from boagent.modules.execution.domain.runtime import AgentAssembly
from boagent.modules.execution.domain.runtime import TurnContext
from boagent.modules.execution.infrastructure.spec_loader import RuntimeSpecLoader
from boagent.modules.execution.infrastructure.workspace import WorkspacePathResolver
from boagent.modules.attachments.domain.models import AttachmentStorageMode
from boagent.modules.shared import PublicAttachmentsCapability
from boagent.modules.shared import PublicDebugSessionsCapability
from boagent.modules.shared import PublicSessionsCapability
from boagent.modules.shared import PublicSkillsCapability


class TurnService:
    """装配 Agent、构建上下文并输出单轮运行事件。"""

    def __init__(
        self,
        *,
        loader: RuntimeSpecLoader | None = None,
        assembler: AgentAssembler | None = None,
        context_manager: ContextManager | None = None,
        storage: S3Client | None = None,
    ) -> None:
        self._loader = loader or RuntimeSpecLoader()
        self._assembler = assembler or AgentAssembler()
        self._context_manager = context_manager or ContextManager()
        self._storage = storage
        self._cache = RedisClient()

    def create_context(
        self,
        *,
        agent_id: str,
        spec_path: str,
        message: str,
        session_id: str | None,
        turn_id: str | None,
        blocks: tuple[dict[str, str], ...] = (),
        mode: str,
        owner_id: str | None = None,
        attachments: tuple[tuple[str, bytes, str | None, str], ...] = (),
    ) -> tuple[TurnContext, dict[str, Any], tuple[Any, ...], WorkspaceRuntime | None]:
        """加载 spec、生成标识并构建当前消息上下文。"""
        spec = self._loader.load(spec_path)
        resolved_session = session_id or new_id('session')
        turn = TurnContext(
            session_id=resolved_session,
            turn_id=turn_id or new_id('turn'),
            agent_id=agent_id,
            message=message,
            mode=mode,
            version=str(spec['agent_info'].get('version', 'draft')),
        )
        messages = self._context_manager.build(
            spec=spec,
            message=message,
            session_id=resolved_session,
            attachments=attachments,
            blocks=blocks,
        )
        workspace = None
        skill_roots = self._resolve_skill_roots(spec)
        if mode == 'debug' and owner_id and bool(spec.get('workspace_enabled', True)):
            workspace_root = WorkspacePathResolver(
                directory_name=settings.workspace_debug_dir,
            ).resolve(
                owner_id or '',
                agent_id,
                resolved_session,
            )
            workspace = LocalWorkspace(workspace_root, skill_roots=skill_roots)
        elif skill_roots:
            workspace = LocalWorkspace(None, skill_roots=skill_roots)
        return turn, spec, messages, workspace

    async def create_published_context(
        self,
        *,
        db_session: AsyncSession,
        owner_id: str,
        agent_id: str,
        agent_version_id: str,
        spec_path: str,
        message: str,
        session_id: str | None,
        turn_id: str | None,
        blocks: tuple[dict[str, str], ...] = (),
        attachment_positions: dict[str, int] | None = None,
    ) -> tuple[TurnContext, dict[str, Any], tuple[Any, ...], WorkspaceRuntime | None]:
        """创建 published Turn 并组装附件历史窗口。"""
        spec = self._loader.load(spec_path)
        attachment_ids = [
            block['file_id']
            for block in blocks
            if block.get('type') in {'file', 'image'}
        ]
        resolved_session_id = session_id
        if attachment_ids and resolved_session_id is None:
            resolved_session_id = await PublicSessionsCapability.create_session_for_attachments(
                db_session,
                owner_id=owner_id,
                agent_id=agent_id,
            )
        metadata_by_id: dict[str, dict[str, Any]] = {}
        if attachment_ids:
            if self._storage is None or resolved_session_id is None:
                raise RuntimeConfigurationError('attachment storage is unavailable')
            snapshots: dict[str, dict[str, Any]] = {}
            for file_id in attachment_ids:
                try:
                    item = (await PublicAttachmentsCapability.get_pending_metadata(
                        self._storage,
                        [file_id],
                        owner_id=owner_id,
                        agent_id=agent_id,
                        session_id=resolved_session_id,
                    ))[0]
                    snapshots[file_id] = item.turn_dict(block_index=0)
                except NotFoundError:
                    snapshots.update(await PublicSessionsCapability.get_attachment_snapshots(
                        db_session,
                        session_id=resolved_session_id,
                        owner_id=owner_id,
                        file_ids=[file_id],
                    ))
            metadata_by_id = snapshots
            blocks = tuple(
                {
                    **block,
                    'type': 'image' if metadata_by_id[block['file_id']]['mime_type'].startswith('image/') else 'file',
                    'name': metadata_by_id[block['file_id']]['filename'],
                    'mime_type': metadata_by_id[block['file_id']]['mime_type'],
                } if block.get('type') in {'file', 'image'} else block
                for block in blocks
            )
        attachment_snapshots = [
            {
                **metadata_by_id[block['file_id']],
                'block_index': index,
            }
            for index, block in enumerate(blocks)
            if block.get('type') in {'file', 'image'}
        ]
        query = {'blocks': list(blocks) if blocks else [{'type': 'text', 'text': message}]}
        chat_session, turn = await PublicSessionsCapability.prepare_turn(
            db_session,
            owner_id=owner_id,
            agent_id=agent_id,
            agent_version_id=agent_version_id,
            query=query,
            session_id=resolved_session_id,
            turn_id=turn_id,
            attachments=attachment_snapshots or None,
        )
        await PublicSessionsCapability.stage_turn_message(
            self._cache,
            owner_id=owner_id,
            agent_id=agent_id,
            session_id=chat_session.session_id,
            turn_id=turn.turn_id,
            turn_index=turn.turn_index,
            query=query,
            attachments=attachment_snapshots,
        )
        context_config = (spec.get('agent_config') or {}).get('context') or {}
        history_turns = context_config.get('history_turns', 10)
        skill_roots = self._resolve_skill_roots(spec)
        workspace = None
        if bool(spec.get('workspace_enabled', True)):
            workspace_root = WorkspacePathResolver().resolve(
                owner_id,
                agent_id,
                chat_session.session_id,
            )
            workspace = LocalWorkspace(workspace_root, skill_roots=skill_roots)
        elif skill_roots:
            workspace = LocalWorkspace(None, skill_roots=skill_roots)
        history = await PublicSessionsCapability.get_context_turns(
            db_session,
            session_id=chat_session.session_id,
            history_turns=history_turns,
        )
        if self._storage is None and any(item.attachments for item in history):
            raise RuntimeConfigurationError('attachment storage is unavailable')
        turn_attachments: dict[str, list[tuple[int, Any, bytes | None, str | None, str]]] = {}
        for history_turn in history:
            entries = history_turn.attachments or []
            turn_attachments[history_turn.turn_id] = (
                await PublicAttachmentsCapability.resolve_turn_attachments(
                    self._storage,
                    entries=entries,
                    owner_id=owner_id,
                    agent_id=agent_id,
                    session_id=chat_session.session_id,
                ) if entries and self._storage is not None else []
            )
        current_attachments = (
            await PublicAttachmentsCapability.resolve_turn_attachments(
                self._storage,
                entries=attachment_snapshots,
                owner_id=owner_id,
                agent_id=agent_id,
                session_id=chat_session.session_id,
            ) if attachment_snapshots and self._storage is not None else []
        )
        current_blocks = tuple(
            (item.filename, content, text, mime_type)
            for _, item, content, text, mime_type in current_attachments
        )
        messages = self._context_manager.build_published(
            spec=spec,
            history=history,
            message=message,
            session_id=chat_session.session_id,
            attachments_by_turn=turn_attachments,
            current_attachments=current_blocks,
            current_blocks=blocks,
        )
        return (
            TurnContext(
                session_id=chat_session.session_id,
                turn_id=turn.turn_id,
                agent_id=agent_id,
                message=message,
                mode='stream',
                version='published',
            ),
            spec,
            messages,
            workspace,
        )

    def _resolve_skill_roots(self, spec: Mapping[str, Any]) -> dict[str, Path]:
        try:
            return PublicSkillsCapability.resolve_materialized(
                settings.skill_storage_dir,
                self._skill_ids(spec),
            )
        except (ValueError, FileNotFoundError) as exc:
            raise RuntimeConfigurationError(
                'bound Skill materialization is unavailable'
            ) from exc

    def _skill_ids(self, spec: Mapping[str, Any]) -> list[str]:
        skills = spec.get('skills') or []
        if not isinstance(skills, list):
            raise ValueError('skill spec must be an array')

        skill_ids: list[str] = []
        for skill in skills:
            if isinstance(skill, str):
                skill_id = skill
            elif isinstance(skill, Mapping):
                skill_id = skill.get('skill_id')
            else:
                raise ValueError('skill spec must contain Skill IDs')
            if not isinstance(skill_id, str) or not skill_id:
                raise ValueError('skill spec must contain Skill IDs')
            skill_ids.append(skill_id)
        return skill_ids

    async def create_debug_context(
        self,
        *,
        owner_id: str,
        agent_id: str,
        spec_path: str,
        message: str,
        session_id: str | None,
        blocks: tuple[dict[str, str], ...],
        attachment_ids: tuple[str, ...],
        attachment_positions: Mapping[str, int],
    ) -> tuple[TurnContext, dict[str, Any], tuple[Any, ...], WorkspaceRuntime | None]:
        """Persist a Redis-only debug turn and assemble its history window."""
        spec = self._loader.load(spec_path)
        context_config = (spec.get('agent_config') or {}).get('context') or {}
        history_turns = context_config.get('history_turns', 10)
        if attachment_ids:
            if self._storage is None:
                raise RuntimeConfigurationError('attachment storage is unavailable')
            metadata_by_id: dict[str, dict[str, Any]] = {}
            for file_id in attachment_ids:
                try:
                    item = (await PublicAttachmentsCapability.get_pending_metadata(
                        self._storage,
                        [file_id],
                        owner_id=owner_id,
                        agent_id=agent_id,
                        session_id=session_id or '',
                    ))[0]
                    metadata_by_id[file_id] = item.turn_dict(
                        block_index=attachment_positions[file_id],
                    )
                except NotFoundError:
                    metadata_by_id.update(await PublicDebugSessionsCapability.get_attachment_snapshots(
                        self._cache,
                        session_id or '',
                        owner_id=owner_id,
                        agent_id=agent_id,
                        file_ids=[file_id],
                    ))
            blocks = tuple(
                {
                    **block,
                    'type': 'image' if metadata_by_id[block['file_id']]['mime_type'].startswith('image/') else 'file',
                    'name': metadata_by_id[block['file_id']]['filename'],
                    'mime_type': metadata_by_id[block['file_id']]['mime_type'],
                } if block.get('type') in {'file', 'image'} else block
                for block in blocks
            )
        attachment_snapshots = [
            {**metadata_by_id[block['file_id']], 'block_index': attachment_positions[block['file_id']]}
            for block in blocks
            if block.get('type') in {'file', 'image'}
        ] if attachment_ids else []
        query = {'blocks': list(blocks)}
        debug_context = await PublicDebugSessionsCapability.prepare_turn(
            self._cache,
            session_id=session_id,
            owner_id=owner_id,
            agent_id=agent_id,
            query=query,
            history_turns=history_turns,
            attachments=attachment_snapshots,
        )
        debug_session = debug_context.session
        turn = debug_context.turn
        history = debug_context.history
        skill_roots = self._resolve_skill_roots(spec)
        workspace = None
        if bool(spec.get('workspace_enabled', True)):
            workspace_root = WorkspacePathResolver(
                directory_name=settings.workspace_debug_dir,
            ).resolve(owner_id, agent_id, debug_session.session_id)
            workspace = LocalWorkspace(workspace_root, skill_roots=skill_roots)
        elif skill_roots:
            workspace = LocalWorkspace(None, skill_roots=skill_roots)
        attachments_by_turn = {
            item.turn_id: await PublicAttachmentsCapability.resolve_turn_attachments(
                self._storage,
                entries=item.attachments,
                owner_id=owner_id,
                agent_id=agent_id,
                session_id=debug_session.session_id,
                mode=AttachmentStorageMode.DEBUG,
            )
            for item in history
            if item.attachments and self._storage is not None
        }
        current_attachments = (
            await PublicAttachmentsCapability.resolve_turn_attachments(
                self._storage,
                entries=attachment_snapshots,
                owner_id=owner_id,
                agent_id=agent_id,
                session_id=debug_session.session_id,
                mode=AttachmentStorageMode.DEBUG,
            ) if attachment_snapshots and self._storage is not None else []
        )
        current_content = tuple(
            (metadata.filename, content, text, mime_type)
            for _, metadata, content, text, mime_type in current_attachments
        )
        messages = self._context_manager.build_published(
            spec=spec,
            history=history,
            message=message,
            session_id=debug_session.session_id,
            attachments_by_turn=attachments_by_turn,
            current_attachments=current_content,
            current_blocks=blocks,
        )
        return (
            TurnContext(
                session_id=debug_session.session_id,
                turn_id=turn.turn_id,
                agent_id=agent_id,
                message=message,
                mode='debug',
                version='draft',
            ),
            spec,
            messages,
            workspace,
        )

    async def aresolve_attachments(
        self,
        *,
        db_session: AsyncSession,
        owner_id: str,
        agent_id: str,
        session_id: str,
        file_ids: tuple[str, ...],
        accept_pending: bool,
    ) -> tuple[tuple[str, bytes, str | None, str], ...]:
        """Load authorized attachment data through the shared capability."""
        if self._storage is None:
            raise RuntimeConfigurationError('attachment storage is unavailable')
        loaded = await PublicAttachmentsCapability.get_for_execution(
            db_session,
            self._storage,
            file_ids,
            owner_id=owner_id,
            session_id=session_id,
            agent_id=agent_id,
            accept_pending=accept_pending,
        )
        return tuple(
            (metadata.filename, content, text, mime_type)
            for metadata, content, text, mime_type in loaded
        )

    async def aresolve_generated_asset(
        self,
        *,
        db_session: AsyncSession | None,
        session_id: str,
        owner_id: str,
        agent_id: str,
        asset_id: str,
        mode: str,
    ) -> EditableImage:
        """按资产 ID 读取当前会话中的私有生成图片。"""
        if self._storage is None:
            raise NotFoundError('image resource not found', code=40460)
        if mode == 'debug':
            asset = await PublicDebugSessionsCapability.get_generated_asset(
                self._cache,
                session_id,
                owner_id=owner_id,
                agent_id=agent_id,
                asset_id=asset_id,
            )
        elif db_session is not None:
            asset = await PublicSessionsCapability.get_generated_asset(
                db_session,
                session_id=session_id,
                owner_id=owner_id,
                agent_id=agent_id,
                asset_id=asset_id,
            )
        else:
            raise NotFoundError('image resource not found', code=40460)
        mime_type = str(asset.get('mime_type', ''))
        object_key = str(asset.get('object_key', ''))
        if mime_type not in {'image/png', 'image/jpeg', 'image/webp'}:
            raise NotFoundError('image resource not found', code=40460)
        if not object_key.startswith('boagent/images/'):
            raise NotFoundError('image resource not found', code=40460)
        return EditableImage(
            content=await self._storage.aget(object_key),
            mime_type=mime_type,
        )

    def image_editing_context(
        self,
        *,
        db_session: AsyncSession | None,
        owner_id: str,
        agent_id: str,
        session_id: str,
        mode: str,
        register_asset: Any,
    ) -> ImageEditingContext | None:
        """构造按 asset_id 延迟读取图片的修图上下文。"""
        if self._storage is None:
            return None

        async def resolve_image(asset_id: str) -> EditableImage:
            return await self.aresolve_generated_asset(
                db_session=db_session,
                session_id=session_id,
                owner_id=owner_id,
                agent_id=agent_id,
                asset_id=asset_id,
                mode=mode,
            )

        return ImageEditingContext(
            resolve_image=resolve_image,
            storage=self._storage,
            owner_id=owner_id,
            agent_id=agent_id,
            register_asset=register_asset,
        )

    def image_generation_context(
        self,
        *,
        owner_id: str,
        agent_id: str,
        register_asset: Any,
    ) -> ImageGenerationContext | None:
        """构造当前请求的生图资产上下文。"""
        if self._storage is None:
            return None
        return ImageGenerationContext(
            owner_id=owner_id,
            agent_id=agent_id,
            storage=self._storage,
            register_asset=register_asset,
        )

    def assemble(
        self,
        spec: Mapping[str, Any],
        *,
        workspace: WorkspaceRuntime | None = None,
    ) -> AgentAssembly:
        """装配已加载的 spec。"""
        return self._assembler.assemble(spec, workspace=workspace)

    async def aassemble(
        self,
        spec: Mapping[str, Any],
        *,
        workspace: WorkspaceRuntime | None = None,
        image_generation_context: ImageGenerationContext | None = None,
        image_editing_context: ImageEditingContext | None = None,
    ) -> AgentAssembly:
        """异步装配 spec，按需物化 MCP 和生图工具。"""
        return await self._assembler.aassemble(
            spec,
            workspace=workspace,
            image_generation_context=image_generation_context,
            image_editing_context=image_editing_context,
        )

    async def astream(
        self,
        *,
        agent_id: str,
        spec_path: str,
        message: str,
        session_id: str | None,
        mode: str,
    ) -> AsyncIterator[tuple[TurnContext, RuntimeEvent]]:
        """执行一次 Agent 流并返回带有 turn 标识的事件。"""
        turn, spec, messages, workspace = self.create_context(
            agent_id=agent_id,
            spec_path=spec_path,
            message=message,
            session_id=session_id,
            mode=mode,
        )
        assembly = await self._assembler.aassemble(spec, workspace=workspace)
        try:
            yield turn, RuntimeEvent(
                kind='turn.started',
                data={
                    'agent_id': turn.agent_id,
                    'agent_type': assembly.agent_type,
                    'version': assembly.version,
                },
            )
            async for event in assembly.runtime.astream(messages):
                yield turn, event
            yield turn, RuntimeEvent(kind='turn.completed', data={'status': 'completed'})
        except Exception as exc:
            yield turn, RuntimeEvent(
                kind='turn.failed',
                data={
                    'status': 'failed',
                    'error_code': 'turn_execution_failed',
                    'message': 'Agent execution failed',
                },
            )
            raise exc from exc
        finally:
            await assembly.aclose()

    async def ainvoke(
        self,
        *,
        agent_id: str,
        spec_path: str,
        message: str,
        session_id: str | None,
    ) -> tuple[TurnContext, AgentResult]:
        """执行一次 Agent 完整调用。"""
        turn, spec, messages, workspace = self.create_context(
            agent_id=agent_id,
            spec_path=spec_path,
            message=message,
            session_id=session_id,
            mode='debug',
        )
        assembly = await self._assembler.aassemble(spec, workspace=workspace)
        try:
            return turn, await assembly.runtime.ainvoke(messages)
        finally:
            await assembly.aclose()
