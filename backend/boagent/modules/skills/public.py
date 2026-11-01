"""Skill 模块对其它模块提供的运行时端口。"""

from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.storage import S3Client
from boagent.modules.skills.infrastructure.materializer import SkillMaterializationService
from boagent.modules.skills.infrastructure.orm import SkillORM
from boagent.modules.skills.infrastructure.repo import SkillRepository


class PublicSkillsCapability:
    """提供 Skill 本地物化能力，不暴露 Skill 管理编排。"""

    @classmethod
    async def asynchronize_all(
        cls,
        session: AsyncSession,
        storage: S3Client,
        root: str | Path,
    ) -> None:
        """从数据库清单全量恢复本地 Skill 目录。"""
        await SkillMaterializationService(session, storage, root).asynchronize_all()

    @classmethod
    async def amaterialize(
        cls,
        session: AsyncSession,
        storage: S3Client,
        root: str | Path,
        skill: SkillORM,
    ) -> Path:
        """物化一个 Skill 的完整本地目录。"""
        return await SkillMaterializationService(session, storage, root).amaterialize(skill)

    @classmethod
    async def aremove(
        cls,
        session: AsyncSession,
        storage: S3Client,
        root: str | Path,
        skill_id: str,
    ) -> None:
        """删除一个 Skill 的本地物化目录。"""
        await SkillMaterializationService(session, storage, root).aremove(skill_id)

    @classmethod
    async def alist_metadata(
        cls,
        session: AsyncSession,
        skill_ids: list[str],
    ) -> list[dict[str, str]]:
        """按绑定顺序返回可写入 Agent spec 的 Skill 元数据。"""
        records = await SkillRepository(session).alist_by_skill_ids(skill_ids)
        if len(records) != len(skill_ids):
            raise ValueError('bound Skill does not exist')
        return [
            {
                'skill_id': skill.skill_id,
                'name': skill.name,
                'description': skill.description,
                'instructions_file': f'/skills/{skill.skill_id}/SKILL.md',
            }
            for skill in records
        ]

    @classmethod
    def resolve_materialized(
        cls,
        root: str | Path,
        skill_ids: list[str],
    ) -> dict[str, Path]:
        """解析指定 Skill ID 到其已物化本地目录。"""
        base = Path(root).resolve()
        paths: dict[str, Path] = {}
        for skill_id in skill_ids:
            if not skill_id or Path(skill_id).name != skill_id:
                raise ValueError('invalid Skill ID')
            path = (base / skill_id).resolve()
            try:
                path.relative_to(base)
            except ValueError as exc:
                raise ValueError('Skill path escapes materialization root') from exc
            if not path.is_dir():
                raise FileNotFoundError(f'Skill materialization is missing: {skill_id}')
            paths[skill_id] = path
        return paths


__all__ = ['PublicSkillsCapability']
