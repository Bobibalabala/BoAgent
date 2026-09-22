"""向量存储集成测试（需要真实服务）。

这些测试需要：
- ChromaDB: 无需额外服务（使用本地文件）
- Milvus: docker run -d -p 19530:19530 milvusdb/milvus:latest

使用 pytest 标记控制：
- pytest -m "not integration"  # 跳过集成测试
- pytest -m integration  # 只运行集成测试
"""

import os
import tempfile
from pathlib import Path

import pytest

from boagent.core.infra.vector import ChromaClient, MilvusClient


@pytest.fixture
def temp_chroma_dir():
    """临时 ChromaDB 目录。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def chroma_client(temp_chroma_dir):
    """ChromaDB 测试客户端。"""
    client = ChromaClient(persist_directory=temp_chroma_dir)
    client.startup()
    yield client
    client.shutdown()


@pytest.fixture
def milvus_client():
    """Milvus 测试客户端（需要运行 Milvus 服务）。"""
    client = MilvusClient(host="localhost", port=19530)
    try:
        client.startup()
        yield client
    except Exception:
        pytest.skip("Milvus service not available")
    finally:
        client.shutdown()


@pytest.mark.integration
class TestChromaIntegration:
    """ChromaDB 集成测试。"""

    def test_full_lifecycle(self, chroma_client):
        """测试完整生命周期。"""
        collection = "test_collection"

        # 创建集合
        chroma_client.create_collection(collection, dimension=128)
        assert chroma_client.collection_exists(collection)

        # 插入数据
        embeddings = [[0.1] * 128, [0.2] * 128, [0.3] * 128]
        documents = ["doc1", "doc2", "doc3"]
        metadatas = [{"type": "A"}, {"type": "B"}, {"type": "A"}]

        ids = chroma_client.insert(
            collection=collection,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        assert len(ids) == 3

        # 计数
        count = chroma_client.count(collection)
        assert count == 3

        # 通过 ID 获取
        result = chroma_client.get_by_id(collection, ids[0])
        assert result is not None
        assert result["document"] == "doc1"
        assert result["metadata"]["type"] == "A"

        # 批量获取
        results = chroma_client.get_by_ids(collection, ids[:2])
        assert len(results) == 2

        # 相似度搜索
        query_embedding = [0.15] * 128
        search_results = chroma_client.similarity_search(
            collection=collection,
            query_embedding=query_embedding,
            k=2,
        )
        assert len(search_results) == 2
        assert all("score" in r for r in search_results)

        # 带过滤条件搜索
        filtered_results = chroma_client.similarity_search(
            collection=collection,
            query_embedding=query_embedding,
            k=10,
            filter={"type": {"$eq": "A"}},
        )
        assert len(filtered_results) == 2
        assert all(r["metadata"]["type"] == "A" for r in filtered_results)

        # 更新元数据
        chroma_client.update_metadata(collection, ids[0], {"type": "C", "updated": True})
        updated = chroma_client.get_by_id(collection, ids[0])
        assert updated["metadata"]["type"] == "C"
        assert updated["metadata"]["updated"] is True

        # 删除
        chroma_client.delete(collection, [ids[0]])
        assert chroma_client.count(collection) == 2

        # 删除集合
        chroma_client.drop_collection(collection)
        assert not chroma_client.collection_exists(collection)

    def test_multiple_collections(self, chroma_client):
        """测试多集合。"""
        collections = ["coll1", "coll2", "coll3"]

        for coll in collections:
            chroma_client.create_collection(coll, dimension=64)

        all_collections = chroma_client.list_collections()
        assert set(collections).issubset(set(all_collections))

        # 清理
        for coll in collections:
            chroma_client.drop_collection(coll)

    @pytest.mark.asyncio
    async def test_async_operations(self, temp_chroma_dir):
        """测试异步操作。"""
        client = ChromaClient(persist_directory=temp_chroma_dir)
        await client.astartup()

        collection = "async_test"
        await client.acreate_collection(collection, dimension=64)

        ids = await client.ainsert(
            collection=collection,
            documents=["async doc"],
            embeddings=[[0.1] * 64],
        )
        assert len(ids) == 1

        results = await client.asimilarity_search(
            collection=collection,
            query_embedding=[0.1] * 64,
            k=1,
        )
        assert len(results) == 1

        await client.adelete(collection, ids)
        await client.adrop_collection(collection)
        await client.ashutdown()


@pytest.mark.integration
class TestMilvusIntegration:
    """Milvus 集成测试（需要 Milvus 服务）。"""

    def test_full_lifecycle(self, milvus_client):
        """测试完整生命周期。"""
        collection = "test_milvus_collection"

        # 清理可能存在的旧集合
        if milvus_client.collection_exists(collection):
            milvus_client.drop_collection(collection)

        # 创建集合
        milvus_client.create_collection(collection, dimension=128)
        assert milvus_client.collection_exists(collection)

        # 插入数据
        embeddings = [[0.1] * 128, [0.2] * 128, [0.3] * 128]
        documents = ["milvus doc1", "milvus doc2", "milvus doc3"]
        metadatas = [{"category": "tech"}, {"category": "news"}, {"category": "tech"}]

        ids = milvus_client.insert(
            collection=collection,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        assert len(ids) == 3

        # 相似度搜索
        query_embedding = [0.15] * 128
        search_results = milvus_client.similarity_search(
            collection=collection,
            query_embedding=query_embedding,
            k=2,
        )
        assert len(search_results) == 2
        assert all("score" in r for r in search_results)

        # 带过滤条件搜索
        filtered_results = milvus_client.similarity_search(
            collection=collection,
            query_embedding=query_embedding,
            k=10,
            filter={"category": {"$eq": "tech"}},
        )
        assert len(filtered_results) <= 2

        # 删除
        milvus_client.delete(collection, [ids[0]])

        # 删除集合
        milvus_client.drop_collection(collection)
        assert not milvus_client.collection_exists(collection)

    def test_partition_management(self, milvus_client):
        """测试 Partition 功能（Milvus 特有）。"""
        collection = "test_partition_collection"

        # 清理
        if milvus_client.collection_exists(collection):
            milvus_client.drop_collection(collection)

        # 创建集合
        milvus_client.create_collection(collection, dimension=64)

        # 创建分区
        milvus_client.create_partition(collection, "partition_a")
        milvus_client.create_partition(collection, "partition_b")

        partitions = milvus_client.list_partitions(collection)
        assert "partition_a" in partitions
        assert "partition_b" in partitions

        # 向分区插入数据
        ids_a = milvus_client.insert(
            collection=collection,
            documents=["doc in partition A"],
            embeddings=[[0.1] * 64],
            partition_name="partition_a",
        )

        ids_b = milvus_client.insert(
            collection=collection,
            documents=["doc in partition B"],
            embeddings=[[0.2] * 64],
            partition_name="partition_b",
        )

        # 在指定分区搜索
        results = milvus_client.similarity_search(
            collection=collection,
            query_embedding=[0.1] * 64,
            k=10,
            partition_names=["partition_a"],
        )
        assert len(results) >= 1

        # 删除分区
        milvus_client.drop_partition(collection, "partition_a")
        partitions = milvus_client.list_partitions(collection)
        assert "partition_a" not in partitions

        # 清理
        milvus_client.drop_collection(collection)

    @pytest.mark.asyncio
    async def test_async_operations(self):
        """测试异步操作。"""
        client = MilvusClient(host="localhost", port=19530)

        try:
            await client.astartup()
        except Exception:
            pytest.skip("Milvus service not available")

        collection = "async_milvus_test"

        if client.collection_exists(collection):
            await client.adrop_collection(collection)

        await client.acreate_collection(collection, dimension=64)

        ids = await client.ainsert(
            collection=collection,
            documents=["async milvus doc"],
            embeddings=[[0.1] * 64],
        )
        assert len(ids) == 1

        results = await client.asimilarity_search(
            collection=collection,
            query_embedding=[0.1] * 64,
            k=1,
        )
        assert len(results) == 1

        await client.adelete(collection, ids)
        await client.adrop_collection(collection)
        await client.ashutdown()
