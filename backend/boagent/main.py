"""FastAPI 进程入口。"""

import logging

from fastapi import FastAPI
from fastapi import Request

from boagent.core.http.handlers import register_exception_handlers
from boagent.core.http.responses import Envelope
from boagent.core.http.responses import ok
from boagent.core.logging import set_trace_id
from boagent.core.logging import setup_logging
from boagent.core.logging.context import new_id
from boagent.core.middleware.request_trace import RequestTraceMiddleware

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Assemble middleware, exception handlers, and routers."""
    app = FastAPI(title='BoAgent')

    # 注册请求追踪中间件
    app.add_middleware(RequestTraceMiddleware)

    register_exception_handlers(app)

    @app.get('/health')
    def health(request: Request) -> Envelope:
        """Liveness probe; also the reference success envelope."""
        logger.info('Health check endpoint called')
        return ok(
            request,
            {'status': 'ok'},
        )

    return app


# 配置日志系统（在创建应用之前）
setup_logging()
set_trace_id(f'boot.{new_id()}')
logger.info('Initializing BoAgent application')

app = create_app()
logger.info('BoAgent application ready')
