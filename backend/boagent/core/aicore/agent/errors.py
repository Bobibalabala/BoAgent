"""AICore Agent 运行时错误。"""


class AgentError(Exception):
    """Agent 类型解析与创建错误基类。"""


class UnsupportedAgentTypeError(AgentError):
    """没有注册对应 Agent 类型。"""


class AgentInitializationError(AgentError):
    """底层框架创建 Agent 失败。"""
