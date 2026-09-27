"""内置时间工具测试。"""

import re

import pytest

from boagent.builtin_tools.time import TimeTool
from boagent.core.aicore.tool import to_langchain_tool

_TIME_PATTERN = re.compile(
    r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}\+00:00$'
)


def test_time_tool_returns_utc_iso_datetime() -> None:
    """测试时间工具返回 UTC ISO-8601 时间。"""
    result = TimeTool().run()

    assert _TIME_PATTERN.fullmatch(result)


@pytest.mark.asyncio
async def test_time_tool_async_matches_format() -> None:
    """测试时间工具异步入口返回 UTC ISO-8601 时间。"""
    result = await TimeTool().arun()

    assert _TIME_PATTERN.fullmatch(result)


def test_time_tool_converts_to_langchain_tool() -> None:
    """测试时间工具可以转换为 LangChain 工具。"""
    tool = to_langchain_tool(TimeTool())

    assert tool.name == 'get_current_time'
    assert tool.description
    assert tool.invoke({})
