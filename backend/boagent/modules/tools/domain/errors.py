"""工具模块错误。"""

from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError


class ToolNotFoundError(NotFoundError):
    """工具目录记录不存在。"""

    def __init__(self, message: str = 'tool not found') -> None:
        super().__init__(message, code=40420)


class ToolConflictError(ConflictError):
    """工具定义或状态发生冲突。"""

    def __init__(self, message: str = 'tool conflict') -> None:
        super().__init__(message, code=40920)


__all__ = ['ToolConflictError', 'ToolNotFoundError']
