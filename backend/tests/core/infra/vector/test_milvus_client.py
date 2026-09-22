"""MilvusClient 单元测试（使用 Mock）。

需要真实 Milvus 服务或跳过测试：
pytest -m "not integration"
"""

from unittest.mock import Mock, patch, MagicMock

import pytest

from boagent.core.infra.vector.milvus import MilvusClient

# 标记所有测试为集成测试
pytestmark = pytest.mark.integration


class TestMilvusClientLifecycle:
    """测试生命周期管理。"""

    @patch('boagent.core.infra.vector.milvus.connections')
    def test_startup(self, mock_connections):
        """测试启动连接。"""
        client = MilvusClient(host="test-host", port=19530)

        client.startup()

        mock_connections.connect.assert_called_once()
        assert client._connected is True

    @patch('boagent.core.infra.vector.milvus.connections')
    def test_startup_already_connected(self, mock_connections):
        """测试重复启动。"""
        client = MilvusClient()
        client._connected = True

        client.startup()

        # 不应该再次连接
        mock_connections.connect.assert_not_called()

    @patch('boagent.core.infra.vector.milvus.connections')
    def test_shutdown(self, mock_connections):
        """测试关闭连接。"""
        client = MilvusClient()
        client._connected = True

        client.shutdown()

        mock_connections.disconnect.assert_called_once_with("default")
        assert client._connected is False

    @patch('boagent.core.infra.vector.milvus.connections')
    def test_health_check_healthy(self, mock_connections):
        """测试健康检查 - 正常。"""
        mock_connections.has_connection.return_value = True

        client = MilvusClient()
        client._connected = True

        assert client.health_check() is True

    @patch('boagent.core.infra.vector.milvus.connections')
    def test_health_check_unhealthy(self, mock_connections):
        """测试健康检查 - 异常。"""
        mock_connections.has_connection.return_value = False

        client = MilvusClient()
        client._connected = False

        assert client.health_check() is False


class TestMilvusClientCollectionManagement:
    """测试集合管理。"""

    @patch('boagent.core.infra.vector.milvus.Collection')
    @patch('boagent.core.infra.vector.milvus.utility')
    def test_create_collection(self, mock_utility, mock_collection_cls):
        """测试创建集合。"""
        mock_utility.has_collection.return_value = False
        mock_collection = Mock()
        mock_collection_cls.return_value = mock_collection

        client = MilvusClient()
        client._connected = True

        client.create_collection(name="test_coll", dimension=768)

        mock_collection_cls.assert_called_once()
        mock_collection.create_index.assert_called_once()

    @patch('boagent.core.infra.vector.milvus.utility')
    def test_create_collection_already_exists(self, mock_utility):
        """测试创建已存在的集合。"""
        mock_utility.has_collection.return_value = True

        client = MilvusClient()
        client._connected = True

        with pytest.raises(ValueError, match="already exists"):
            client.create_collection(name="test_coll", dimension=768)

    def test_create_collection_not_connected(self):
        """测试未连接时创建集合。"""
        client = MilvusClient()

        with pytest.raises(RuntimeError, match="Not connected"):
            client.create_collection(name="test_coll", dimension=768)

    @patch('boagent.core.infra.vector.milvus.utility')
    def test_drop_collection(self, mock_utility):
        """测试删除集合。"""
        mock_utility.has_collection.return_value = True

        client = MilvusClient()
        client._connected = True

        client.drop_collection(name="test_coll")

        mock_utility.drop_collection.assert_called_once_with("test_coll")

    @patch('boagent.core.infra.vector.milvus.utility')
    def test_collection_exists(self, mock_utility):
        """测试检查集合存在性。"""
        mock_utility.has_collection.return_value = True

        client = MilvusClient()
        client._connected = True

        assert client.collection_exists("test_coll") is True

    @patch('boagent.core.infra.vector.milvus.utility')
    def test_list_collections(self, mock_utility):
        """测试列出所有集合。"""
        mock_utility.list_collections.return_value = ["coll1", "coll2"]

        client = MilvusClient()
        client._connected = True

        collections = client.list_collections()

        assert collections == ["coll1", "coll2"]


class TestMilvusClientPartition:
    """测试 Partition 管理（Milvus 特有功能）。"""

    @patch('boagent.core.infra.vector.milvus.Collection')
    @patch('boagent.core.infra.vector.milvus.utility')
    def test_create_partition(self, mock_utility, mock_collection_cls):
        """测试创建分区。"""
        mock_utility.has_collection.return_value = True
        mock_collection = Mock()
        mock_collection_cls.return_value = mock_collection

        client = MilvusClient()
        client._connected = True

        client.create_partition("test_coll", "partition1")

        mock_collection.create_partition.assert_called_once_with("partition1")

    @patch('boagent.core.infra.vector.milvus.Collection')
    @patch('boagent.core.infra.vector.milvus.utility')
    def test_list_partitions(self, mock_utility, mock_collection_cls):
        """测试列出分区。"""
        mock_utility.has_collection.return_value = True

        mock_partition1 = Mock()
        mock_partition1.name = "p1"
        mock_partition2 = Mock()
        mock_partition2.name = "p2"

        mock_collection = Mock()
        mock_collection.partitions = [mock_partition1, mock_partition2]
        mock_collection_cls.return_value = mock_collection

        client = MilvusClient()
        client._connected = True

        partitions = client.list_partitions("test_coll")

        assert partitions == ["p1", "p2"]


