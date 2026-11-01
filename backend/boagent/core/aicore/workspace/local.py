"""Local Session workspace capability implementation."""

import os
import tempfile
from collections.abc import Mapping
from pathlib import Path

from deepagents.backends.composite import CompositeBackend
from deepagents.backends.filesystem import FilesystemBackend
from deepagents.backends.protocol import BackendProtocol
from deepagents.backends.protocol import EditResult
from deepagents.backends.protocol import GlobResult
from deepagents.backends.protocol import GrepResult
from deepagents.backends.protocol import LsResult
from deepagents.backends.protocol import ReadResult
from deepagents.backends.protocol import WriteResult
from langchain_core.tools import StructuredTool
from pydantic import BaseModel
from pydantic import Field

from boagent.core.aicore.workspace.protocol import WorkspaceRuntime

_ALLOWED_TOOLS = ['ls', 'read_file', 'write_file', 'edit_file', 'glob', 'grep']


class _PathInput(BaseModel):
    path: str = Field(default='/', max_length=4096)


class _FileInput(BaseModel):
    file_path: str = Field(max_length=4096)


class _ReadInput(_FileInput):
    offset: int = 0
    limit: int = 2000


class _WriteInput(_FileInput):
    content: str = Field(max_length=1_000_000)


class _EditInput(_FileInput):
    old_string: str = Field(max_length=1_000_000)
    new_string: str = Field(max_length=1_000_000)
    replace_all: bool = False


class _GlobInput(BaseModel):
    pattern: str = Field(max_length=4096)
    path: str = Field(default='/', max_length=4096)


class _GrepInput(_GlobInput):
    pattern: str = Field(max_length=4096, description='Literal text to search for')
    glob: str | None = Field(default=None, max_length=4096)
    max_count: int = Field(default=1000, ge=1, le=5000)


class _ReadOnlyBackend(BackendProtocol):
    """Wrap a filesystem backend and reject all mutating operations."""

    def __init__(self, backend: BackendProtocol) -> None:
        self._backend = backend

    def ls(self, path: str) -> LsResult:
        return self._backend.ls(path)

    def read(self, file_path: str, offset: int = 0, limit: int = 2000) -> ReadResult:
        return self._backend.read(file_path, offset=offset, limit=limit)

    def glob(self, pattern: str, path: str | None = None) -> GlobResult:
        return self._backend.glob(pattern, path)

    def grep(
        self,
        pattern: str,
        path: str | None = None,
        glob: str | None = None,
        *,
        max_count: int | None = None,
    ) -> GrepResult:
        return self._backend.grep(pattern, path, glob, max_count=max_count)

    def write(self, file_path: str, content: str) -> WriteResult:
        return WriteResult(error='Skill files are read-only')

    def edit(
        self,
        file_path: str,
        old_string: str,
        new_string: str,
        replace_all: bool = False,
    ) -> EditResult:
        return EditResult(error='Skill files are read-only')


class _DenyBackend(BackendProtocol):
    """Reject ordinary workspace access when no Session root is enabled."""

    def ls(self, path: str) -> LsResult:
        return LsResult(error='Session workspace is disabled')

    def read(self, file_path: str, offset: int = 0, limit: int = 2000) -> ReadResult:
        return ReadResult(error='Session workspace is disabled')

    def glob(self, pattern: str, path: str | None = None) -> GlobResult:
        return GlobResult(error='Session workspace is disabled')

    def grep(
        self,
        pattern: str,
        path: str | None = None,
        glob: str | None = None,
        *,
        max_count: int | None = None,
    ) -> GrepResult:
        return GrepResult(error='Session workspace is disabled')

    def write(self, file_path: str, content: str) -> WriteResult:
        return WriteResult(error='Session workspace is disabled')

    def edit(
        self,
        file_path: str,
        old_string: str,
        new_string: str,
        replace_all: bool = False,
    ) -> EditResult:
        return EditResult(error='Session workspace is disabled')


