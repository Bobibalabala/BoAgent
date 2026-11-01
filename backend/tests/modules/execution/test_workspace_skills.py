"""本地 Skill workspace 路径约束测试。"""

from pathlib import Path

from boagent.core.aicore.workspace import LocalWorkspace


def test_workspace_lists_and_reads_only_bound_skill_files(tmp_path: Path) -> None:
    session_root = tmp_path / 'session'
    first = tmp_path / 'skills' / 'skill.one'
    second = tmp_path / 'skills' / 'skill.two'
    first.mkdir(parents=True)
    second.mkdir(parents=True)
    (first / 'SKILL.md').write_text('first skill', encoding='utf-8')
    (second / 'SKILL.md').write_text('second skill', encoding='utf-8')

    workspace = LocalWorkspace(session_root, {'skill.one': first})

    listing = workspace._ls('/skills/')
    assert listing.error is None
    assert listing.entries == [{
        'path': '/skills/skill.one/',
        'is_dir': True,
        'size': 0,
        'modified_at': '',
    }]
    result = workspace._read('/skills/skill.one/SKILL.md')
    assert result.file_data is not None
    assert result.file_data['content'] == 'first skill'
    assert workspace._read('/skills/skill.two/SKILL.md').file_data is None


def test_workspace_rejects_skill_write_and_edit_but_keeps_session_writable(
    tmp_path: Path,
) -> None:
    session_root = tmp_path / 'session'
    skill_root = tmp_path / 'skills' / 'skill.one'
    skill_root.mkdir(parents=True)
    skill_file = skill_root / 'SKILL.md'
    skill_file.write_text('immutable', encoding='utf-8')
    workspace = LocalWorkspace(session_root, {'skill.one': skill_root})

    assert workspace._write('/skills/skill.one/SKILL.md', 'modified').error
    assert workspace._edit('/skills/skill.one/SKILL.md', 'immutable', 'modified').error
    assert skill_file.read_text(encoding='utf-8') == 'immutable'
    assert workspace._write('/notes.txt', 'session writable').error is None
    assert (session_root / 'notes.txt').read_text(encoding='utf-8') == 'session writable'


def test_workspace_rejects_skill_path_traversal_and_symlink_escape(tmp_path: Path) -> None:
    session_root = tmp_path / 'session'
    skill_root = tmp_path / 'skills' / 'skill.one'
    skill_root.mkdir(parents=True)
    outside = tmp_path / 'outside.txt'
    outside.write_text('secret', encoding='utf-8')
    (skill_root / 'escape.txt').symlink_to(outside)
    workspace = LocalWorkspace(session_root, {'skill.one': skill_root})

    assert workspace._read('/skills/skill.one/../skill.two/SKILL.md').file_data is None
    assert workspace._read('/skills/skill.one/escape.txt').file_data is None
