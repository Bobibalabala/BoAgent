"""Skill 领域校验测试。"""

from io import BytesIO
from zipfile import ZIP_DEFLATED
from zipfile import ZipFile

import pytest

from boagent.modules.skills.domain.models import build_skill_object_key
from boagent.modules.skills.domain.models import normalize_skill_path
from boagent.modules.skills.domain.validator import build_template
from boagent.modules.skills.domain.validator import extract_zip
from boagent.modules.skills.domain.validator import validate_skill_files


def test_template_contains_valid_skill_markdown() -> None:
    """模板必须生成包含规范元数据的 SKILL.md。"""
    files = build_template('demo-skill', 'A demo skill')

    assert [file.path for file in files] == [
        'SKILL.md',
        'references/.keep',
        'scripts/.keep',
        'assets/.keep',
    ]
    assert validate_skill_files({files[0].path: files[0].content}) == (
        'demo-skill',
        'A demo skill',
    )


def test_reject_skill_without_required_markdown() -> None:
    """缺少 SKILL.md 时校验失败。"""
    with pytest.raises(ValueError, match='SKILL.md'):
        validate_skill_files({'README.md': b'# readme'})


def test_reject_path_traversal() -> None:
    """文件清单和对象 Key 都拒绝路径穿越。"""
    with pytest.raises(ValueError):
        normalize_skill_path('../secret.txt')
    with pytest.raises(ValueError):
        build_skill_object_key('skill.test', '../secret.txt')


def test_extract_zip_and_strip_single_root() -> None:
    """上传的单根目录压缩包会被映射到 Skill 根目录。"""
    stream = BytesIO()
    with ZipFile(stream, 'w', ZIP_DEFLATED) as archive:
        archive.writestr(
            'demo-skill/SKILL.md',
            '---\nname: demo-skill\ndescription: Demo\n---\n',
        )
        archive.writestr('demo-skill/references/guide.md', '# Guide')

    files = extract_zip(stream.getvalue())

    assert {file.path for file in files} == {'SKILL.md', 'references/guide.md'}


def test_reject_archive_path_traversal() -> None:
    """压缩包中的路径穿越条目不允许解压。"""
    stream = BytesIO()
    with ZipFile(stream, 'w', ZIP_DEFLATED) as archive:
        archive.writestr('../SKILL.md', 'content')

    with pytest.raises(ValueError, match='path'):
        extract_zip(stream.getvalue())
