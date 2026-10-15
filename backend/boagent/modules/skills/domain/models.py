"""Skill 文件和对象存储领域规则。"""

from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass
from enum import IntEnum
from pathlib import PurePosixPath

DEFAULT_SKILL_BUCKET = 'boagent'
SKILL_OBJECT_PREFIX = 'skills'
_REQUIRED_SKILL_FILE = 'SKILL.md'
_NAME_PATTERN = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')


class SkillStatus(IntEnum):
    """Skill 生命周期状态；数值是持久化协议，不能复用或重排。"""

    DRAFT = 0
    READY = 1
    DELETING = 2
    INVALID = 3


@dataclass(frozen=True, slots=True)
class SkillFile:
    """Skill 文件的持久化清单项。"""

    path: str
    object_key: str
    size: int
    content_type: str

    def as_dict(self) -> dict[str, str | int]:
        """转换为 JSON 可序列化的文件清单项。"""
        return {
            'path': self.path,
            'object_key': self.object_key,
            'size': self.size,
            'content_type': self.content_type,
        }


def normalize_skill_path(path: str) -> str:
    """规范化并验证 Skill 内部相对路径。"""
    normalized = path.replace('\\', '/')
    if not normalized or normalized.startswith('/') or ':' in normalized.split('/')[0]:
        raise ValueError('skill file path must be relative')
    pure_path = PurePosixPath(normalized)
    if any(part in {'', '.', '..'} for part in pure_path.parts):
        raise ValueError(f'invalid skill file path: {path}')
    normalized = posixpath.normpath(str(pure_path))
    if normalized == '.' or normalized.startswith('../'):
        raise ValueError(f'invalid skill file path: {path}')
    return normalized


def build_skill_object_key(skill_id: str, path: str) -> str:
    """生成 Skill 文件的对象 Key。"""
    normalized_path = normalize_skill_path(path)
    if not skill_id:
        raise ValueError('skill_id is required')
    return f'{SKILL_OBJECT_PREFIX}/{skill_id}/{normalized_path}'


def validate_skill_name(name: str) -> str:
    """验证规范要求的 Skill 名称并返回去空格值。"""
    normalized = name.strip()
    if not _NAME_PATTERN.fullmatch(normalized) or len(normalized) > 64:
        raise ValueError('skill name must use lowercase letters, numbers, and hyphens')
    return normalized


__all__ = [
    'DEFAULT_SKILL_BUCKET',
    'SKILL_OBJECT_PREFIX',
    'SkillFile',
    'SkillStatus',
    'build_skill_object_key',
    'normalize_skill_path',
    'validate_skill_name',
]
