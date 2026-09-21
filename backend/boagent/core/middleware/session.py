"""会话中间件，管理请求级别的数据库事务。

请求开始时创建 UoW，结束时根据响应状态码决定提交或回滚。
"""

from fastapi import Request
from starlette.responses import Response

from boagent.core.middleware.base import ModuleMiddlewareBase


class SessionMiddleware(ModuleMiddlewareBase):
    """会话中间件，管理数据库 Unit of Work 生命周期。

    - 请求开始：创建 UoW 并存储在 request.state
    - 请求成功（2xx/3xx）：提交事务
    - 请求失败（4xx/5xx）或异常：回滚事务
    - 请求结束：关闭 UoW

    TODO: 依赖 `boagent.core.infra.database.UnitOfWork`，需等 UoW 实现后完善。
    """

    async def before_request(self, request: Request) -> None:
        """请求开始时创建 UoW。

        Args:
            request: 请求对象
        """
        # TODO: 等 core.infra.database.UnitOfWork 实现后，创建并存储到 request.state.uow
        pass

    async def after_response(self, request: Request, response: Response) -> None:
        """响应生成后，根据状态码决定提交或回滚。

        Args:
            request: 请求对象
            response: 响应对象
        """
        # TODO: 根据 response.status_code 判断：
        # - 2xx/3xx: await request.state.uow.commit()
        # - 4xx/5xx: await request.state.uow.rollback()
        pass

    async def cleanup(self, request: Request) -> None:
        """请求结束时关闭 UoW。

        Args:
            request: 请求对象
        """
        # TODO: await request.state.uow.close()
        pass