class _SkillIndexBackend(BackendProtocol):
    """List only Skill directories authorized for one Agent."""

    def __init__(self, skill_ids: list[str]) -> None:
        self._skill_ids = skill_ids

    def ls(self, path: str) -> LsResult:
        if path != '/':
            return LsResult(error='Skill directory not found')
        return LsResult(entries=[
            {
                'path': f'/{skill_id}/',
                'is_dir': True,
                'size': 0,
                'modified_at': '',
            }
            for skill_id in self._skill_ids
        ])

    def read(self, file_path: str, offset: int = 0, limit: int = 2000) -> ReadResult:
        return ReadResult(error='Skill file not found')

    def glob(self, pattern: str, path: str | None = None) -> GlobResult:
        return GlobResult(matches=[])

    def grep(
        self,
        pattern: str,
        path: str | None = None,
        glob: str | None = None,
        *,
        max_count: int | None = None,
    ) -> GrepResult:
        return GrepResult(matches=[])

    def write(self, file_path: str, content: str) -> WriteResult:
        return WriteResult(error='Skill files are read-only')

    def edit(
        self,
        file_path: str,
        old_string: str,
        new_string: str,
        replace_all: bool = False,
    ) -> EditResult:
        return EditResult(error='Skill files are read-only')


class LocalWorkspace(WorkspaceRuntime):
    """Provide bounded file capabilities for one already-resolved workspace root."""

    def __init__(
        self,
        root: str | Path | None,
        skill_roots: Mapping[str, str | Path] | None = None,
    ) -> None:
        self._root = Path(root).resolve() if root is not None else None
        if self._root is not None:
            self._root.mkdir(parents=True, exist_ok=True)
        self._skill_roots = {
            skill_id: Path(path).resolve()
            for skill_id, path in (skill_roots or {}).items()
        }
        self._validate_skill_roots()
        if self._root is None:
            self._backend: BackendProtocol = _DenyBackend()
        else:
            self._backend = FilesystemBackend(root_dir=self._root, virtual_mode=True)
        self._skill_backends = {
            skill_id: FilesystemBackend(root_dir=path, virtual_mode=True)
            for skill_id, path in self._skill_roots.items()
        }
        routes: dict[str, BackendProtocol] = {
            f'/skills/{skill_id}/': _ReadOnlyBackend(backend)
            for skill_id, backend in self._skill_backends.items()
        }
        routes['/skills/'] = _SkillIndexBackend(list(self._skill_roots))
        self._composite_backend: BackendProtocol = CompositeBackend(
            default=self._backend,
            routes=routes,
        )

    @property
    def root(self) -> str:
        """Return the host root used by the isolated backend."""
        return str(self._root) if self._root is not None else ''

    def create_react_tools(self) -> list[object]:
        """Create LangChain tools that call the confined local backend."""
        return [
            StructuredTool.from_function(
                self._ls,
                name='workspace_ls',
                description='List files in the Session workspace and bound read-only Skills under /skills/.',
                args_schema=_PathInput,
            ),
            StructuredTool.from_function(
                self._read,
                name='workspace_read_file',
                description='Read a file in the Session workspace or a bound Skill under /skills/.',
                args_schema=_ReadInput,
            ),
            StructuredTool.from_function(
                self._glob,
                name='workspace_glob',
                description='Find files in the Session workspace and bound Skills.',
                args_schema=_GlobInput,
            ),
            StructuredTool.from_function(
                self._grep,
                name='workspace_grep',
                description='Search text in the Session workspace and bound Skills.',
                args_schema=_GrepInput,
            ),
            StructuredTool.from_function(
                self._write,
                name='workspace_write_file',
                description='Create or overwrite a Session workspace file; bound Skills are read-only.',
                args_schema=_WriteInput,
            ),
            StructuredTool.from_function(
                self._edit,
                name='workspace_edit_file',
                description='Edit a Session workspace file; bound Skills are read-only.',
                args_schema=_EditInput,
            ),
        ]

    def create_planning_middleware(self) -> object:
        """Create the locked DeepAgents filesystem tool allowlist."""
        from deepagents.middleware.filesystem import FilesystemMiddleware

        return FilesystemMiddleware(backend=self._composite_backend, tools=_ALLOWED_TOOLS)

    def _ls(self, path: str = '/') -> LsResult:
        try:
            self._resolve(path)
        except (OSError, RuntimeError, ValueError) as exc:
            return LsResult(error=f'Error listing workspace: {type(exc).__name__}')
        return self._composite_backend.ls('/skills/' if path == '/skills' else path)

    def _read(self, file_path: str, offset: int = 0, limit: int = 2000) -> ReadResult:
        try:
            self._resolve(file_path)
        except (OSError, RuntimeError, ValueError) as exc:
            return ReadResult(error=f'Error reading workspace file: {type(exc).__name__}')
        return self._composite_backend.read(file_path, offset=offset, limit=min(limit, 2000))

    def _glob(self, pattern: str, path: str = '/') -> GlobResult:
        try:
            self._resolve(path)
        except (OSError, RuntimeError, ValueError) as exc:
            return GlobResult(error=f'Error searching workspace: {type(exc).__name__}')
        return self._composite_backend.glob(pattern, path)

    def _grep(
        self,
        pattern: str,
        path: str = '/',
        glob: str | None = None,
        max_count: int = 1000,
    ) -> GrepResult:
        try:
            self._resolve(path)
        except (OSError, RuntimeError, ValueError) as exc:
            return GrepResult(error=f'Error searching workspace: {type(exc).__name__}')
        return self._composite_backend.grep(
            pattern,
            path,
            glob,
            max_count=min(max_count, 5000),
        )

    def _resolve(self, path: str) -> Path:
        if path == '/skills' or path == '/skills/':
            return self._root / 'skills'
        if path.startswith('/skills/'):
            skill_id, relative = self._skill_path(path)
            root = self._skill_roots[skill_id]
            resolved = (root / relative).resolve()
            try:
                resolved.relative_to(root)
            except ValueError as exc:
                raise ValueError('Skill path escapes root') from exc
            return resolved
        resolved = self._backend._resolve_path(path) if isinstance(
            self._backend,
            FilesystemBackend,
        ) else Path(path)
        if self._root is None:
            raise ValueError('Session workspace is disabled')
        try:
            resolved.relative_to(self._root)
        except ValueError as exc:
            raise ValueError('workspace path escapes root') from exc
        return resolved

    def _skill_path(self, path: str) -> tuple[str, Path]:
        parts = path.split('/')
        if len(parts) < 3 or parts[1] != 'skills' or parts[2] not in self._skill_roots:
            raise ValueError('Skill is not bound to this workspace')
        relative = Path(*parts[3:]) if len(parts) > 3 else Path('.')
        if any(part in {'', '.', '..'} for part in relative.parts if part != '.'):
            raise ValueError('invalid Skill path')
        return parts[2], relative

    def _validate_skill_roots(self) -> None:
        for skill_id, path in self._skill_roots.items():
            if not skill_id or Path(skill_id).name != skill_id or not path.is_dir():
                raise ValueError(f'invalid Skill materialization: {skill_id}')
            if path.is_symlink():
                raise ValueError(f'Skill materialization root is a symlink: {skill_id}')

    def _write(self, file_path: str, content: str) -> WriteResult:
        if file_path == '/skills' or file_path.startswith('/skills/'):
            return WriteResult(error='Skill files are read-only')
        return self._atomic_write(file_path, content)

    def _edit(
        self,
        file_path: str,
        old_string: str,
        new_string: str,
        replace_all: bool = False,
    ) -> EditResult:
        if file_path == '/skills' or file_path.startswith('/skills/'):
            return EditResult(error='Skill files are read-only')
        return self._composite_backend.edit(file_path, old_string, new_string, replace_all)

    def _atomic_write(self, file_path: str, content: str) -> WriteResult:
        try:
            target = self._resolve(file_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            descriptor, temporary_name = tempfile.mkstemp(dir=target.parent, prefix='.workspace-')
            temporary = Path(temporary_name)
            try:
                with os.fdopen(descriptor, 'w', encoding='utf-8', newline='') as stream:
                    stream.write(content)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, target)
            finally:
                temporary.unlink(missing_ok=True)
            return WriteResult(path=file_path)
        except (OSError, RuntimeError, ValueError) as exc:
            return WriteResult(error=f'Error writing file: {type(exc).__name__}')

    @staticmethod
    def denied_operation(name: str) -> str:
        if name in {'delete', 'execute', 'shell', 'run_command'}:
            raise PermissionError(f'{name} is not available in workspace')
        raise ValueError('unknown workspace operation')
