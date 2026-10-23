"""Agent Creator 默认注册与统一入口。"""

from collections.abc import Mapping
from collections.abc import Sequence
from typing import Any
from typing import Final

from deepagents import create_deep_agent
from langchain.agents import create_agent
from langchain_core.language_models.chat_models import BaseChatModel

from boagent.core.aicore.agent.errors import AgentInitializationError
from boagent.core.aicore.agent.protocol import AgentCreator
from boagent.core.aicore.agent.protocol import AgentTool
from boagent.core.aicore.agent.registry import AgentRegistry
from boagent.core.aicore.agent.runtime import as_runtime
from boagent.core.aicore.agent.types import AgentType
from boagent.core.aicore.workspace.protocol import WorkspaceRuntime


def _create_react_agent(
    model: BaseChatModel,
    tools: Sequence[AgentTool] | None = None,
    **options: Any,
) -> Any:
    """使用 LangChain 工厂创建 React Agent。"""
    workspace = options.pop('workspace', None)
    try:
        if workspace is not None:
            tools = [*(tools or ()), *workspace.create_react_tools()]
        return as_runtime(create_agent(model=model, tools=tools, **options))
    except Exception as exc:
        raise AgentInitializationError(
            'failed to initialize react agent'
        ) from exc


def _create_planning_agent(
    model: BaseChatModel,
    tools: Sequence[AgentTool] | None = None,
    **options: Any,
) -> Any:
    """使用 DeepAgents 工厂创建 Planning Agent。"""
    workspace = options.pop('workspace', None)
    try:
        if workspace is not None:
            return _create_planning_agent_with_workspace(
                model=model,
                tools=tools,
                workspace=workspace,
                options=options,
            )
        return as_runtime(create_deep_agent(model=model, tools=tools, **options))
    except Exception as exc:
        raise AgentInitializationError(
            'failed to initialize planning agent'
        ) from exc


def _create_planning_agent_with_workspace(
    *,
    model: BaseChatModel,
    tools: Sequence[AgentTool] | None,
    workspace: WorkspaceRuntime,
    options: dict[str, Any],
) -> Any:
    """Create Planning directly with the Session-scoped filesystem capability."""
    middleware = list(options.pop('middleware', ()))
    middleware.append(workspace.create_planning_middleware())
    subagents = options.pop('subagents', None)
    if subagents is not None:
        subagents = _normalize_planning_subagents(
            subagents,
            workspace=workspace,
        )
    return as_runtime(create_deep_agent(
        model=model,
        tools=tools,
        middleware=middleware,
        subagents=subagents,
        **options,
    ))


def _normalize_planning_subagents(
    subagents: Sequence[Mapping[str, Any]],
    *,
    workspace: WorkspaceRuntime,
) -> list[dict[str, Any]]:
    """Replace declarative subagent filesystem middleware with the bounded one."""
    normalized: list[dict[str, Any]] = []
    for subagent in subagents:
        if 'runnable' in subagent or 'graph_id' in subagent:
            raise AgentInitializationError(
                'workspace cannot constrain compiled or remote subagents'
            )
        item = dict(subagent)
        if 'general-purpose' == item.get('name'):
            raise AgentInitializationError(
                'workspace creator manages the general-purpose subagent'
            )
        filesystem_middleware = workspace.create_planning_middleware()
        existing_middleware = list(item.get('middleware', ()))
        item['middleware'] = [
            middleware
            for middleware in existing_middleware
            if getattr(middleware, 'name', None) != filesystem_middleware.name
        ] + [filesystem_middleware]
        normalized.append(item)
    return normalized


_DEFAULT_CREATORS: Final[dict[AgentType, AgentCreator]] = {
    AgentType.REACT: _create_react_agent,
    AgentType.PLANNING: _create_planning_agent,
}


class AgentFactory:
    """按 Agent 行为类型提供可调用的 Agent Creator。"""

    def __init__(self, registry: AgentRegistry | None = None) -> None:
        """初始化 Agent Factory。

        :param registry: 可选的 Agent Creator 注册表。
        """
        self.registry = registry or AgentRegistry(_DEFAULT_CREATORS)

    def get_creator(self, agent_type: AgentType | str) -> AgentCreator:
        """获取指定 Agent 类型对应的 Creator。

        :param agent_type: 平台定义的 Agent 行为类型。
        :return: 创建底层 Agent 的可调用对象。
        """
        return self.registry.get(agent_type)


_default_factory: Final[AgentFactory] = AgentFactory()


def get_creator(agent_type: AgentType | str) -> AgentCreator:
    """使用默认注册表获取 Agent Creator。

    :param agent_type: 平台定义的 Agent 行为类型。
    :return: 创建底层 Agent 的可调用对象。
    """
    return _default_factory.get_creator(agent_type)
