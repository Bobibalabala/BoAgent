"""工具模块基础行为测试。"""

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine

from boagent.builtin_tools.registry import build_builtin_registry
from boagent.builtin_tools.time import TimeTool
from boagent.core.aicore.tool.http_models import build_input_model
from boagent.core.infra.database import Base
from boagent.modules.tools.application.service import ToolService
from boagent.modules.tools.application.service import validate_http_url
from boagent.modules.tools.infrastructure.orm import ToolORM
from boagent.modules.tools.presentation.schemas import HttpParameterDefinition
from boagent.modules.tools.presentation.schemas import ToolTestRequest


@pytest_asyncio.fixture
async def async_session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine('sqlite+aiosqlite:///:memory:')
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


def test_builtin_registry_uses_fixed_tool_id() -> None:
    """测试内置注册表按固定 tool_id 建立映射。"""
    registry = build_builtin_registry((TimeTool,))

    assert registry['tool.time.get_current_time'] is TimeTool


def test_dynamic_input_model_rejects_extra_fields() -> None:
    """测试动态输入模型拒绝未声明参数。"""
    model = build_input_model([
        HttpParameterDefinition(
            name='city',
            description='城市名称',
            type='string',
        ),
    ])

    with pytest.raises(ValueError):
        model.model_validate({'city': 'Shanghai', 'unexpected': True})


def test_dynamic_input_model_rejects_python_keyword() -> None:
    """测试动态输入模型拒绝 Python 关键字参数名。"""
    with pytest.raises(ValueError, match='invalid tool parameter name'):
        build_input_model([
            HttpParameterDefinition(
                name='class',
                description='无效参数',
                type='string',
            ),
        ])


def test_tool_test_request_rejects_runtime_overrides() -> None:
    """测试工具测试请求不能覆盖已保存运行配置。"""
    with pytest.raises(ValueError):
        ToolTestRequest.model_validate({
            'arguments': {},
            'url': 'https://example.com',
        })


def test_http_tool_url_rejects_private_targets() -> None:
    """测试工具地址拒绝回环和私网目标。"""
    with pytest.raises(ValueError):
        validate_http_url('http://127.0.0.1/test')


@pytest.mark.asyncio
async def test_enabled_tool_search_includes_unavailable_but_excludes_disabled(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add_all([
            _tool('tool.match', 'Weather search', 'Weather forecast', 1, 1),
            _tool('tool.unavailable', 'Weather offline', 'No implementation', 1, 0),
            _tool('tool.disabled', 'Weather disabled', 'Disabled', 0, 1),
            _tool('tool.other', 'Time lookup', 'Current UTC time', 1, 1),
        ])
        await session.commit()

        tools, total = await ToolService(session).alist(keyword='WEATHER')

    assert total == 2
    assert {tool.tool_id for tool in tools} == {'tool.match', 'tool.unavailable'}
    assert next(tool for tool in tools if tool.tool_id == 'tool.unavailable').implementation_available == 0


@pytest.mark.asyncio
async def test_enabled_tool_search_paginates_and_matches_description(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add_all([
            _tool('tool.a', 'A', 'City forecasts', 1, 1),
            _tool('tool.b', 'B', 'City temperatures', 1, 1),
            _tool('tool.c', 'C', 'UTC clock', 1, 1),
        ])
        await session.commit()

        tools, total = await ToolService(session).alist(
            keyword='city',
            page=2,
            page_size=1,
        )

    assert total == 2
    assert [tool.tool_id for tool in tools] == ['tool.b']


def _tool(
    tool_id: str,
    name: str,
    description: str,
    enabled: int,
    implementation_available: int,
) -> ToolORM:
    return ToolORM(
        tool_id=tool_id,
        tool_type='builtin',
        name=name,
        description=description,
        input_schema={},
        config={},
        enabled=enabled,
        implementation_available=implementation_available,
        version=1,
        created_at=1,
        updated_at=1,
    )
