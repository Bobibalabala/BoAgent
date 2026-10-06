"""Execution turn 编排和事件生成。"""

from collections.abc import AsyncIterator
from collections.abc import Mapping
from typing import Any

from boagent.core.aicore.agent import AgentResult
from boagent.core.aicore.agent import RuntimeEvent
from boagent.core.common.ids import new_id
from boagent.modules.execution.application.assembler import AgentAssembler
from boagent.modules.execution.application.context import ContextManager
from boagent.modules.execution.domain.runtime import AgentAssembly
from boagent.modules.execution.domain.runtime import TurnContext
from boagent.modules.execution.infrastructure.spec_loader import RuntimeSpecLoader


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
        mode: str,
    ) -> tuple[TurnContext, dict[str, Any], tuple[Any, ...]]:
        """加载 spec、生成标识并构建当前消息上下文。"""
        spec = self._loader.load(spec_path)
        resolved_session = session_id or new_id('session')
        turn = TurnContext(
            session_id=resolved_session,
            run_id=new_id('run'),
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
        return turn, spec, messages

    def assemble(
        self,
        spec: Mapping[str, Any],
    ) -> AgentAssembly:
        """装配已加载的 spec。"""
        return self._assembler.assemble(spec)

    async def stream(
        self,
        *,
        agent_id: str,
        spec_path: str,
        message: str,
        session_id: str | None,
        mode: str,
    ) -> AsyncIterator[tuple[TurnContext, RuntimeEvent]]:
        """执行一次 Agent 流并返回带有 turn 标识的事件。"""
        turn, spec, messages = self.create_context(
            agent_id=agent_id,
            spec_path=spec_path,
            message=message,
            session_id=session_id,
            mode=mode,
        )
        assembly = self._assembler.assemble(spec)
        yield turn, RuntimeEvent(
            kind='run.started',
            data={
                'agent_id': turn.agent_id,
                'agent_type': assembly.agent_type,
                'version': assembly.version,
            },
        )
        try:
            async for event in assembly.runtime.astream(messages):
                yield turn, event
            yield turn, RuntimeEvent(kind='run.completed', data={'status': 'completed'})
        except Exception as exc:
            yield turn, RuntimeEvent(
                kind='run.failed',
                data={
                    'status': 'failed',
                    'error_code': 'turn_execution_failed',
                    'message': 'Agent execution failed',
                    'retryable': False,
                },
            )
            raise exc from exc

    async def invoke(
        self,
        *,
        agent_id: str,
        spec_path: str,
        message: str,
        session_id: str | None,
    ) -> tuple[TurnContext, AgentResult]:
        """执行一次 Agent 完整调用。"""
        turn, spec, messages = self.create_context(
            agent_id=agent_id,
            spec_path=spec_path,
            message=message,
            session_id=session_id,
            mode='debug',
        )
        assembly = self._assembler.assemble(spec)
        return turn, await assembly.runtime.ainvoke(messages)
