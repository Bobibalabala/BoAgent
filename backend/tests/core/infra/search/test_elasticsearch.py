"""ElasticsearchClient 单元测试。"""

from unittest.mock import AsyncMock
from unittest.mock import MagicMock
from unittest.mock import patch

import pytest

from boagent.core.infra.search import ElasticsearchClient


@pytest.fixture
def client():
    """创建独立的测试客户端。"""
    return ElasticsearchClient(
        hosts=["http://test:9200"],
        singleton=False,
    )


def test_singleton_can_be_disabled():
    """禁用单例时每次创建独立对象。"""
    first = ElasticsearchClient(singleton=False)
    second = ElasticsearchClient(singleton=False)

    assert first is not second


def test_startup_and_shutdown(client):
    """同步生命周期建立并释放客户端。"""
    with patch("boagent.core.infra.search.elasticsearch.Elasticsearch") as constructor:
        mocked_client = constructor.return_value
        mocked_client.ping.return_value = True

        client.startup()
        assert client.health_check() is True
        constructor.assert_called_once()

        client.shutdown()
        mocked_client.close.assert_called_once()
        assert client.health_check() is False


def test_startup_raises_when_ping_fails(client):
    """连接探活失败时抛出 ConnectionError。"""
    with patch("boagent.core.infra.search.elasticsearch.Elasticsearch") as constructor:
        constructor.return_value.ping.return_value = False

        with pytest.raises(ConnectionError, match="ping failed"):
            client.startup()

        constructor.return_value.close.assert_called_once()


@pytest.mark.asyncio
async def test_async_lifecycle(client):
    """异步生命周期建立并释放客户端。"""
    with patch(
        "boagent.core.infra.search.elasticsearch.AsyncElasticsearch"
    ) as constructor:
        mocked_client = constructor.return_value
        mocked_client.ping = AsyncMock(return_value=True)
        mocked_client.close = AsyncMock()

        await client.astartup()
        await client.ashutdown()

        mocked_client.ping.assert_awaited_once()
        mocked_client.close.assert_awaited_once()


def test_index_management(client):
    """测试索引管理操作。"""
    client._client = MagicMock()
    client.create_index("docs", {"properties": {"title": {"type": "text"}}})
    client.delete_index("docs")
    client._client.indices.exists.return_value = True

    assert client.exists_index("docs") is True
    client._client.indices.create.assert_called_once()
    client._client.indices.delete.assert_called_once_with(index="docs")
    client._client.indices.exists.assert_called_once_with(index="docs")


@pytest.mark.asyncio
async def test_async_index_management(client):
    """测试异步索引管理操作。"""
    client._async_client = MagicMock()
    client._async_client.indices.create = AsyncMock()
    client._async_client.indices.delete = AsyncMock()
    client._async_client.indices.exists = AsyncMock(return_value=True)

    await client.acreate_index("docs", {})
    await client.adelete_index("docs")

    assert await client.aexists_index("docs") is True


def test_document_crud(client):
    """测试文档索引、读取、更新和删除。"""
    client._client = MagicMock()
    client.index_document("docs", "1", {"title": "one"})
    client.update_document("docs", "1", {"title": "updated"})
    client.update_document("docs", "1", {"tag": "new"}, partial=True)
    client.delete_document("docs", "1")

    client._client.index.assert_any_call(
        index="docs",
        id="1",
        document={"title": "one"},
    )
    client._client.update.assert_called_once_with(
        index="docs",
        id="1",
        doc={"tag": "new"},
    )
    client._client.delete.assert_called_once_with(index="docs", id="1")


def test_get_by_id_and_bulk_get(client):
    """测试单个和批量读取文档。"""
    client._client = MagicMock()
    client._client.get.return_value = {
        "_id": "1",
        "_source": {"title": "one"},
    }
    client._client.mget.return_value = {
        "docs": [
            {"_id": "1", "found": True, "_source": {"title": "one"}},
            {"_id": "2", "found": False},
        ]
    }

    assert client.get_by_id("docs", "1") == {
        "id": "1",
        "source": {"title": "one"},
    }
    assert client.get_by_ids("docs", ["1", "2"]) == [
        {"id": "1", "source": {"title": "one"}},
        None,
    ]


def test_bulk_index_requires_ids(client):
    """批量文档缺少 ID 时拒绝写入。"""
    client._client = MagicMock()

    with pytest.raises(ValueError, match="id"):
        client.bulk_index("docs", [{"title": "missing id"}])

    client._client.bulk.assert_not_called()


def test_search_formats_response(client):
    """测试查询参数和响应格式化。"""
    client._client = MagicMock()
    client._client.search.return_value = {
        "took": 4,
        "hits": {
            "total": {"value": 1, "relation": "eq"},
            "hits": [
                {
                    "_id": "1",
                    "_score": 1.5,
                    "_source": {"title": "Python"},
                    "highlight": {"title": ["<em>Python</em>"]},
                }
            ],
        },
    }

    result = client.search(
        "docs",
        "Python",
        filters={"status": "active", "tags": ["code"]},
        offset=10,
        limit=20,
        highlight=True,
    )

    assert result == {
        "total": 1,
        "hits": [
            {
                "id": "1",
                "score": 1.5,
                "source": {"title": "Python"},
                "highlight": {"title": ["<em>Python</em>"]},
            }
        ],
        "took": 4,
    }
    kwargs = client._client.search.call_args.kwargs
    assert kwargs["index"] == "docs"
    assert kwargs["from"] == 10
    assert kwargs["size"] == 20
    assert "highlight" in kwargs


@pytest.mark.asyncio
async def test_async_search_and_document_operations(client):
    """测试异步文档操作和搜索。"""
    client._async_client = MagicMock()
    client._async_client.index = AsyncMock()
    client._async_client.bulk = AsyncMock()
    client._async_client.get = AsyncMock(
        return_value={"_id": "1", "_source": {"title": "one"}}
    )
    client._async_client.search = AsyncMock(
        return_value={"took": 1, "hits": {"total": 0, "hits": []}}
    )
    client._async_client.delete = AsyncMock()
    client._async_client.update = AsyncMock()

    await client.aindex_document("docs", "1", {"title": "one"})
    await client.abulk_index("docs", [{"id": "1", "title": "one"}])
    assert await client.aget_by_id("docs", "1") == {
        "id": "1",
        "source": {"title": "one"},
    }
    await client.aupdate_document("docs", "1", {"title": "two"}, partial=True)
    assert await client.asearch("docs", "one") == {
        "total": 0,
        "hits": [],
        "took": 1,
    }
    await client.adelete_document("docs", "1")


def test_unimplemented_operations(client):
    """高级操作在第一版明确抛出未实现异常。"""
    with pytest.raises(NotImplementedError):
        client.delete_by_query("docs", {})
    with pytest.raises(NotImplementedError):
        client.aggregate("docs", {})
