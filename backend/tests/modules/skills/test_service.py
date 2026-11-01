"""Skill 应用服务测试。"""

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine

from boagent.core.http.exceptions import ConflictError
from boagent.core.infra.database import Base
from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.skills.application.service import SkillService
from boagent.modules.skills.infrastructure.orm import SkillORM


class FakeStorage:
    """用于应用服务测试的异步对象存储。"""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.fail_put = False

    async def aput(self, key: str, data: bytes, content_type: str) -> None:
        if self.fail_put:
            raise RuntimeError('upload failed')
        self.objects[key] = data

    async def aget(self, key: str) -> bytes:
        return self.objects[key]

    async def adelete(self, key: str) -> None:
        self.objects.pop(key, None)


@pytest_asyncio.fixture
async def async_session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """创建 Skill 测试用的内存数据库。"""
    engine = create_async_engine('sqlite+aiosqlite:///:memory:')
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.mark.asyncio
async def test_create_draft_validates_and_uploads_all_files(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """前端完整草稿保存时应校验并一次上传全部文件。"""
    from boagent.modules.skills.domain.validator import SkillSourceFile

    storage = FakeStorage()
    files = [
        SkillSourceFile(
            'SKILL.md',
            b'---\nname: draft-skill\ndescription: Draft description\n---\n\n# Draft',
            'text/markdown',
        ),
        SkillSourceFile('references/guide.md', b'guide', 'text/markdown'),
    ]
    async with async_session_factory() as session:
        skill = await SkillService(session, storage).acreate_draft(
            owner_id='user.one',
            files=files,
            is_public=False,
        )
        await session.commit()

    assert skill.name == 'draft-skill'
    assert {file['path'] for file in skill.files} == {'SKILL.md', 'references/guide.md'}
    assert len(storage.objects) == 2


@pytest.mark.asyncio
async def test_create_template_uploads_files_and_persists_manifest(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """模板创建应先上传文件并保存 object_key 清单。"""
    storage = FakeStorage()
    async with async_session_factory() as session:
        skill = await SkillService(session, storage).acreate_template(
            owner_id='user.one',
            name='demo-skill',
            description='Demo skill',
            is_public=False,
        )
        await session.commit()

    assert skill.skill_id.startswith('skill.')
    assert skill.is_public is False
    assert skill.files[0]['object_key'] in storage.objects
    assert not any('bucket' in file for file in skill.files)


@pytest.mark.asyncio
async def test_create_cleans_uploaded_objects_when_storage_fails(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """创建过程中上传失败时不应留下对象。"""
    storage = FakeStorage()
    async with async_session_factory() as session:
        storage.fail_put = True
        with pytest.raises(RuntimeError, match='upload failed'):
            await SkillService(session, storage).acreate_template(
                owner_id='user.one',
                name='demo-skill',
                description='Demo skill',
                is_public=False,
            )

    assert storage.objects == {}


@pytest.mark.asyncio
async def test_update_skill_markdown_refreshes_indexed_metadata(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """替换 SKILL.md 时应同步更新元数据索引及物化内容。"""
    storage = FakeStorage()
    async with async_session_factory() as session:
        service = SkillService(session, storage)
        skill = await service.acreate_template(
            owner_id='user.one',
            name='old-skill',
            description='Old description',
            is_public=False,
        )
        content = (
            b'---\nname: new-skill\ndescription: New description\n---\n\n'
            b'# New Skill\n'
        )
        updated = await service.aupsert_file(
            skill.skill_id,
            'SKILL.md',
            content,
            'text/markdown',
            actor_id='user.one',
        )

    assert updated.name == 'new-skill'
    assert updated.description == 'New description'
    assert storage.objects['skills/' + skill.skill_id + '/SKILL.md'] == content


@pytest.mark.asyncio
async def test_invalid_skill_markdown_update_preserves_metadata_and_storage(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """frontmatter 无效时不能覆盖原 Skill 文件或元数据。"""
    storage = FakeStorage()
    async with async_session_factory() as session:
        service = SkillService(session, storage)
        skill = await service.acreate_template(
            owner_id='user.one',
            name='stable-skill',
            description='Stable description',
            is_public=False,
        )
        old_content = storage.objects['skills/' + skill.skill_id + '/SKILL.md']
        with pytest.raises(ValueError, match='requires name and description'):
            await service.aupsert_file(
                skill.skill_id,
                'SKILL.md',
                b'---\nname: stable-skill\n---\n',
                'text/markdown',
                actor_id='user.one',
            )

    assert skill.name == 'stable-skill'
    assert skill.description == 'Stable description'
    assert storage.objects['skills/' + skill.skill_id + '/SKILL.md'] == old_content


@pytest.mark.asyncio
async def test_referenced_skill_cannot_be_private_or_deleted(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """任意 Agent 引用 Skill 时必须阻止破坏性操作。"""
    storage = FakeStorage()
    async with async_session_factory() as session:
        skill = await SkillService(session, storage).acreate_template(
            owner_id='user.one',
            name='demo-skill',
            description='Demo skill',
            is_public=True,
        )
        session.add(
            AgentORM(
                agent_id='agent.one',
                owner_id='user.two',
                name='Agent',
                description=None,
                status='draft',
                enabled=1,
                agent_type='react',
                model_id=None,
                model_config={},
                agent_config={},
                published_version=None,
                prompt={'system': None, 'developer': None},
                tool_ids=[],
                mcp_bindings=[],
                skill_ids=[skill.skill_id],
                created_at=1,
                updated_at=1,
            ),
        )
        await session.flush()
        service = SkillService(session, storage)

        with pytest.raises(ConflictError):
            await service.aset_visibility(skill.skill_id, False, actor_id='user.one')
        with pytest.raises(ConflictError):
            await service.adelete(skill.skill_id, actor_id='user.one')


@pytest.mark.asyncio
async def test_private_skill_is_hidden_from_other_users(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """私有 Skill 只能由 owner 读取。"""
    storage = FakeStorage()
    async with async_session_factory() as session:
        skill = await SkillService(session, storage).acreate_template(
            owner_id='user.one',
            name='private-skill',
            description='Private skill',
            is_public=False,
        )

        with pytest.raises(Exception, match='private skill'):
            await SkillService(session, storage).aget(
                skill.skill_id,
                actor_id='user.two',
            )


@pytest.mark.asyncio
async def test_public_skill_does_not_grant_edit_access(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """公有 Skill 允许读取但不允许其他用户修改。"""
    storage = FakeStorage()
    async with async_session_factory() as session:
        skill = await SkillService(session, storage).acreate_template(
            owner_id='user.one',
            name='public-skill',
            description='Public skill',
            is_public=True,
        )
        visible = await SkillService(session, storage).aget(
            skill.skill_id,
            actor_id='user.two',
        )
        assert visible.skill_id == skill.skill_id

        with pytest.raises(Exception, match='only skill owner'):
            await SkillService(session, storage).aupsert_file(
                skill.skill_id,
                'README.md',
                b'readme',
                'text/markdown',
                actor_id='user.two',
            )