class TestMilvusClientVectorOperations:
    """测试向量操作。"""

    @patch('boagent.core.infra.vector.milvus.Collection')
    @patch('boagent.core.infra.vector.milvus.utility')
    def test_insert(self, mock_utility, mock_collection_cls):
        """测试插入向量。"""
        mock_utility.has_collection.return_value = True
        mock_collection = Mock()
        mock_collection_cls.return_value = mock_collection

        client = MilvusClient()
        client._connected = True

        ids = client.insert(
            collection="test_coll",
            documents=["doc1", "doc2"],
            embeddings=[[0.1, 0.2], [0.3, 0.4]],
        )

        assert len(ids) == 2
        mock_collection.insert.assert_called_once()
        mock_collection.flush.assert_called_once()

    @patch('boagent.core.infra.vector.milvus.utility')
    def test_insert_collection_not_exists(self, mock_utility):
        """测试在不存在的集合中插入。"""
        mock_utility.has_collection.return_value = False

        client = MilvusClient()
        client._connected = True

        with pytest.raises(ValueError, match="does not exist"):
            client.insert(
                collection="test_coll",
                documents=["doc1"],
                embeddings=[[0.1, 0.2]],
            )

    @patch('boagent.core.infra.vector.milvus.Collection')
    @patch('boagent.core.infra.vector.milvus.utility')
    def test_delete(self, mock_utility, mock_collection_cls):
        """测试删除向量。"""
        mock_utility.has_collection.return_value = True
        mock_collection = Mock()
        mock_collection_cls.return_value = mock_collection

        client = MilvusClient()
        client._connected = True

        client.delete(collection="test_coll", ids=["id1", "id2"])

        mock_collection.delete.assert_called_once()
        mock_collection.flush.assert_called_once()


class TestMilvusClientSearch:
    """测试相似度搜索。"""

    @patch('boagent.core.infra.vector.milvus.Collection')
    @patch('boagent.core.infra.vector.milvus.utility')
    def test_similarity_search(self, mock_utility, mock_collection_cls):
        """测试相似度搜索。"""
        mock_utility.has_collection.return_value = True

        # Mock 搜索结果
        mock_hit = Mock()
        mock_hit.entity.get.side_effect = lambda k: {
            "id": "id1",
            "document": "doc1",
            "metadata": {"key": "value"}
        }.get(k)
        mock_hit.score = 0.95

        mock_hits = [mock_hit]
        mock_results = [mock_hits]

        mock_collection = Mock()
        mock_collection.search.return_value = mock_results
        mock_collection_cls.return_value = mock_collection

        client = MilvusClient()
        client._connected = True

        results = client.similarity_search(
            collection="test_coll",
            query_embedding=[0.1, 0.2],
            k=10,
        )

        assert len(results) == 1
        assert results[0]["id"] == "id1"
        assert results[0]["score"] == 0.95
        mock_collection.search.assert_called_once()

    @patch('boagent.core.infra.vector.milvus.Collection')
    @patch('boagent.core.infra.vector.milvus.utility')
    def test_similarity_search_with_filter(self, mock_utility, mock_collection_cls):
        """测试带过滤条件的搜索。"""
        mock_utility.has_collection.return_value = True
        mock_collection = Mock()
        mock_collection.search.return_value = [[]]
        mock_collection_cls.return_value = mock_collection

        client = MilvusClient()
        client._connected = True

        client.similarity_search(
            collection="test_coll",
            query_embedding=[0.1, 0.2],
            k=10,
            filter={"age": {"$gte": 18}},
        )

        # 验证 filter 被转换为表达式
        call_args = mock_collection.search.call_args
        assert call_args[1]["expr"] == "age >= 18"


@pytest.mark.asyncio
class TestMilvusClientAsync:
    """测试异步方法。"""

    @patch('boagent.core.infra.vector.milvus.connections')
    async def test_astartup(self, mock_connections):
        """测试异步启动。"""
        client = MilvusClient()

        await client.astartup()

        mock_connections.connect.assert_called_once()
        assert client._connected is True

    @patch('boagent.core.infra.vector.milvus.Collection')
    @patch('boagent.core.infra.vector.milvus.utility')
    async def test_asimilarity_search(self, mock_utility, mock_collection_cls):
        """测试异步搜索。"""
        mock_utility.has_collection.return_value = True
        mock_collection = Mock()
        mock_collection.search.return_value = [[]]
        mock_collection_cls.return_value = mock_collection

        client = MilvusClient()
        client._connected = True

        results = await client.asimilarity_search(
            collection="test_coll",
            query_embedding=[0.1, 0.2],
            k=10,
        )

        assert results == []
