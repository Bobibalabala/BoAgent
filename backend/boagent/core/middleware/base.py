"""模块中间件基类体系。

提供五个基类，支持模块级中间件的标准化实现：
- ModuleMiddlewareBase: 通用生命周期钩子
- AuditMiddlewareBase: 审计日志中间件
- PermissionMiddlewareBase: 权限检查中间件
- RateLimitMiddlewareBase: 限流中间件
- MetricsMiddlewareBase: 性能指标中间件
"""

import time
from abc import ABC
from abc import abstractmethod
from typing import Any

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response


class ModuleMiddlewareBase(BaseHTTPMiddleware, ABC):
    """模块中间件基类，提供标准生命周期钩子。

    所有模块中间件应继承此类，覆写需要的钩子方法。

    生命周期顺序：
    1. before_request(request) - 请求到达时
    2. call_next(request) - 执行下游处理
    3. after_response(request, response) - 响应生成后
    4. cleanup(request) - finally 块中清理（无论成功或异常）

    异常处理：
    - 如果下游抛异常，会调用 on_error(request, exc)
    - 无论成功或异常，cleanup(request) 总会执行
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        """标准中间件入口，编排生命周期钩子。

        Args:
            request: FastAPI 请求对象
            call_next: 下一个中间件或路由处理器

        Returns:
            响应对象
        """
        try:
            await self.before_request(request)
            response = await call_next(request)
            await self.after_response(request, response)
            return response
        except Exception as exc:
            return await self.on_error(request, exc)
        finally:
            await self.cleanup(request)

    async def before_request(self, request: Request) -> None:
        """请求到达时的钩子，在执行路由前调用。

        Args:
            request: 请求对象
        """
        pass

    async def after_response(self, request: Request, response: Response) -> None:
        """响应生成后的钩子，在返回响应前调用。

        Args:
            request: 请求对象
            response: 响应对象
        """
        pass

    async def on_error(self, request: Request, exc: Exception) -> Response:
        """异常处理钩子，下游抛异常时调用。

        默认实现：重新抛出异常，由全局异常处理器处理。
        子类可覆写以实现自定义错误处理。

        Args:
            request: 请求对象
            exc: 捕获的异常

        Returns:
            错误响应（如果子类要自己处理）

        Raises:
            Exception: 默认重新抛出原异常
        """
        raise exc

    async def cleanup(self, request: Request) -> None:
        """清理钩子，无论成功或异常都会执行。

        用于释放资源、清理上下文等。

        Args:
            request: 请求对象
        """
        pass


class AuditMiddlewareBase(ModuleMiddlewareBase, ABC):
    """审计日志中间件基类。

    自动记录请求开始时间，提供 collect_audit_data 抽象方法供子类实现。
    """

    async def before_request(self, request: Request) -> None:
        """记录审计开始时间。"""
        request.state.audit_start = time.time()

    @abstractmethod
    async def collect_audit_data(self, request: Request, response: Response) -> dict[str, Any]:
        """收集审计数据的抽象方法。

        子类必须实现，返回要记录的审计信息。

        Args:
            request: 请求对象
            response: 响应对象

        Returns:
            审计数据字典
        """
        pass

    async def after_response(self, request: Request, response: Response) -> None:
        """收集审计数据并记录。"""
        audit_data = await self.collect_audit_data(request, response)
        # TODO: 调用审计服务持久化审计数据
        # 当前只记录到日志
        from boagent.core.logging import get_logger
        logger = get_logger(__name__)
        logger.info('Audit', extra={'audit_data': audit_data})


class PermissionMiddlewareBase(ModuleMiddlewareBase, ABC):
    """权限检查中间件基类。

    在请求到达时检查权限，不通过则抛出异常。
    """

    @abstractmethod
    async def check_permission(self, request: Request) -> bool:
        """权限检查的抽象方法。

        子类必须实现，返回是否有权限。

        Args:
            request: 请求对象

        Returns:
            True 表示有权限，False 表示无权限
        """
        pass

    async def before_request(self, request: Request) -> None:
        """执行权限检查。"""
        has_permission = await self.check_permission(request)
        if not has_permission:
            from boagent.core.http.errors import AppError
            raise AppError(code=403, message='Permission denied')


class RateLimitMiddlewareBase(ModuleMiddlewareBase, ABC):
    """限流中间件基类。

    提供限流相关的标准方法，子类实现具体的限流策略。
    """

    @abstractmethod
    def get_rate_limit_key(self, request: Request) -> str:
        """获取限流键的抽象方法。

        子类必须实现，返回用于限流的唯一标识（如用户ID、IP等）。

        Args:
            request: 请求对象

        Returns:
            限流键字符串
        """
        pass

    @abstractmethod
    def get_rate_limit(self, request: Request) -> tuple[int, int]:
        """获取限流配置的抽象方法。

        子类必须实现，返回限流的次数和时间窗口。

        Args:
            request: 请求对象

        Returns:
            (最大次数, 时间窗口秒数)
        """
        pass

    async def check_rate_limit(self, request: Request) -> bool:
        """检查是否超过限流。

        默认实现：调用 get_rate_limit_key 和 get_rate_limit，
        然后通过 Redis 进行限流检查。

        Args:
            request: 请求对象

        Returns:
            True 表示未超限，False 表示已超限
        """
        key = self.get_rate_limit_key(request)
        max_count, window_seconds = self.get_rate_limit(request)

        # TODO: 实现基于 Redis 的限流检查
        # 当前占位实现，总是返回 True
        return True

    async def before_request(self, request: Request) -> None:
        """执行限流检查。"""
        is_allowed = await self.check_rate_limit(request)
        if not is_allowed:
            from boagent.core.http.errors import AppError
            raise AppError(code=429, message='Too many requests')


class MetricsMiddlewareBase(ModuleMiddlewareBase, ABC):
    """性能指标中间件基类。

    自动记录请求开始时间，提供 get_metric_tags 抽象方法供子类实现。
    """

    async def before_request(self, request: Request) -> None:
        """记录指标开始时间。"""
        request.state.metrics_start = time.time()

    @abstractmethod
    async def get_metric_tags(self, request: Request, response: Response) -> dict[str, str]:
        """获取指标标签的抽象方法。

        子类必须实现，返回要记录的指标标签。

        Args:
            request: 请求对象
            response: 响应对象

        Returns:
            指标标签字典
        """
        pass

    async def after_response(self, request: Request, response: Response) -> None:
        """收集性能指标并上报。"""
        duration = time.time() - request.state.metrics_start
        tags = await self.get_metric_tags(request, response)

        # TODO: 调用监控服务上报指标
        # 当前只记录到日志
        from boagent.core.logging import get_logger
        logger = get_logger(__name__)
        logger.info('Metrics', extra={
            'duration_seconds': duration,
            'tags': tags,
        })
