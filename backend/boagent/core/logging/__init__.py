"""统一日志系统。

对外暴露最小化接口：
- setup_logging: 配置全局日志系统（进程启动时调用一次）
- set_trace_id: 手动设置 trace_id（CLI、后台任务、测试场景）
- get_trace_id: 获取当前 trace_id
- clear_trace_id: 清理当前 trace_id
"""

from boagent.core.logging.context import clear_trace_id
from boagent.core.logging.context import get_trace_id
from boagent.core.logging.context import set_trace_id
from boagent.core.logging.setup import setup_logging

__all__ = [
    'setup_logging',
    'set_trace_id',
    'get_trace_id',
    'clear_trace_id',
]
