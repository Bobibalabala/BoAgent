"""Framework-independent Agent workspace operation contract."""

from collections.abc import Mapping
from pathlib import Path
from typing import Protocol


class WorkspaceRuntime(Protocol):
    """Expose bounded operations for one Agent Session workspace."""

    @property
    def root(self) -> str:
        """Return the host root used by the isolated backend."""

    def create_react_tools(self) -> list[object]:
        """Create LangChain tools for permitted workspace operations."""

    def create_planning_middleware(self) -> object:
        """Create DeepAgents filesystem middleware without execute or delete."""
