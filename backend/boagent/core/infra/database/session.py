"""引擎与 Session 工厂。

进程启动时创建全局引擎和 Session 工厂，内含连接池。
根据 database_url 自动识别 SQLite/MySQL 并应用对应配置。

DatabaseManager 同时提供同步和异步方法：
- startup() / astartup()：初始化引擎和连接池
- shutdown() / ashutdown()：关闭连接池
- create_session() / acreate_session()：创建 Session
- 异步方法以 'a' 开头命名
"""

from typing import Self

from sqlalchemy import Engine, create_engine
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.orm import Session, sessionmaker

from boagent.core.config.settings import settings


class DatabaseManager:
    """数据库管理器 - 管理引擎、连接池和 Session 工厂。

    单例模式，进程内唯一实例。
    同时支持同步和异步操作，异步方法以 'a' 开头。
    """

    _instance: "DatabaseManager | None" = None

    def __init__(self, database_url: str | None = None) -> None:
        """初始化数据库管理器。

        Args:
            database_url: 数据库连接 URL，默认从 settings 读取
        """
        self._database_url = database_url
        # 同步
        self._engine: Engine | None = None
        self._session_factory: sessionmaker[Session] | None = None
        # 异步
        self._async_engine: AsyncEngine | None = None
        self._async_session_factory: async_sessionmaker[AsyncSession] | None = None

    @classmethod
    def get_instance(cls) -> Self:
        """获取全局单例。

        懒加载，首次调用时创建实例。

        Returns:
            DatabaseManager: 全局数据库管理器实例
        """
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def startup(self) -> None:
        """启动（同步）：创建引擎和连接池。

        根据 database_url 识别数据库类型并应用对应配置：
        - SQLite：禁用连接池，check_same_thread=False
        - MySQL/PostgreSQL：启用连接池
          - pool_size=5：常驻连接数
          - max_overflow=10：峰值时额外创建数
          - pool_timeout=30：等待连接超时（秒）
          - pool_recycle=3600：回收连接时间
          - pool_pre_ping=True：使用前检查连接有效性

        由 main.py 的 startup 事件调用。
        """
        url = self._database_url if self._database_url else settings.database_url

        if url.startswith("sqlite"):
            # SQLite：单文件数据库，不需要连接池
            self._engine = create_engine(
                url,
                connect_args={"check_same_thread": False},  # 允许多线程访问
                poolclass=None,  # 禁用连接池
                echo=settings.debug,  # 开发时打印 SQL
            )
        else:
            # MySQL/PostgreSQL：使用连接池
            self._engine = create_engine(
                url,
                pool_size=5,  # 保持 5 个常驻连接
                max_overflow=10,  # 峰值时最多额外创建 10 个
                pool_timeout=30,  # 等待连接超时 30 秒
                pool_recycle=3600,  # 1 小时回收连接（防止 MySQL 8 小时超时）
                pool_pre_ping=True,  # 使用前检查连接有效性
                echo=settings.debug,
            )

        # 创建 Session 工厂
        self._session_factory = sessionmaker(
            bind=self._engine,
            expire_on_commit=False,  # commit 后对象不过期
        )

    async def astartup(self) -> None:
        """启动（异步）：创建异步引擎和连接池。

        URL 转换：同步 URL 转为异步驱动
        - sqlite:/// → sqlite+aiosqlite:///
        - mysql:// → mysql+aiomysql://
        - postgresql:// → postgresql+asyncpg://

        连接池配置同同步版本。
        推荐在 FastAPI 中使用。
        """
        url = self._database_url if self._database_url else settings.database_url

        # 转换为异步驱动 URL
        if url.startswith("sqlite"):
            if url.startswith('sqlite+aiosqlite://'):
                async_url = url
            else:
                async_url = url.replace('sqlite://', 'sqlite+aiosqlite://', 1)
            # SQLite：禁用连接池
            self._async_engine = create_async_engine(
                async_url,
                connect_args={"check_same_thread": False},
                poolclass=None,
                echo=settings.debug,
            )
        elif url.startswith('mysql'):
            if url.startswith('mysql+aiomysql://'):
                async_url = url
            elif url.startswith('mysql+pymysql://'):
                async_url = url.replace('mysql+pymysql://', 'mysql+aiomysql://', 1)
            else:
                async_url = url.replace('mysql://', 'mysql+aiomysql://', 1)
            self._async_engine = create_async_engine(
                async_url,
                pool_size=5,
                max_overflow=10,
                pool_timeout=30,
                pool_recycle=3600,
                pool_pre_ping=True,
                echo=settings.debug,
            )
        elif url.startswith('postgresql'):
            if url.startswith('postgresql+asyncpg://'):
                async_url = url
            else:
                async_url = url.replace('postgresql://', 'postgresql+asyncpg://', 1)
            self._async_engine = create_async_engine(
                async_url,
                pool_size=5,
                max_overflow=10,
                pool_timeout=30,
                pool_recycle=3600,
                pool_pre_ping=True,
                echo=settings.debug,
            )
        else:
            raise ValueError(f"不支持的数据库类型: {url}")

        # 创建异步 Session 工厂
        self._async_session_factory = async_sessionmaker(
            bind=self._async_engine,
            expire_on_commit=False,
        )

    def shutdown(self) -> None:
        """关闭（同步）：释放所有连接。

        由 main.py 的 shutdown 事件调用。
        """
        if self._engine:
            self._engine.dispose()
            self._engine = None
            self._session_factory = None

    async def ashutdown(self) -> None:
        """关闭（异步）：释放所有连接。"""
        if self._async_engine:
            await self._async_engine.dispose()
            self._async_engine = None
            self._async_session_factory = None

    def get_engine(self) -> Engine:
        """获取引擎实例（同步）。

        Returns:
            Engine: 数据库引擎

        Raises:
            RuntimeError: 如果未调用 startup() 初始化
        """
        if self._engine is None:
            raise RuntimeError(
                "DatabaseManager 未初始化（同步）。请先调用 startup() 方法。"
            )
        return self._engine

    def aget_engine(self) -> AsyncEngine:
        """获取引擎实例（异步）。

        Returns:
            AsyncEngine: 异步数据库引擎

        Raises:
            RuntimeError: 如果未调用 astartup() 初始化
        """
        if self._async_engine is None:
            raise RuntimeError(
                "DatabaseManager 未初始化（异步）。请先调用 astartup() 方法。"
            )
        return self._async_engine

    def create_session(self) -> Session:
        """创建新的 Session 实例（同步）。

        从连接池借用连接，供 UnitOfWork 使用。

        Returns:
            Session: 新的会话实例

        Raises:
            RuntimeError: 如果未调用 startup() 初始化
        """
        if self._session_factory is None:
            raise RuntimeError(
                "DatabaseManager 未初始化（同步）。请先调用 startup() 方法。"
            )
        return self._session_factory()

    def acreate_session(self) -> AsyncSession:
        """创建新的异步 Session 实例（异步）。

        从连接池借用连接，供 UnitOfWork 使用。

        Returns:
            AsyncSession: 新的异步会话实例

        Raises:
            RuntimeError: 如果未调用 astartup() 初始化
        """
        if self._async_session_factory is None:
            raise RuntimeError(
                "DatabaseManager 未初始化（异步）。请先调用 astartup() 方法。"
            )
        return self._async_session_factory()
