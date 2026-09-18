"""FastAPI 进程入口。"""

from fastapi import FastAPI
from fastapi import Request

from boagent.core.http.handlers import register_exception_handlers
from boagent.core.http.responses import Envelope
from boagent.core.http.responses import ok


def create_app() -> FastAPI:
    """Assemble middleware, exception handlers, and routers."""
    app = FastAPI(title='BoAgent')
    register_exception_handlers(app)

    @app.get('/health')
    def health(request: Request) -> Envelope:
        """Liveness probe; also the reference success envelope."""
        return ok(
            request,
            {'status': 'ok'},
        )

    return app


app = create_app()
