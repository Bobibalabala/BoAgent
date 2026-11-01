"""Skill 管理应用服务。"""

from __future__ import annotations

from typing import BinaryIO

from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.common.clock import now_ms
from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import ForbiddenError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.infra.storage import S3Client
from boagent.modules.shared import PublicAgentsCapability
from boagent.modules.skills.domain.models import SkillStatus
from boagent.modules.skills.domain.models import build_skill_object_key
from boagent.modules.skills.domain.models import normalize_skill_path
from boagent.modules.skills.domain.models import validate_skill_name
from boagent.modules.skills.domain.validator import SkillSourceFile
from boagent.modules.skills.domain.validator import build_template
from boagent.modules.skills.domain.validator import extract_zip
from boagent.modules.skills.domain.validator import validate_skill_files
from boagent.modules.skills.infrastructure.materializer import SkillMaterializationService
from boagent.modules.skills.infrastructure.orm import SkillORM
from boagent.modules.skills.infrastructure.repo import SkillRepository

_SKILL_NOT_FOUND = 40440


class SkillService:
    """编排 Skill 元数据、文件和对象存储用例。"""

    def __init__(
        self,
        session: AsyncSession,
        storage: S3Client,
        materializer: SkillMaterializationService | None = None,
    ) -> None:
        """绑定请求会话、对象存储和本地物化器。"""
        self._session = session
        self._skills = SkillRepository(session)
        self._storage = storage
        self._materializer = materializer

    async def alist(
        self,
        *,
        actor_id: str,
        keyword: str | None,
        page: int,
        page_size: int,
    ) -> tuple[list[SkillORM], int]:
        """查询当前用户可见的 Skill。"""
        return await self._skills.alist_page(
            owner_id=actor_id,
            keyword=keyword,
            page=page,
            page_size=page_size,
        )

    async def aget(self, skill_id: str, *, actor_id: str) -> SkillORM:
        """按权限读取 Skill。"""
        skill = await self._get(skill_id)
        self._ensure_visible(skill, actor_id)
        return skill

    async def acreate_template(
        self,
        *,
        owner_id: str,
        name: str,
        description: str,
        is_public: bool,
    ) -> SkillORM:
        """创建模板 Skill。"""
        files = build_template(name, description)
        return await self._create_from_files(
            owner_id=owner_id,
            name=validate_skill_name(name),
            description=description.strip(),
            is_public=is_public,
            files=files,
        )

    async def acreate_draft(
        self,
        *,
        owner_id: str,
        files: list[SkillSourceFile],
        is_public: bool,
    ) -> SkillORM:
        """保存前端编辑的完整草稿并创建 Skill。"""
        name, description = validate_skill_files({file.path: file.content for file in files})
        return await self._create_from_files(
            owner_id=owner_id,
            name=name,
            description=description,
            is_public=is_public,
            files=files,
        )

    async def acreate_zip(
        self,
        *,
        owner_id: str,
        data: bytes | BinaryIO,
        is_public: bool,
    ) -> SkillORM:
        """从 ZIP 创建 Skill。"""
        files = extract_zip(data)
        name, description = validate_skill_files({file.path: file.content for file in files})
        return await self._create_from_files(
            owner_id=owner_id,
            name=name,
            description=description,
            is_public=is_public,
            files=files,
        )

    async def aget_file(
        self,
        skill_id: str,
        path: str,
        *,
        actor_id: str,
    ) -> tuple[SkillORM, dict[str, object], bytes]:
        """读取 Skill 文件内容。"""
        skill = await self.aget(skill_id, actor_id=actor_id)
        file_entry = next((file for file in skill.files or [] if file['path'] == path), None)
        if file_entry is None:
            raise NotFoundError('skill file not found', code=40441)
        return skill, file_entry, await self._storage.aget(str(file_entry['object_key']))

    async def aupsert_file(
        self,
        skill_id: str,
        path: str,
        content: bytes,
        content_type: str,
        *,
        actor_id: str,
    ) -> SkillORM:
        """创建或替换 Skill 文件。"""
        skill = await self._get(skill_id)
        self._ensure_owner(skill, actor_id)
        path = normalize_skill_path(path)
        metadata: tuple[str, str] | None = None
        if path == 'SKILL.md' or any(file['path'] == 'SKILL.md' for file in skill.files or []):
            candidate = {
                str(file['path']): content if file['path'] == path else await self._storage.aget(str(file['object_key']))
                for file in skill.files or []
            }
            candidate[path] = content
            metadata = validate_skill_files(candidate)
        object_key = build_skill_object_key(skill_id, path)
        await self._storage.aput(object_key, content, content_type)
        files = [file for file in skill.files or [] if file['path'] != path]
        files.append({
            'path': path,
            'object_key': object_key,
            'size': len(content),
            'content_type': content_type,
        })
        skill.files = files
        if metadata is not None:
            skill.name, skill.description = metadata
        skill.updated_at = now_ms()
        await self._amaterialize(skill)
        return skill

    async def adelete_file(self, skill_id: str, path: str, *, actor_id: str) -> SkillORM:
        """删除 Skill 文件，但保留必需的 SKILL.md。"""
        skill = await self._get(skill_id)
        self._ensure_owner(skill, actor_id)
        path = normalize_skill_path(path)
        if path == 'SKILL.md':
            raise ConflictError('SKILL.md cannot be deleted', code=40941)
        files = [file for file in skill.files or [] if file['path'] != path]
        if len(files) == len(skill.files or []):
            raise NotFoundError('skill file not found', code=40441)
        old_file = next(file for file in skill.files if file['path'] == path)
        await self._storage.adelete(str(old_file['object_key']))
        skill.files = files
        skill.updated_at = now_ms()
        await self._amaterialize(skill)
        return skill

    async def aset_visibility(self, skill_id: str, is_public: bool, *, actor_id: str) -> SkillORM:
        """修改 Skill 可见性。"""
        skill = await self._get(skill_id)
        self._ensure_owner(skill, actor_id)
        if bool(skill.is_public) and not is_public and await PublicAgentsCapability.ais_skill_referenced(
            self._session,
            skill_id,
        ):
            raise ConflictError('referenced skill cannot become private', code=40942)
        skill.is_public = is_public
        skill.updated_at = now_ms()
        return skill

    async def adelete(self, skill_id: str, *, actor_id: str) -> None:
        """删除未被引用的 Skill 及其对象。"""
        skill = await self._get(skill_id)
        self._ensure_owner(skill, actor_id)
        if await PublicAgentsCapability.ais_skill_referenced(self._session, skill_id):
            raise ConflictError('referenced skill cannot be deleted', code=40943)
        skill.status = SkillStatus.DELETING.value
        for file in skill.files or []:
            await self._storage.adelete(str(file['object_key']))
        await self._skills.adelete(skill)
        await self._aremove(skill.skill_id)

    async def _amaterialize(self, skill: SkillORM) -> None:
        """在配置了物化器时刷新 Skill 本地目录。"""
        if self._materializer is not None:
            await self._materializer.amaterialize(skill)

    async def _aremove(self, skill_id: str) -> None:
        """在配置了物化器时删除 Skill 本地目录。"""
        if self._materializer is not None:
            await self._materializer.aremove(skill_id)

    async def _create_from_files(
        self,
        *,
        owner_id: str,
        name: str,
        description: str,
        is_public: bool,
        files: list[SkillSourceFile],
    ) -> SkillORM:
        skill_id = new_id('skill')
        uploaded_keys: list[str] = []
        try:
            manifest: list[dict[str, object]] = []
            for file in files:
                object_key = build_skill_object_key(skill_id, file.path)
                await self._storage.aput(object_key, file.content, file.content_type)
                uploaded_keys.append(object_key)
                manifest.append({
                    'path': file.path,
                    'object_key': object_key,
                    'size': file.size,
                    'content_type': file.content_type,
                })
            timestamp = now_ms()
            skill = SkillORM(
                skill_id=skill_id,
                owner_id=owner_id,
                name=name,
                description=description,
                is_public=is_public,
                status=SkillStatus.READY.value,
                files=manifest,
                created_at=timestamp,
                updated_at=timestamp,
            )
            await self._skills.asave(skill)
            await self._amaterialize(skill)
            return skill
        except Exception:
            for object_key in uploaded_keys:
                try:
                    await self._storage.adelete(object_key)
                except Exception:
                    pass
            raise

    async def _get(self, skill_id: str) -> SkillORM:
        skill = await self._skills.aget_by_skill_id(skill_id)
        if skill is None or skill.status == SkillStatus.DELETING.value:
            raise NotFoundError('skill not found', code=_SKILL_NOT_FOUND)
        return skill

    @staticmethod
    def _ensure_visible(skill: SkillORM, actor_id: str) -> None:
        if skill.owner_id != actor_id and not skill.is_public:
            raise ForbiddenError('private skill is not accessible')

    @staticmethod
    def _ensure_owner(skill: SkillORM, actor_id: str) -> None:
        if skill.owner_id != actor_id:
            raise ForbiddenError('only skill owner can manage it')


__all__ = ['SkillService']
