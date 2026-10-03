"""平台 Agent 类型标识。"""

from enum import StrEnum


class AgentType(StrEnum):
    """平台支持的 Agent 行为类型。"""

    REACT = 'react'
    PLANNING = 'planning'
