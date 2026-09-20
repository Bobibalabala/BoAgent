"""日志过滤器。

提供 TraceIdFilter，自动为每条日志记录添加 trace_id。
"""

import logging

from boagent.core.common.ids import new_id
from boagent.core.logging.context import get_trace_id, set_trace_id


class TraceIdFilter(logging.Filter):
    """为日志记录自动添加 trace_id 字段。

    如果当前 context 没有 trace_id，自动生成 anonymous.{uuid} 并设置回 context，
    保证同一调用栈的后续日志能复用此 ID。
    """

    def filter(self, record: logging.LogRecord) -> bool:
        """为 LogRecord 添加 trace_id 字段。

        Args:
            record: 日志记录

        Returns:
            始终返回 True（不过滤任何日志）
        """
        trace_id = get_trace_id()

        # 如果没有 trace_id，生成 anonymous fallback 并设置回 context
        if trace_id is None:
            trace_id = f'anonymous.{new_id(hyphenated=False)}'
            set_trace_id(trace_id)

        # 将 trace_id 添加到 LogRecord，供 Formatter 使用
        record.tid = trace_id

        return True
