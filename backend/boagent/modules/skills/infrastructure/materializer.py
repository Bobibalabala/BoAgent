"""Skill 文件从对象存储物化到本地目录。"""

from __future__ import annotations

import asyncio
from pathlib import Path
import shutil
import tempfile

from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.storage import S3Client
from boagent.modules.skills.domain.models import SkillStatus
from boagent.modules.skills.domain.models import normalize_skill_path
from boagent.modules.skills.infrastructure.orm import SkillORM
from boagent.modules.skills.infrastructure.repo import SkillRepository

_MAX_MATERIALIZED_FILES = 500
_MAX_MATERIALIZED_BYTES = 200 * 1024 * 1024


class SkillMaterializationService:
    """将 Skill 对象存储文件恢复为受控的本地目录。"""

    def __init__(
        self,
        session: AsyncSession,
        storage: S3Client,
        root: str | Path,
    ) -> None:
        """绑定数据库会话、对象存储客户端和本地根目录。"""
        self._skills = SkillRepository(session)
        self._storage = storage
        self._root = Path(root).resolve()
        self._lock = asyncio.Lock()

    @property
    def root(self) -> Path:
        """返回本地 Skill 根目录。"""
        return self._root

    async def asynchronize_all(self) -> None:
        """同步全部可用 Skill，并清理成功同步后的本地孤儿目录。"""
        async with self._lock:
            self._root.mkdir(parents=True, exist_ok=True)
            skills = [
                skill
                for skill in await self._skills.alist_all()
                if skill.status == SkillStatus.READY.value
            ]
            known_ids = {skill.skill_id for skill in skills}
            for skill in skills:
                await self._materialize_locked(skill)
            for child in self._root.iterdir():
                if child.name.startswith('.staging-') or child.name in known_ids:
                    continue
                self._remove_path(child)

    async def amaterialize(self, skill: SkillORM) -> Path:
        """完整物化一个 Skill，并返回其本地目录。"""
        async with self._lock:
            return await self._materialize_locked(skill)

    async def aremove(self, skill_id: str) -> None:
        """安全删除一个 Skill 的本地物化目录。"""
        async with self._lock:
            target = self._target_for(skill_id)
            if target.exists() or target.is_symlink():
                self._ensure_within_root(target)
                self._remove_path(target)

    def metadata_for(self, skill_id: str) -> tuple[str, str]:
        """从已物化的 SKILL.md 提取 frontmatter 元数据。"""
        skill_file = self.path_for(skill_id) / 'SKILL.md'
        from boagent.modules.skills.domain.validator import parse_skill_metadata

        return parse_skill_metadata(skill_file.read_bytes())

        """返回 Skill ID 对应的本地目录，不创建目录。"""
        target = self._target_for(skill_id)
        if target.exists():
            self._ensure_within_root(target)
        return target

    async def _materialize_locked(self, skill: SkillORM) -> Path:
        self._root.mkdir(parents=True, exist_ok=True)
        target = self._target_for(skill.skill_id)
        staging = Path(tempfile.mkdtemp(prefix='.staging-', dir=self._root))
        try:
            files = list(skill.files or [])
            if not files or len(files) > _MAX_MATERIALIZED_FILES:
                raise ValueError('invalid Skill materialization file count')
            total_size = 0
            seen_paths: set[str] = set()
            for entry in files:
                if not isinstance(entry, dict):
                    raise ValueError('invalid Skill file manifest entry')
                path = normalize_skill_path(str(entry['path']))
                if path in seen_paths:
                    raise ValueError('duplicate Skill file path')
                seen_paths.add(path)
                size = int(entry.get('size', 0))
                if size < 0:
                    raise ValueError('invalid Skill file size')
                total_size += size
                if total_size > _MAX_MATERIALIZED_BYTES:
                    raise ValueError('Skill materialization is too large')
                destination = (staging / path).resolve()
                self._ensure_within(staging, destination)
                destination.parent.mkdir(parents=True, exist_ok=True)
                content = await self._storage.aget(str(entry['object_key']))
                if len(content) != size:
                    raise ValueError('Skill file size does not match manifest')
                destination.write_bytes(content)
                destination.chmod(0o444)
            if 'SKILL.md' not in seen_paths:
                raise ValueError('materialized Skill must contain SKILL.md')
            for directory in sorted(staging.rglob('*'), key=lambda path: len(path.parts), reverse=True):
                if directory.is_dir() and not directory.is_symlink():
                    directory.chmod(0o555)
            self._replace_directory(staging, target)
            return target
        except Exception:
            self._remove_path(staging)
            raise

    def _target_for(self, skill_id: str) -> Path:
        if not skill_id or Path(skill_id).name != skill_id:
            raise ValueError('invalid Skill ID')
        target = self._root / skill_id
        self._ensure_within_root(target)
        return target

    def _ensure_within_root(self, path: Path) -> None:
        self._ensure_within(self._root, path.resolve())

    @staticmethod
    def _ensure_within(root: Path, path: Path) -> None:
        try:
            path.relative_to(root.resolve())
        except ValueError as exc:
            raise ValueError('Skill path escapes materialization root') from exc

    @staticmethod
    def _remove_path(path: Path) -> None:
        if path.is_symlink() or path.is_file():
            path.unlink(missing_ok=True)
        elif path.exists():
            for child in path.rglob('*'):
                if child.is_dir() and not child.is_symlink():
                    child.chmod(0o755)
                elif not child.is_symlink():
                    child.chmod(0o644)
            path.chmod(0o755)
            shutil.rmtree(path)

    def _replace_directory(self, staging: Path, target: Path) -> None:
        backup: Path | None = None
        if target.exists() or target.is_symlink():
            backup = target.with_name(f'.backup-{target.name}')
            self._remove_path(backup)
            target.rename(backup)
        try:
            staging.rename(target)
        except Exception:
            if backup is not None and not target.exists():
                backup.rename(target)
            raise
        finally:
            if backup is not None:
                self._remove_path(backup)


__all__ = ['SkillMaterializationService']
