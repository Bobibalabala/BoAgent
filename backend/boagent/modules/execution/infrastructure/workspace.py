"""Resolve Session workspace roots owned by execution."""

from pathlib import Path
import re

from boagent.core.config.settings import settings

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
