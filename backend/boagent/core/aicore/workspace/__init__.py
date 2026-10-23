"""Workspace capability contract and local implementation."""

from boagent.core.aicore.workspace.local import LocalWorkspace
from boagent.core.aicore.workspace.protocol import WorkspaceRuntime

__all__ = [
    'LocalWorkspace',
    'WorkspaceRuntime',
]
