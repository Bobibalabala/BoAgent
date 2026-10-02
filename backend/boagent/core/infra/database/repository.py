"""仓储基类 - 规范数据库操作。

整洁架构下，仓储负责领域对象和数据表的映射，不包含业务逻辑。

规范：
1. 仓储只操作单一聚合根
2. 不跨表查询（JOIN）
3. 不包含业务规则
4. 不调用其它仓储
5. 不调用 commit/rollback

BaseRepository 同时支持同步和异步操作，异步方法以 'a' 开头。
"""

from collections.abc import Sequence
from typing import Generic
from typing import Type
from typing import TypeVar

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

T = TypeVar("T")


class BaseRepository(Generic[T]):
    """仓储基类 - 封装标准数据库操作。

    职责：
    - 提供标准 CRUD 操作（同步和异步）
    - 规范查询方式（只用 select()）
    - 确保不调用 commit
    - 单一聚合根原则

    异步方法以 'a' 开头命名。

    使用方式：
        # 同步
        class UserRepository(BaseRepository[UserORM]):
            def __init__(self, session: Session):
                super().__init__(session, UserORM)

            def get_by_email(self, email: str) -> UserORM | None:
                stmt = select(UserORM).where(UserORM.email == email)
                return self.session.scalar(stmt)

        # 异步
        class UserRepository(BaseRepository[UserORM]):
            def __init__(self, session: AsyncSession):
                super().__init__(session, UserORM)

            async def aget_by_email(self, email: str) -> UserORM | None:
                stmt = select(UserORM).where(UserORM.email == email)
                result = await self.session.execute(stmt)
                return result.scalar_one_or_none()
    """

    def __init__(self, session: Session | AsyncSession, model: Type[T]):
        """初始化仓储。

        Args:
            session: 数据库会话（从 UoW 注入，可以是同步或异步）
            model: ORM 模型类
        """
        self.session = session
        self.model = model

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 单对象操作（同步）
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def get_by_id(self, id: str) -> T | None:
        """根据 ID 获取对象（同步）。

        Args:
            id: 主键 ID

        Returns:
            找到返回对象，否则返回 None
        """
        return self.session.get(self.model, id)

    def save(self, entity: T) -> T:
        """保存对象（同步）- 新增或更新。

        Args:
            entity: 领域对象

        Returns:
            保存后的对象（含生成的 ID）
        """
        self.session.add(entity)
        self.session.flush()  # 立即执行 SQL，获取生成的 ID
        return entity

    def delete(self, entity: T) -> None:
        """删除对象（同步）。

        Args:
            entity: 要删除的对象
        """
        self.session.delete(entity)

    def delete_by_id(self, id: str) -> bool:
        """根据 ID 删除对象（同步）。

        Args:
            id: 主键 ID

        Returns:
            删除成功返回 True，对象不存在返回 False
        """
        entity = self.get_by_id(id)
        if entity:
            self.delete(entity)
            return True
        return False

    def exists(self, id: str) -> bool:
        """检查对象是否存在（同步）。

        Args:
            id: 主键 ID

        Returns:
            存在返回 True，否则返回 False
        """
        return self.get_by_id(id) is not None

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 集合操作（同步）
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def list_by_ids(self, ids: Sequence[str]) -> list[T]:
        """批量获取对象（同步）。

        Args:
            ids: ID 列表

        Returns:
            对象列表（顺序可能和输入不一致）
        """
        if not ids:
            return []
        stmt = select(self.model).where(self.model.id.in_(ids))
        return list(self.session.scalars(stmt).all())

    def list_all(self, limit: int | None = None) -> list[T]:
        """获取所有对象（同步）。

        Args:
            limit: 最多返回多少条，None 表示不限制

        Returns:
            对象列表
        """
        stmt = select(self.model)
        if limit:
            stmt = stmt.limit(limit)
        return list(self.session.scalars(stmt).all())

    def count(self) -> int:
        """统计对象数量（同步）。

        Returns:
            对象总数
        """
        stmt = select(func.count()).select_from(self.model)
        return self.session.scalar(stmt) or 0

    def delete_all(self) -> int:
        """删除所有对象（同步）。

        ⚠️ 危险操作，通常只在测试中使用。
        ⚠️ 实现已注释，避免意外删除。需要使用时请取消注释。

        Returns:
            删除的对象数量
        """
        raise NotImplementedError(
            "delete_all() 已禁用以防止意外删除。"
            "如需使用，请在 repository.py 中取消注释实现代码。"
        )
        # stmt = delete(self.model)
        # result = self.session.execute(stmt)
        # return result.rowcount

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 单对象操作（异步）
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    async def aget_by_id(self, id: str) -> T | None:
        """根据 ID 获取对象（异步）。

        Args:
            id: 主键 ID

        Returns:
            找到返回对象，否则返回 None
        """
        return await self.session.get(self.model, id)

    async def asave(self, entity: T) -> T:
        """保存对象（异步）- 新增或更新。

        Args:
            entity: 领域对象

        Returns:
            保存后的对象（含生成的 ID）
        """
        self.session.add(entity)
        await self.session.flush()  # 立即执行 SQL，获取生成的 ID
        return entity

    async def adelete(self, entity: T) -> None:
        """删除对象（异步）。

        Args:
            entity: 要删除的对象
        """
        await self.session.delete(entity)

    async def adelete_by_id(self, id: str) -> bool:
        """根据 ID 删除对象（异步）。

        Args:
            id: 主键 ID

        Returns:
            删除成功返回 True，对象不存在返回 False
        """
        entity = await self.aget_by_id(id)
        if entity:
            await self.adelete(entity)
            return True
        return False

    async def aexists(self, id: str) -> bool:
        """检查对象是否存在（异步）。

        Args:
            id: 主键 ID

        Returns:
            存在返回 True，否则返回 False
        """
        entity = await self.aget_by_id(id)
        return entity is not None

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 集合操作（异步）
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    async def alist_by_ids(self, ids: Sequence[str]) -> list[T]:
        """批量获取对象（异步）。

        Args:
            ids: ID 列表

        Returns:
            对象列表
        """
        if not ids:
            return []
        stmt = select(self.model).where(self.model.id.in_(ids))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    def keyword_condition(
        keyword: str | None,
        fields: Sequence[InstrumentedAttribute[str]],
    ) -> ColumnElement[bool] | None:
        """构造跨多个字符串字段的大小写不敏感模糊查询条件。"""
        normalized = keyword.strip() if keyword else ''
        if not normalized or not fields:
            return None
        pattern = f'%{normalized}%'
        return or_(*(field.ilike(pattern) for field in fields))

    async def alist_by_keyword(
        self,
        keyword: str | None,
        fields: Sequence[InstrumentedAttribute[str]],
    ) -> list[T]:
        """按多个字符串字段执行大小写不敏感模糊查询。"""
        stmt = select(self.model)
        condition = self.keyword_condition(keyword, fields)
        if condition is not None:
            stmt = stmt.where(condition)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def alist_all(self, limit: int | None = None) -> list[T]:
        """获取所有对象（异步）。

        Args:
            limit: 最多返回多少条，None 表示不限制

        Returns:
            对象列表
        """
        stmt = select(self.model)
        if limit:
            stmt = stmt.limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def acount(self) -> int:
        """统计对象数量（异步）。

        Returns:
            对象总数
        """
        stmt = select(func.count()).select_from(self.model)
        result = await self.session.execute(stmt)
        return result.scalar() or 0

    async def adelete_all(self) -> int:
        """删除所有对象（异步）。

        ⚠️ 危险操作，通常只在测试中使用。
        ⚠️ 实现已注释，避免意外删除。需要使用时请取消注释。

        Returns:
            删除的对象数量
        """
        raise NotImplementedError(
            "adelete_all() 已禁用以防止意外删除。"
            "如需使用，请在 repository.py 中取消注释实现代码。"
        )
        # stmt = delete(self.model)
        # result = await self.session.execute(stmt)
        # return result.rowcount
