"""Skill 单表数据访问。"""

from sqlalchemy import func
from sqlalchemy import or_
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import BaseRepository
from boagent.modules.skills.infrastructure.orm import SkillORM


class SkillRepository(BaseRepository[SkillORM]):
    """封装 Skill 单表异步查询。"""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, SkillORM)

    async def aget_by_skill_id(self, skill_id: str) -> SkillORM | None:
        """按 Skill ID 查询。"""
        return await self.session.get(SkillORM, skill_id)

    async def alist_by_skill_ids(self, skill_ids: list[str]) -> list[SkillORM]:
        """按绑定顺序查询 Skill 元数据。"""
        if not skill_ids:
            return []
        result = await self.session.execute(
            select(SkillORM).where(SkillORM.skill_id.in_(skill_ids)),
        )
        records = {skill.skill_id: skill for skill in result.scalars().all()}
        return [records[skill_id] for skill_id in skill_ids if skill_id in records]

    async def alist_page(
        self,
        *,
        owner_id: str | None,
        keyword: str | None,
        page: int,
        page_size: int,
    ) -> tuple[list[SkillORM], int]:
        """按可见范围分页查询 Skill。"""
        conditions = [SkillORM.status != 2]
        if owner_id is not None:
            conditions.append(or_(SkillORM.owner_id == owner_id, SkillORM.is_public.is_(True)))
        normalized_keyword = keyword.strip() if keyword else ''
        if normalized_keyword:
            pattern = f'%{normalized_keyword}%'
            conditions.append(
                or_(
                    func.lower(SkillORM.name).like(pattern.lower()),
                    func.lower(SkillORM.description).like(pattern.lower()),
                ),
            )
        count_stmt = select(func.count()).select_from(SkillORM).where(*conditions)
        total = int((await self.session.execute(count_stmt)).scalar_one())
        stmt = (
            select(SkillORM)
            .where(*conditions)
            .order_by(SkillORM.name.asc(), SkillORM.skill_id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total


__all__ = ['SkillRepository']
