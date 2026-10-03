"""Agent Creator 注册表。"""

from collections.abc import Mapping

from boagent.core.aicore.agent.errors import UnsupportedAgentTypeError
from boagent.core.aicore.agent.protocol import AgentCreator
from boagent.core.aicore.agent.types import AgentType


class AgentRegistry:
    """按平台 Agent 类型维护可调用 Creator。"""

    def __init__(
        self,
        creators: Mapping[AgentType, AgentCreator],
    ) -> None:
        """初始化 Creator 注册表。

        :param creators: Agent 类型到 Creator 的映射。
        """
        invalid_types = [
            agent_type
            for agent_type in creators
            if not isinstance(agent_type, AgentType)
        ]
        if invalid_types:
            raise ValueError('agent registry keys must be AgentType values')
        invalid_creators = [
            agent_type
            for agent_type, creator in creators.items()
            if not callable(creator)
        ]
        if invalid_creators:
            raise ValueError('agent registry values must be callable Creators')
        self._creators: Mapping[AgentType, AgentCreator] = dict(creators)

    def get(self, agent_type: AgentType | str) -> AgentCreator:
        """根据 Agent 类型获取 Creator。

        :param agent_type: 平台定义的 Agent 行为类型。
        :return: 对应的可调用 Agent Creator。
        :raises UnsupportedAgentTypeError: 类型未注册。
        """
        try:
            normalized_type = AgentType(agent_type)
            return self._creators[normalized_type]
        except (TypeError, ValueError, KeyError) as exc:
            raise UnsupportedAgentTypeError(
                f'unsupported agent type: {agent_type}'
            ) from exc

    @property
    def keys(self) -> tuple[AgentType, ...]:
        """返回已注册的 Agent 类型。"""
        return tuple(self._creators)
