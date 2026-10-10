"""当前日期和时间工具。"""

from pydantic import BaseModel

from boagent.core.aicore.tool import BaseAgentTool
from boagent.core.common.clock import now_iso


class TimeToolInput(BaseModel):
    """当前时间工具的空输入。"""

    model_config = {
        'extra': 'forbid',
    }


class TimeTool(BaseAgentTool):
    """返回当前 UTC 日期和时间。"""

    tool_id = 'tool.time.get_current_time'
    name = 'get_current_time'
    description = '获取当前 UTC 日期和时间，返回 ISO 8601 格式的时间。'
    args_schema = TimeToolInput

    def run(self) -> str:
        """返回当前 UTC 日期和时间。"""
        return now_iso()

    async def arun(self) -> str:
        """异步返回当前 UTC 日期和时间。"""
        return now_iso()


__all__ = [
    'TimeTool',
    'TimeToolInput',
]
