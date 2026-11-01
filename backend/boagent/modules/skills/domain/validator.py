"""Skill 包格式和压缩包安全校验。"""

from __future__ import annotations

import io
import posixpath
import zipfile
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import BinaryIO

import yaml

from boagent.modules.skills.domain.models import normalize_skill_path
from boagent.modules.skills.domain.models import validate_skill_name

MAX_ARCHIVE_BYTES = 50 * 1024 * 1024
MAX_EXTRACTED_BYTES = 200 * 1024 * 1024
MAX_FILE_COUNT = 500
MAX_PATH_DEPTH = 8


@dataclass(frozen=True, slots=True)
class SkillSourceFile:
    """待上传的 Skill 文件。"""

    path: str
    content: bytes
    content_type: str

    @property
    def size(self) -> int:
        """返回文件字节数。"""
        return len(self.content)


def validate_skill_files(files: dict[str, bytes]) -> tuple[str, str]:
    """校验文件集合并返回 frontmatter 中的名称和描述。"""
    normalized_files: dict[str, bytes] = {}
    for raw_path, content in files.items():
        path = normalize_skill_path(raw_path)
        if path in normalized_files:
            raise ValueError(f'duplicate skill file path: {path}')
        if len(PurePosixPath(path).parts) > MAX_PATH_DEPTH:
            raise ValueError('skill file path is too deep')
        normalized_files[path] = content
    if 'SKILL.md' not in normalized_files:
        raise ValueError('skill must contain SKILL.md')
    return _parse_skill_markdown(normalized_files['SKILL.md'])


def parse_skill_metadata(content: bytes) -> tuple[str, str]:
    """解析 SKILL.md frontmatter 的规范元数据。"""
    return _parse_skill_markdown(content)


def extract_zip(data: bytes | BinaryIO) -> list[SkillSourceFile]:
    """安全解压 ZIP 并返回规范化文件列表。"""
    if isinstance(data, bytes):
        if len(data) > MAX_ARCHIVE_BYTES:
            raise ValueError('skill archive is too large')
        stream = io.BytesIO(data)
    else:
        stream = data
    files: list[SkillSourceFile] = []
    total_size = 0
    with zipfile.ZipFile(stream) as archive:
        entries = archive.infolist()
        if len(entries) > MAX_FILE_COUNT:
            raise ValueError('skill archive contains too many files')
        for entry in entries:
            if entry.is_dir():
                continue
            _validate_zip_entry(entry)
            path = _archive_path(entry.filename)
            content = archive.read(entry)
            total_size += len(content)
            if total_size > MAX_EXTRACTED_BYTES:
                raise ValueError('extracted skill is too large')
            files.append(
                SkillSourceFile(
                    path=path,
                    content=content,
                    content_type=_content_type(path),
                ),
            )
    if not files:
        raise ValueError('skill archive is empty')
    root_files = _strip_single_root(files)
    validate_skill_files({file.path: file.content for file in root_files})
    return root_files


def build_template(name: str, description: str) -> list[SkillSourceFile]:
    """生成最小合法 Skill 模板。"""
    normalized_name = validate_skill_name(name)
    normalized_description = description.strip()
    if not normalized_description:
        raise ValueError('skill description is required')
    content = (
        f'---\nname: {normalized_name}\ndescription: {normalized_description}\n---\n\n'
        f'# {normalized_name}\n\n{normalized_description}\n'
    ).encode()
    validate_skill_files({'SKILL.md': content})
    return [
        SkillSourceFile('SKILL.md', content, 'text/markdown'),
        SkillSourceFile('references/.keep', b'', 'application/octet-stream'),
        SkillSourceFile('scripts/.keep', b'', 'application/octet-stream'),
        SkillSourceFile('assets/.keep', b'', 'application/octet-stream'),
    ]


def _parse_skill_markdown(content: bytes) -> tuple[str, str]:
    try:
        text = content.decode('utf-8')
    except UnicodeDecodeError as exc:
        raise ValueError('SKILL.md must be UTF-8') from exc
    if not text.startswith('---'):
        raise ValueError('SKILL.md frontmatter is required')
    parts = text.split('---', 2)
    if len(parts) != 3:
        raise ValueError('SKILL.md frontmatter is invalid')
    try:
        metadata = yaml.safe_load(parts[1])
    except yaml.YAMLError as exc:
        raise ValueError('SKILL.md frontmatter is invalid') from exc
    if not isinstance(metadata, dict):
        raise ValueError('SKILL.md frontmatter must be a mapping')
    name = metadata.get('name')
    description = metadata.get('description')
    if not isinstance(name, str) or not isinstance(description, str):
        raise ValueError('SKILL.md requires name and description')
    normalized_description = description.strip()
    if not normalized_description:
        raise ValueError('SKILL.md description is required')
    return validate_skill_name(name), normalized_description


def _validate_zip_entry(entry: zipfile.ZipInfo) -> None:
    filename = entry.filename.replace('\\', '/')
    if entry.flag_bits & 0x1:
        raise ValueError('encrypted skill archives are not supported')
    mode = (entry.external_attr >> 16) & 0xFFFF
    if mode & 0o170000 == 0o120000:
        raise ValueError('symbolic links are not allowed in skill archives')
    path = PurePosixPath(filename)
    if filename.startswith('/') or ':' in path.parts[0] or any(part in {'', '.', '..'} for part in path.parts):
        raise ValueError(f'invalid skill archive path: {entry.filename}')
    if len(path.parts) > MAX_PATH_DEPTH:
        raise ValueError('skill archive path is too deep')


def _archive_path(filename: str) -> str:
    normalized = posixpath.normpath(filename.replace('\\', '/')).lstrip('./')
    return normalize_skill_path(normalized)


def _strip_single_root(files: list[SkillSourceFile]) -> list[SkillSourceFile]:
    roots = {PurePosixPath(file.path).parts[0] for file in files}
    if len(roots) != 1 or 'SKILL.md' in roots:
        return files
    root = next(iter(roots))
    prefix = f'{root}/'
    return [
        SkillSourceFile(file.path.removeprefix(prefix), file.content, file.content_type)
        for file in files
    ]


def _content_type(path: str) -> str:
    if path.endswith('.md'):
        return 'text/markdown'
    if path.endswith('.json'):
        return 'application/json'
    if path.endswith('.py'):
        return 'text/x-python'
    return 'application/octet-stream'


__all__ = [
    'MAX_ARCHIVE_BYTES',
    'MAX_EXTRACTED_BYTES',
    'MAX_FILE_COUNT',
    'SkillSourceFile',
    'build_template',
    'extract_zip',
    'parse_skill_metadata',
    'validate_skill_files',
]
