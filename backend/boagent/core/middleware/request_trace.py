"""请求追踪中间件。

为每个 HTTP 请求自动设置 trace_id，并在请求结束时清理。
"""

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from boagent.core.logging import clear_trace_id
from boagent.core.logging import set_trace_id
from boagent.core.logging.context import new_id


class RequestTraceMiddleware(BaseHTTPMiddleware):
    """为每个请求设置 trace_id 并在结束时清理。

    - 请求到达时：设置 trace_id 为 request.{uuid}
    - 请求结束时：无论成功或异常，finally 块中清理 trace_id
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        """处理请求，设置和清理 trace_id。

        Args:
            request: FastAPI 请求对象
            call_next: 下一个中间件或路由处理器

        Returns:
            响应对象
        """
        # 设置 trace_id
        trace_id = f'request.{new_id()}'
        set_trace_id(trace_id)

        try:
            # 执行请求处理
            response = await call_next(request)
            return response
        finally:
            # 无论成功或异常，都清理 trace_id
            clear_trace_id()
