"""请求级工作单元；仓库不自己 commit。

UnitOfWork 管理 Session 的生命周期和事务边界：
- 进入时创建 Session
- 退出时根据是否有异常决定 commit 或 rollback
- 最终关闭 Session，归还连接到池

同时支持同步和异步上下文管理器：
- with UnitOfWork()：同步
- async with UnitOfWork()：异步（推荐用于 FastAPI）

使用方式：
    # 同步
    with UnitOfWork() as uow:
        repo = UserRepo(uow.session)
        repo.save(user)
    # 自动 commit/rollback/close

    # 异步
    async with UnitOfWork() as uow:
        repo = UserRepo(uow.session)
        await repo.save(user)
    # 自动 commit/rollback/close
"""

from collections.abc import Awaitable
from collections.abc import Callable
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from boagent.core.infra.database.session import DatabaseManager


class UnitOfWork:
    """工作单元 - 管理事务边界。

    职责：
    - 创建和管理 Session 生命周期
    - 根据执行结果决定提交或回滚
    - 确保连接归还到连接池

    仓储从 UoW 获取 session，只负责读写，不调用 commit/rollback。

    同时支持同步和异步上下文管理器。
    """

    def __init__(self) -> None:
        """初始化工作单元。

        Session 在 __enter__ / __aenter__ 时创建，此处不创建。
        """
        self.session: Session | AsyncSession | None = None
        self._acommit_callbacks: list[Callable[[bool], Awaitable[None]]] = []

    def aon_commit(self, callback: Callable[[bool], Awaitable[None]]) -> None:
        """Register an async callback receiving the final transaction outcome."""
        self._acommit_callbacks.append(callback)

    @property
    def has_commit_callbacks(self) -> bool:
        """Return whether a transaction outcome callback is registered."""
        return bool(self._acommit_callbacks)

    async def _notify_commit_outcome(self, committed: bool) -> None:
        for callback in self._acommit_callbacks:
            await callback(committed)

    def __enter__(self) -> Self:
        """进入上下文（同步）：创建 Session。

        从连接池借用连接，开始数据库会话。

        Returns:
            Self: 返回自身，便于 with 语句使用
        """
        self.session = DatabaseManager.get_instance().create_session()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """退出上下文（同步）：提交或回滚，然后关闭。

        根据是否有异常决定：
        - 无异常：commit（确认事务）
        - 有异常：rollback（撤销事务）
        - 最终：close（归还连接到池）

        Args:
            exc_type: 异常类型（无异常时为 None）
            exc_val: 异常值
            exc_tb: 异常堆栈
        """
        if self.session is None:
            return

        try:
            if exc_type is None:
                # 无异常，提交事务
                self.session.commit()
            else:
                # 有异常，回滚事务
                self.session.rollback()
        finally:
            # 无论如何都要关闭 Session，归还连接
            self.session.close()

    async def __aenter__(self) -> Self:
        """进入异步上下文：创建 AsyncSession。

        从连接池借用连接，开始数据库会话。

        Returns:
            Self: 返回自身，便于 async with 语句使用
        """
        self.session = DatabaseManager.get_instance().acreate_session()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """退出异步上下文：提交或回滚，然后关闭。

        根据是否有异常决定：
        - 无异常：commit（确认事务）
        - 有异常：rollback（撤销事务）
        - 最终：close（归还连接到池）

        Args:
            exc_type: 异常类型（无异常时为 None）
            exc_val: 异常值
            exc_tb: 异常堆栈
        """
        if self.session is None:
            return

        try:
            if exc_type is None:
                # 无异常，提交事务
                await self.session.commit()
            else:
                # 有异常，回滚事务
                await self.session.rollback()
        finally:
            # 无论如何都要关闭 Session，归还连接
            await self.session.close()

    def commit(self) -> None:
        """手动提交事务（同步）。

        少数场景需要在 with 块内显式提交。
        大部分情况由 __exit__ 自动处理。
        """
        if self.session:
            self.session.commit()

    async def acommit(self) -> None:
        """手动提交事务（异步）。

        少数场景需要在 async with 块内显式提交。
        大部分情况由 __aexit__ 自动处理。
        """
        if self.session:
            await self.session.commit()

    def rollback(self) -> None:
        """手动回滚事务（同步）。

        少数场景需要在 with 块内显式回滚。
        大部分情况由 __exit__ 自动处理。
        """
        if self.session:
            self.session.rollback()

    async def arollback(self) -> None:
        """手动回滚事务（异步）。

        少数场景需要在 async with 块内显式回滚。
        大部分情况由 __aexit__ 自动处理。
        """
        if self.session:
            await self.session.rollback()
