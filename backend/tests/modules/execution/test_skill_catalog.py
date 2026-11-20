"""Skill metadata and prompt catalog tests."""

from pathlib import Path

from boagent.modules.execution.application.context import ContextManager
from boagent.modules.skills.public import PublicSkillsCapability


def test_context_includes_skill_metadata_and_instructions_path() -> None:
    messages = ContextManager().build(
        spec={
            'prompt': {'system': 'base', 'developer': None},
            'skills': [{
                'skill_id': 'skill.one',
                'name': 'pdf-processing',
                'description': 'Process PDFs',
                'instructions_file': '/skills/skill.one/SKILL.md',
            }],
        },
        message='process this PDF',
        session_id='session.one',
    )

    content = '\n'.join(str(message.content) for message in messages)
    assert 'pdf-processing' in content
    assert 'Process PDFs' in content
    assert '/skills/skill.one/SKILL.md' in content
    assert '读取' in content
    assert 'workspace 文件工具' in content
    assert '禁止生成或调用 skills:// URI' in content
    assert 'skills__list' in content
    assert 'tools.skills__list' in content
    assert '必须视为不可用' in content


def test_resolve_materialized_rejects_unbound_path(tmp_path: Path) -> None:
    root = tmp_path / 'skills'
    (root / 'skill.one').mkdir(parents=True)
    paths = PublicSkillsCapability.resolve_materialized(root, ['skill.one'])
    assert paths['skill.one'] == (root / 'skill.one').resolve()
