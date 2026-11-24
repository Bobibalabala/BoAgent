"""Execution 运行时装配对象。"""

from collections.abc import Awaitable
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from boagent.core.aicore.workspace.protocol import WorkspaceRuntime

from boagent.core.aicore.agent import AgentRuntime
from boagent.core.aicore.mcp import MCPRuntime
from boagent.core.aicore.model.protocol import LangChainModel


@dataclass(frozen=True, slots=True)
class AgentAssembly:
    """保存一次 Agent 装配产生的模型、运行时和 MCP 资源。"""

    agent_id: str
    agent_type: str
    version: str
    model: LangChainModel
    runtime: AgentRuntime
    mcp_runtimes: tuple[MCPRuntime, ...] = ()
    workspace: WorkspaceRuntime | None = None
    close_callbacks: tuple[Callable[[], Awaitable[None]], ...] = ()

    async def aclose(self) -> None:
        """释放本次装配创建的外部资源。"""
        for callback in reversed(self.close_callbacks):
            await callback()
        for runtime in reversed(self.mcp_runtimes):
            await runtime.aclose()


@dataclass(frozen=True, slots=True)
class TurnContext:
    """保存一次 turn 的关联标识和用户输入。"""

    session_id: str
    turn_id: str
    agent_id: str
    message: str
    mode: str
    version: str


@dataclass(frozen=True, slots=True)
class TurnEvent:
    """保存一个尚未编码为 SSE 的平台 turn 事件。"""

    kind: str
    data: dict[str, Any]
