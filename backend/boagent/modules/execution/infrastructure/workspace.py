"""Resolve Session workspace roots and safely expose their regular files."""

from dataclasses import dataclass
import mimetypes
from pathlib import Path
import re

from boagent.core.config.settings import settings

_MAX_WORKSPACE_FILES = 1000
_MAX_WORKSPACE_FILE_BYTES = 25 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class WorkspaceFile:
    """Safe display metadata for one regular workspace file."""

    path: str
    name: str
    size: int
    media_type: str
    modified_at: int


class WorkspaceFileService:
    """List and read regular files within one Session workspace."""

    def __init__(self, root: Path) -> None:
        self._root = root.resolve()

    def list_files(self) -> list[WorkspaceFile]:
        """Return bounded metadata for regular files, skipping symlinks."""
        if not self._root.is_dir():
            return []
        files: list[WorkspaceFile] = []
        try:
            candidates = self._root.rglob('*')
        except OSError:
            return []
        for candidate in candidates:
            if candidate.is_symlink() or not candidate.is_file():
                continue
            try:
                resolved = candidate.resolve()
                relative = resolved.relative_to(self._root)
                stat = candidate.stat()
            except (OSError, RuntimeError, ValueError):
                continue
            media_type = mimetypes.guess_type(candidate.name)[0] or 'application/octet-stream'
            files.append(WorkspaceFile(
                path=relative.as_posix(),
                name=candidate.name,
                size=stat.st_size,
                media_type=media_type,
                modified_at=int(stat.st_mtime * 1000),
            ))
            if len(files) >= _MAX_WORKSPACE_FILES:
                break
        return files

    def read_file(self, relative_path: str) -> tuple[WorkspaceFile, bytes]:
        """Read one bounded regular file after validating its workspace path."""
        if not relative_path or '\\x00' in relative_path:
            raise FileNotFoundError('workspace file not found')
        relative = Path(relative_path)
        if (
            relative.is_absolute()
            or '\\\\' in relative_path
            or any(part in {'', '.', '..'} for part in relative.parts)
        ):
            raise FileNotFoundError('workspace file not found')
        target = self._root / relative
        current = self._root
        for part in relative.parts:
            current = current / part
            if current.is_symlink():
                raise FileNotFoundError('workspace file not found')
        if not target.is_file():
            raise FileNotFoundError('workspace file not found')
        resolved = target.resolve()
        try:
            safe_relative = resolved.relative_to(self._root)
        except ValueError as exc:
            raise FileNotFoundError('workspace file not found') from exc
        stat = target.stat()
        if stat.st_size > _MAX_WORKSPACE_FILE_BYTES:
            raise ValueError('workspace file exceeds size limit')
        media_type = mimetypes.guess_type(target.name)[0] or 'application/octet-stream'
        metadata = WorkspaceFile(
            path=safe_relative.as_posix(),
            name=target.name,
            size=stat.st_size,
            media_type=media_type,
            modified_at=int(stat.st_mtime * 1000),
        )
        return metadata, target.read_bytes()


_IDENTIFIER = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$')


class WorkspacePathResolver:
    """Resolve Session roots below the configured workspace directory."""

    def __init__(
        self,
        ai_dir: str | Path | None = None,
        *,
        directory_name: str | None = None,
    ) -> None:
        root_name = directory_name or settings.workspace_dir
        self._root = Path(ai_dir if ai_dir is not None else settings.ai_dir).resolve() / root_name

    def resolve(
        self,
        user_id: str,
        agent_id: str,
        session_id: str,
    ) -> Path:
        """Validate identifiers and return the contained Session workspace path."""
        for identifier in (user_id, agent_id, session_id):
            if not _IDENTIFIER.fullmatch(identifier):
                raise ValueError('invalid workspace identifier')
        root = self._root.resolve()
        candidate = root / user_id / agent_id / session_id
        resolved = candidate.resolve()
        try:
            resolved.relative_to(root)
        except ValueError as exc:
            raise ValueError('workspace path escapes root') from exc
        if candidate.exists() and candidate.is_symlink():
            raise ValueError('workspace root cannot be a symlink')
        return candidate
