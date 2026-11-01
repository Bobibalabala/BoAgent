"""Skill 本地物化服务测试。"""

from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine

from boagent.core.infra.database import Base
from boagent.modules.skills.domain.models import SkillStatus
from boagent.modules.skills.infrastructure.materializer import SkillMaterializationService
from boagent.modules.skills.infrastructure.orm import SkillORM
from boagent.modules.skills.infrastructure.repo import SkillRepository


class FakeStorage:
    """提供可控对象读取的测试存储。"""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.fail_key: str | None = None

    async def aget(self, key: str) -> bytes:
        if key == self.fail_key:
            raise RuntimeError('download failed')
        return self.objects[key]


@pytest_asyncio.fixture
async def async_session_factory() -> async_sessionmaker[AsyncSession]:
    engine = create_async_engine('sqlite+aiosqlite:///:memory:')
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


def _skill(skill_id: str, key: str, content: bytes) -> SkillORM:
    return SkillORM(
        skill_id=skill_id,
        owner_id='owner',
        name=skill_id.replace('.', '-'),
        description='test skill',
        is_public=False,
        status=SkillStatus.READY.value,
        files=[{
            'path': 'SKILL.md',
            'object_key': key,
            'size': len(content),
            'content_type': 'text/markdown',
        }],
        created_at=1,
        updated_at=1,
    )


@pytest.mark.asyncio
async def test_full_sync_materializes_ready_skills_and_cleans_stale_directories(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    storage = FakeStorage()
    storage.objects['skills/skill.one/SKILL.md'] = b'---\nname: skill-one\n'
    root = tmp_path / 'skills'
    stale = root / 'stale.skill'
    stale.mkdir(parents=True)
    (stale / 'old.txt').write_text('old', encoding='utf-8')

    async with async_session_factory() as session:
        await SkillRepository(session).asave(
            _skill('skill.one', 'skills/skill.one/SKILL.md', storage.objects['skills/skill.one/SKILL.md']),
        )
        await session.commit()
        await SkillMaterializationService(session, storage, root).asynchronize_all()

    assert (root / 'skill.one' / 'SKILL.md').read_bytes() == storage.objects[
        'skills/skill.one/SKILL.md'
    ]
    assert not stale.exists()


@pytest.mark.asyncio
async def test_failed_materialization_preserves_previous_directory(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    storage = FakeStorage()
    storage.objects['skills/skill.one/SKILL.md'] = b'old'
    root = tmp_path / 'skills'
    async with async_session_factory() as session:
        materializer = SkillMaterializationService(session, storage, root)
        await materializer.amaterialize(
            _skill('skill.one', 'skills/skill.one/SKILL.md', b'old'),
        )
        storage.objects['skills/skill.one/SKILL.md'] = b'newer'
        storage.fail_key = 'skills/skill.one/SKILL.md'

        with pytest.raises(RuntimeError, match='download failed'):
            await materializer.amaterialize(
                _skill('skill.one', 'skills/skill.one/SKILL.md', b'newer'),
            )

    assert (root / 'skill.one' / 'SKILL.md').read_bytes() == b'old'
    assert not list(root.glob('.staging-*'))
