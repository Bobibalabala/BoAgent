"""日志上下文管理。

使用 contextvars 提供并发安全的 trace_id 管理。
"""

import uuid
from contextvars import ContextVar
from typing import Optional

# 全局 ContextVar，存储当前上下文的 trace_id
_trace_id_var: ContextVar[Optional[str]] = ContextVar('trace_id', default=None)


def new_id() -> str:
    """生成短 UUID（8 字符）。

    Returns:
        8 字符的 UUID 字符串
    """
    return str(uuid.uuid4())[:8]


def set_trace_id(trace_id: str) -> None:
    """设置当前上下文的 trace_id。

    Args:
        trace_id: 追踪 ID，格式为 {prefix}.{uuid}
                  例如: request.abc123, task.def456, boot.xyz789
    """
    _trace_id_var.set(trace_id)


def get_trace_id() -> Optional[str]:
    """获取当前上下文的 trace_id。

    Returns:
        当前的 trace_id，如果未设置则返回 None
    """
    return _trace_id_var.get()


def clear_trace_id() -> None:
    """清理当前上下文的 trace_id。

    通常在请求结束时调用，防止 context 污染。
    """
    _trace_id_var.set(None)
