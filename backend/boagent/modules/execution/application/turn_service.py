"""Execution turn 编排和事件生成。"""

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
from boagent.modules.execution.application.assembler import AgentAssembler
from boagent.modules.execution.application.context import ContextManager
from boagent.modules.execution.domain.errors import RuntimeConfigurationError
from boagent.modules.execution.domain.runtime import AgentAssembly
from boagent.modules.execution.domain.runtime import TurnContext
from boagent.modules.execution.infrastructure.spec_loader import RuntimeSpecLoader
from boagent.modules.execution.infrastructure.workspace import WorkspacePathResolver
from boagent.modules.sessions.public import PublicSessionsCapability
from boagent.modules.shared import PublicSkillsCapability


class TurnService:
    """装配 Agent、构建上下文并输出单轮运行事件。"""

    def __init__(
        self,
        *,
        loader: RuntimeSpecLoader | None = None,
        assembler: AgentAssembler | None = None,
        context_manager: ContextManager | None = None,
    ) -> None:
        self._loader = loader or RuntimeSpecLoader()
        self._assembler = assembler or AgentAssembler()
        self._context_manager = context_manager or ContextManager()

    def create_context(
        self,
        *,
        agent_id: str,
        spec_path: str,
        message: str,
        session_id: str | None,
        turn_id: str | None = None,
        mode: str,
        owner_id: str | None = None,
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
    ) -> tuple[TurnContext, dict[str, Any], tuple[Any, ...], WorkspaceRuntime | None]:
        """创建 published Turn 并把已完成历史装配为运行上下文。"""
        spec = self._loader.load(spec_path)
        query = {'blocks': [{'type': 'text', 'text': message}]}
        chat_session, turn = await PublicSessionsCapability.prepare_turn(
            db_session,
            owner_id=owner_id,
            agent_id=agent_id,
            agent_version_id=agent_version_id,
            query=query,
            session_id=session_id,
            turn_id=turn_id,
        )
        context_config = (spec.get('agent_config') or {}).get('context') or {}
        history_turns = context_config.get('history_turns', 10)
        workspace = None
        skill_roots = self._resolve_skill_roots(spec)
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
        messages = self._context_manager.build_published(
            spec=spec,
            history=history,
            message=message,
            session_id=chat_session.session_id,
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
    ) -> AgentAssembly:
        """异步装配 spec，按需物化 MCP 工具。"""
        return await self._assembler.aassemble(spec, workspace=workspace)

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
