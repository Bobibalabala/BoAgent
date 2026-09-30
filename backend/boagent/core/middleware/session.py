"""请求级工作单元中间件。"""

from starlette.requests import Request
from starlette.types import ASGIApp
from starlette.types import Message
from starlette.types import Receive
from starlette.types import Scope
from starlette.types import Send

from boagent.core.infra.database import UnitOfWork


class SessionMiddleware:
    """为 HTTP 请求创建并收尾异步 UnitOfWork。"""

    def __init__(
        self,
        app: ASGIApp,
    ) -> None:
        self.app = app

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope['type'] != 'http':
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)
        uow = UnitOfWork()
        await uow.__aenter__()
        request.state.uow = uow
        response_status: int | None = None

        async def send_with_status(message: Message) -> None:
            nonlocal response_status
            if message['type'] == 'http.response.start':
                response_status = message['status']
            await send(message)

        try:
            await self.app(scope, receive, send_with_status)
            if response_status is not None and response_status < 400:
                await uow.acommit()
            else:
                await uow.arollback()
        except Exception:
            await uow.arollback()
            raise
        finally:
            if uow.session is not None:
                await uow.session.close()
