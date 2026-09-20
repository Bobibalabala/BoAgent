"""请求追踪中间件。

为每个 HTTP 请求自动设置 trace_id，并在请求结束时清理。
"""

from fastapi import Request
from starlette.responses import Response

from boagent.core.common.ids import new_id
from boagent.core.logging import clear_trace_id
from boagent.core.logging import set_trace_id
from boagent.core.middleware.base import ModuleMiddlewareBase


class RequestTraceMiddleware(ModuleMiddlewareBase):
    """为每个请求设置 trace_id 并在结束时清理。

    - 请求到达时：设置 trace_id 为 request.{uuid}
    - 请求结束时：无论成功或异常，finally 块中清理 trace_id
    """

    async def before_request(self, request: Request) -> None:
        """请求到达时生成并设置 trace_id。

        Args:
            request: 请求对象
        """
        # 生成 trace_id
        trace_id = f'request.{new_id()}'

        # 设置到日志上下文
        set_trace_id(trace_id)

        # 同时设置到 request.state，供 HTTP 信封使用
        request.state.request_id = trace_id

    async def cleanup(self, request: Request) -> None:
        """请求结束时清理 trace_id。

        Args:
            request: 请求对象
        """
        clear_trace_id()

