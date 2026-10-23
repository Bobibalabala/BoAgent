"""Local Session workspace capability implementation."""

import os
from pathlib import Path
import tempfile

from deepagents.backends.filesystem import FilesystemBackend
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


class LocalWorkspace(WorkspaceRuntime):
    """Provide bounded file capabilities for one already-resolved workspace root."""

    def __init__(self, root: str | Path) -> None:
        self._root = Path(root).resolve()
        self._root.mkdir(parents=True, exist_ok=True)
        self._backend = FilesystemBackend(root_dir=self._root, virtual_mode=True)

    @property
    def root(self) -> str:
        return str(self._root)

    def create_react_tools(self) -> list[object]:
        """Create LangChain tools that call the confined local backend."""
        return [
            StructuredTool.from_function(
                self._ls,
                name='workspace_ls',
                description='List files in the Session workspace.',
                args_schema=_PathInput,
            ),
            StructuredTool.from_function(
                self._read,
                name='workspace_read_file',
                description='Read a file in the Session workspace.',
                args_schema=_ReadInput,
            ),
            StructuredTool.from_function(
                self._glob,
                name='workspace_glob',
                description='Find files in the Session workspace.',
                args_schema=_GlobInput,
            ),
            StructuredTool.from_function(
                self._grep,
                name='workspace_grep',
                description='Search text in the Session workspace.',
                args_schema=_GrepInput,
            ),
            StructuredTool.from_function(
                self._write,
                name='workspace_write_file',
                description='Create or overwrite a Session workspace file.',
                args_schema=_WriteInput,
            ),
            StructuredTool.from_function(
                self._edit,
                name='workspace_edit_file',
                description='Edit a Session workspace file.',
                args_schema=_EditInput,
            ),
        ]

    def create_planning_middleware(self) -> object:
        """Create the locked DeepAgents filesystem tool allowlist."""
        from deepagents.middleware.filesystem import FilesystemMiddleware

        return FilesystemMiddleware(backend=self._backend, tools=_ALLOWED_TOOLS)

    def _ls(self, path: str = '/') -> LsResult:
        try:
            self._resolve(path)
        except (OSError, RuntimeError, ValueError) as exc:
            return LsResult(error=f'Error listing workspace: {type(exc).__name__}')
        return self._backend.ls(path)

    def _read(self, file_path: str, offset: int = 0, limit: int = 2000) -> ReadResult:
        try:
            self._resolve(file_path)
        except (OSError, RuntimeError, ValueError) as exc:
            return ReadResult(error=f'Error reading workspace file: {type(exc).__name__}')
        return self._backend.read(file_path, offset=offset, limit=min(limit, 2000))

    def _glob(self, pattern: str, path: str = '/') -> GlobResult:
        try:
            self._resolve(path)
        except (OSError, RuntimeError, ValueError) as exc:
            return GlobResult(error=f'Error searching workspace: {type(exc).__name__}')
        return self._backend.glob(pattern, path)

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
        return self._backend.grep(pattern, path, glob, max_count=min(max_count, 5000))

    def _resolve(self, path: str) -> Path:
        resolved = self._backend._resolve_path(path)
        try:
            resolved.relative_to(self._root)
        except ValueError as exc:
            raise ValueError('workspace path escapes root') from exc
        return resolved

    def _write(self, file_path: str, content: str) -> WriteResult:
        return self._atomic_write(file_path, content)

    def _edit(
        self,
        file_path: str,
        old_string: str,
        new_string: str,
        replace_all: bool = False,
    ) -> EditResult:
        return self._backend.edit(file_path, old_string, new_string, replace_all)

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
