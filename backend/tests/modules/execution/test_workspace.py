"""Session workspace capability tests."""

from pathlib import Path

import pytest

from boagent.core.aicore.workspace import LocalWorkspace
from boagent.modules.execution.infrastructure.workspace import WorkspacePathResolver


def test_workspace_resolver_isolates_identity_dimensions(tmp_path: Path) -> None:
    resolver = WorkspacePathResolver(tmp_path)
    first = resolver.resolve('user.one', 'agent.one', 'session.one')
    assert first == tmp_path.resolve() / 'workspaces/user.one/agent.one/session.one'
    assert resolver.resolve('user.two', 'agent.one', 'session.one') != first
    assert resolver.resolve('user.one', 'agent.two', 'session.one') != first
    assert resolver.resolve('user.one', 'agent.one', 'session.two') != first


def test_resolver_uses_custom_debug_directory_name(tmp_path: Path) -> None:
    resolver = WorkspacePathResolver(tmp_path, directory_name='workspaces_debug')
    root = resolver.resolve('user.one', 'agent.one', 'session.one')
    assert root == tmp_path.resolve() / 'workspaces_debug/user.one/agent.one/session.one'


def test_workspace_rejects_invalid_identifiers(tmp_path: Path) -> None:
    resolver = WorkspacePathResolver(tmp_path)
    with pytest.raises(ValueError, match='invalid workspace identifier'):
        resolver.resolve('../outside', 'agent.one', 'session.one')


def test_workspace_files_persist_and_enforce_root(tmp_path: Path) -> None:
    root = WorkspacePathResolver(tmp_path).resolve('user.one', 'agent.one', 'session.one')
    workspace = LocalWorkspace(root)
    result = workspace._write('/notes/plan.txt', 'first turn')
    assert result.error is None

    reopened = LocalWorkspace(root)
    assert reopened._read('/notes/plan.txt').file_data['content'] == 'first turn'
    assert reopened._edit('/notes/plan.txt', 'first', 'next').error is None
    assert (root / 'notes/plan.txt').read_text() == 'next turn'
    assert reopened._write('/../../outside.txt', 'no').error is not None


def test_workspace_backend_rejects_symlink_escape_and_denied_operations(tmp_path: Path) -> None:
    root = WorkspacePathResolver(tmp_path).resolve('user.one', 'agent.one', 'session.one')
    workspace = LocalWorkspace(root)
    outside = tmp_path / 'outside.txt'
    outside.write_text('secret')
    (root / 'escape.txt').symlink_to(outside)

    assert workspace._read('/escape.txt').file_data is None
    with pytest.raises(PermissionError):
        workspace.denied_operation('delete')
    with pytest.raises(PermissionError):
        workspace.denied_operation('execute')


def test_react_and_planning_expose_same_allowed_workspace_operations(tmp_path: Path) -> None:
    root = WorkspacePathResolver(tmp_path).resolve('user.one', 'agent.one', 'session.one')
    workspace = LocalWorkspace(root)
    react_names = {tool.name for tool in workspace.create_react_tools()}
    planning_names = {tool.name for tool in workspace.create_planning_middleware().tools}

    assert react_names == {
        'workspace_ls',
        'workspace_read_file',
        'workspace_glob',
        'workspace_grep',
        'workspace_write_file',
        'workspace_edit_file',
    }
    assert planning_names == {'ls', 'read_file', 'write_file', 'edit_file', 'glob', 'grep'}
    assert not react_names & {'delete', 'execute'}
    assert not planning_names & {'delete', 'execute'}
