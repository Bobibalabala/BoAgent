"""AICore Tool 适配测试。"""

import pytest
from pydantic import BaseModel
from pydantic import Field

from boagent.core.aicore.tool import BaseAgentTool
from boagent.core.aicore.tool import ToolDefinitionError
from boagent.core.aicore.tool import agent_tool
from boagent.core.aicore.tool import to_langchain_tool


class SearchInput(BaseModel):
    """搜索工具输入。"""

    query: str = Field(description='要搜索的关键词。')


class SearchTool(BaseAgentTool):
    """搜索工具。"""

    name = 'search_documents'
    description = '搜索文档。'
    args_schema = SearchInput
    return_direct = True

    def run(self, query: str) -> str:
        """执行搜索。"""
        return f'result:{query}'


class AsyncSearchTool(BaseAgentTool):
    """异步搜索工具。"""

    name = 'async_search'
    description = '异步搜索文档。'
    args_schema = SearchInput

    async def arun(self, query: str) -> str:
        """异步执行搜索。"""
        return f'async:{query}'


class MissingDescriptionInput(BaseModel):
    """缺少字段描述的输入。"""

    query: str


class InvalidTool(BaseAgentTool):
    """无效工具。"""

    name = 'invalid_tool'
    description = '无效工具。'
    args_schema = MissingDescriptionInput

    def run(self, query: str) -> str:
        """执行无效工具。"""
        return query


def test_sync_tool_converts_with_metadata() -> None:
    """测试同步工具转换并保留 LangChain 配置。"""
    tool = to_langchain_tool(SearchTool())

    assert tool.name == 'search_documents'
    assert tool.description == '搜索文档。'
    assert tool.return_direct is True
    assert tool.invoke({'query': 'agent'}) == 'result:agent'


@pytest.mark.asyncio
async def test_async_tool_uses_arun() -> None:
    """测试异步工具通过 ainvoke 执行异步方法。"""
    tool = to_langchain_tool(AsyncSearchTool())

    assert await tool.ainvoke({'query': 'agent'}) == 'async:agent'


def test_invalid_parameter_description_is_rejected() -> None:
    """测试缺少参数描述时转换失败。"""
    with pytest.raises(ToolDefinitionError, match='query.*missing description'):
        to_langchain_tool(InvalidTool())


def test_missing_execution_method_is_rejected() -> None:
    """测试没有具体执行方法时转换失败。"""
    class NoExecutionTool(BaseAgentTool):
        name = 'no_execution'
        description = '没有执行方法。'
        args_schema = SearchInput

    with pytest.raises(ToolDefinitionError, match='implement run or arun'):
        to_langchain_tool(NoExecutionTool())


def test_decorator_creates_tool() -> None:
    """测试装饰器创建平台工具。"""
    @agent_tool(
        name='decorated_search',
        description='通过装饰器创建搜索工具。',
        args_schema=SearchInput,
    )
    def search(query: str) -> str:
        return f'decorated:{query}'

    tool = to_langchain_tool(search)

    assert tool.invoke({'query': 'agent'}) == 'decorated:agent'
