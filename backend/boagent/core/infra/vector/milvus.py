"""Milvus 向量数据库客户端（使用新 MilvusClient API）。"""

import asyncio
import logging
import uuid
from typing import Any, ClassVar

from boagent.core.config import settings
from boagent.core.infra.vector.base import BaseVectorStore
from boagent.core.infra.vector.filter import FilterConverter

logger = logging.getLogger(__name__)


class MilvusClient(BaseVectorStore):
    """Milvus 向量数据库客户端实现。

    生产环境向量存储，支持：
    - 分布式、高性能 ANN 搜索
    - Partition 分区管理（特有功能）
    - 完整的向量 CRUD 和相似度搜索

    使用新的 pymilvus MilvusClient API（非 ORM 风格）。

    配置从 settings 读取：
    - milvus_host
    - milvus_port
    - milvus_user
    - milvus_password
    - milvus_secure
    - milvus_timeout
    """

    _instance: ClassVar["MilvusClient | None"] = None

    def __new__(
        cls,
        host: str | None = None,
        port: int | None = None,
        user: str | None = None,
        password: str | None = None,
        secure: bool | None = None,
        timeout: int | None = None,
        singleton: bool = True,
    ):
        """创建实例（支持单例模式）。

        Args:
            singleton: 是否使用单例模式（默认 True）
        """
        if not singleton:
            # 非单例模式：每次创建新实例
            instance = super().__new__(cls)
            return instance

        # 单例模式：复用已有实例
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        user: str | None = None,
        password: str | None = None,
        secure: bool | None = None,
        timeout: int | None = None,
        singleton: bool = True,
    ):
        """初始化 Milvus 客户端。

        Args:
            host: Milvus 主机地址（默认使用 settings.milvus_host）
            port: Milvus 端口（默认使用 settings.milvus_port）
            user: 用户名（默认使用 settings.milvus_user）
            password: 密码（默认使用 settings.milvus_password）
            secure: 是否使用 TLS（默认使用 settings.milvus_secure）
            timeout: 连接超时秒数（默认使用 settings.milvus_timeout）
            singleton: 是否使用单例模式（默认 True）
        """
        # 单例模式下避免重复初始化
        if singleton and hasattr(self, "_initialized"):
            return

        self._host = host or settings.milvus_host
        self._port = port or settings.milvus_port
        self._user = user or settings.milvus_user
        self._password = password or settings.milvus_password
        self._secure = secure if secure is not None else settings.milvus_secure
        self._timeout = timeout or settings.milvus_timeout

        self._client = None
        self._initialized = True

    @classmethod
    def reset_singleton(cls) -> None:
        """重置单例（测试用）。"""
        cls._instance = None

    # ==================== 生命周期管理 ====================

    def startup(self) -> None:
        """启动：建立连接到 Milvus。"""
        if self._client is not None:
            logger.warning("MilvusClient already connected")
            return

        try:
            from pymilvus import MilvusClient as PyMilvusClient

            # 构建 URI
            protocol = "https" if self._secure else "http"
            uri = f"{protocol}://{self._host}:{self._port}"

            # 创建客户端
            self._client = PyMilvusClient(
                uri=uri,
                user=self._user or "",
                password=self._password or "",
                timeout=self._timeout,
            )

            logger.info(f"Connected to Milvus at {self._host}:{self._port}")

        except Exception as e:
            logger.error(f"Failed to connect to Milvus: {e}")
            raise

    async def astartup(self) -> None:
        """启动（异步）：建立连接到 Milvus。"""
        await asyncio.to_thread(self.startup)

    def shutdown(self) -> None:
        """关闭：断开 Milvus 连接。"""
        if self._client is None:
            return

        try:
            self._client.close()
            self._client = None
            logger.info("Disconnected from Milvus")

        except Exception as e:
            logger.error(f"Failed to disconnect from Milvus: {e}")
            raise

    async def ashutdown(self) -> None:
        """关闭（异步）：断开 Milvus 连接。"""
        await asyncio.to_thread(self.shutdown)

    def health_check(self) -> bool:
        """健康检查。

        Returns:
            True 表示连接正常，False 表示异常
        """
        try:
            if self._client is None:
                return False

            # 尝试列出集合（轻量级操作）
            self._client.list_collections()
            return True

        except Exception as e:
            logger.warning(f"Health check failed: {e}")
            return False

    # ==================== 集合管理 ====================

    def create_collection(
        self,
        name: str,
        dimension: int,
        metric_type: str = "COSINE",
        **kwargs: Any,
    ) -> None:
        """创建集合。

        Args:
            name: 集合名称
            dimension: 向量维度
            metric_type: 距离度量类型（L2, IP, COSINE）
            **kwargs: 其他参数（如 index_type, max_length）
        """
        if self._client is None:
            raise RuntimeError("Not connected to Milvus. Call startup() first.")

        from pymilvus import DataType

        # 检查是否已存在
        if self._client.has_collection(name):
            raise ValueError(f"Collection '{name}' already exists")

        # 定义 Schema
        schema = self._client.create_schema(
            auto_id=False,
            enable_dynamic_field=False,
        )

        # 添加字段
        schema.add_field(
            field_name="id",
            datatype=DataType.VARCHAR,
            is_primary=True,
            max_length=kwargs.get("id_max_length", 256),
        )
        schema.add_field(
            field_name="embedding",
            datatype=DataType.FLOAT_VECTOR,
            dim=dimension,
        )
        schema.add_field(
            field_name="document",
            datatype=DataType.VARCHAR,
            max_length=kwargs.get("document_max_length", 65535),
        )
        schema.add_field(
            field_name="metadata",
            datatype=DataType.JSON,
        )

        # 创建索引参数
        index_params = self._client.prepare_index_params()
        index_params.add_index(
            field_name="embedding",
            index_type=kwargs.get("index_type", "IVF_FLAT"),
            metric_type=metric_type,
            params={"nlist": kwargs.get("nlist", 1024)},
        )

        # 创建集合
        self._client.create_collection(
            collection_name=name,
            schema=schema,
            index_params=index_params,
        )

        logger.info(f"Created collection '{name}' with dimension {dimension}")

    async def acreate_collection(
        self,
        name: str,
        dimension: int,
        metric_type: str = "COSINE",
        **kwargs: Any,
    ) -> None:
        """创建集合（异步）。"""
        await asyncio.to_thread(self.create_collection, name, dimension, metric_type, **kwargs)

    def drop_collection(self, name: str) -> None:
        """删除集合及其所有数据。"""
        if self._client is None:
            raise RuntimeError("Not connected to Milvus. Call startup() first.")

        if not self._client.has_collection(name):
            logger.warning(f"Collection '{name}' does not exist")
            return

        self._client.drop_collection(name)
        logger.info(f"Dropped collection '{name}'")

    async def adrop_collection(self, name: str) -> None:
        """删除集合（异步）。"""
        await asyncio.to_thread(self.drop_collection, name)

    def collection_exists(self, name: str) -> bool:
        """检查集合是否存在。"""
        if self._client is None:
            raise RuntimeError("Not connected to Milvus. Call startup() first.")

        return self._client.has_collection(name)

    def list_collections(self) -> list[str]:
        """列出所有集合名称。"""
        if self._client is None:
            raise RuntimeError("Not connected to Milvus. Call startup() first.")

        return self._client.list_collections()

    def get_collection_stats(self, name: str) -> dict[str, Any]:
        """获取集合统计信息。

        Returns:
            包含 count（向量数量）、dimension（维度）等信息的字典
        """
        if self._client is None:
            raise RuntimeError("Not connected to Milvus. Call startup() first.")

        if not self._client.has_collection(name):
            raise ValueError(f"Collection '{name}' does not exist")

        # 获取统计信息
        stats = self._client.get_collection_stats(name)

        # 描述信息
        desc = self._client.describe_collection(name)

        return {
            "name": name,
            "count": stats.get("row_count", 0),
            "dimension": desc.get("vector_dim", 0),
        }

    # ==================== Partition 管理（Milvus 特有功能）====================

    def create_partition(self, collection: str, partition_name: str) -> None:
        """创建分区（Milvus 特有功能）。

        Args:
            collection: 集合名称
            partition_name: 分区名称
        """
        if self._client is None:
            raise RuntimeError("Not connected to Milvus. Call startup() first.")

        if not self._client.has_collection(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        self._client.create_partition(
            collection_name=collection,
            partition_name=partition_name,
        )
        logger.info(f"Created partition '{partition_name}' in collection '{collection}'")

    def list_partitions(self, collection: str) -> list[str]:
        """列出集合的所有分区（Milvus 特有功能）。

        Args:
            collection: 集合名称

        Returns:
            分区名称列表
        """
        if self._client is None:
            raise RuntimeError("Not connected to Milvus. Call startup() first.")

        if not self._client.has_collection(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        return self._client.list_partitions(collection)

    def drop_partition(self, collection: str, partition_name: str) -> None:
        """删除分区（Milvus 特有功能）。

        Args:
            collection: 集合名称
            partition_name: 分区名称
        """
        if self._client is None:
            raise RuntimeError("Not connected to Milvus. Call startup() first.")

        if not self._client.has_collection(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        self._client.drop_partition(
            collection_name=collection,
            partition_name=partition_name,
        )
        logger.info(f"Dropped partition '{partition_name}' from collection '{collection}'")

    # ==================== 向量操作 ====================

    def insert(
        self,
        collection: str,
        documents: list[str],
        embeddings: list[list[float]],
        metadata: list[dict[str, Any]] | None = None,
        ids: list[str] | None = None,
        partition_name: str | None = None,
    ) -> list[str]:
        """插入向量。

        Args:
            collection: 集合名称
            documents: 文档文本列表
            embeddings: 向量列表
            metadata: 可选的元数据列表
            ids: 可选的自定义 ID 列表
            partition_name: 可选的分区名称（Milvus 特有）

        Returns:
            插入的文档 ID 列表
        """
        if self._client is None:
            raise RuntimeError("Not connected to Milvus. Call startup() first.")

        if not self._client.has_collection(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        # 参数校验
        if len(documents) != len(embeddings):
            raise ValueError("documents and embeddings must have same length")

        if metadata is not None and len(metadata) != len(documents):
            raise ValueError("metadata must have same length as documents")

        # 生成 ID
        if ids is None:
            ids = [str(uuid.uuid4()) for _ in range(len(documents))]
        elif len(ids) != len(documents):
            raise ValueError("ids must have same length as documents")

        # 准备元数据
        if metadata is None:
            metadata = [{} for _ in range(len(documents))]

        # 构建数据
        data = []
        for i in range(len(ids)):
            data.append({
                "id": ids[i],
                "embedding": embeddings[i],
                "document": documents[i],
                "metadata": metadata[i],
            })

        # 插入
        self._client.insert(
            collection_name=collection,
            data=data,
            partition_name=partition_name,
        )

        logger.debug(f"Inserted {len(ids)} vectors into collection '{collection}'")
        return ids

    async def ainsert(
        self,
        collection: str,
        documents: list[str],
        embeddings: list[list[float]],
        metadata: list[dict[str, Any]] | None = None,
        ids: list[str] | None = None,
    ) -> list[str]:
        """插入向量（异步）。"""
        return await asyncio.to_thread(
            self.insert, collection, documents, embeddings, metadata, ids
        )

    def get_by_id(self, collection: str, id: str) -> dict[str, Any] | None:
        """根据 ID 获取向量。

        Returns:
            包含 id、document、metadata、embedding 的字典，不存在则返回 None
        """
        results = self.get_by_ids(collection, [id])
        return results[0] if results else None

    def get_by_ids(self, collection: str, ids: list[str]) -> list[dict[str, Any] | None]:
        """批量获取向量。

        Returns:
            向量列表，不存在的 ID 对应 None
        """
        if self._client is None:
            raise RuntimeError("Not connected to Milvus. Call startup() first.")

        if not self._client.has_collection(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        # 查询
        results = self._client.get(
            collection_name=collection,
            ids=ids,
            output_fields=["id", "document", "metadata", "embedding"],
        )

        # 构建结果映射
        result_map = {r["id"]: r for r in results}

        # 按原始顺序返回，不存在的返回 None
        return [result_map.get(id) for id in ids]

    def update_metadata(
        self,
        collection: str,
        id: str,
        metadata: dict[str, Any],
    ) -> None:
        """更新向量的元数据（不改变向量本身）。"""
        # 新 API 也不支持直接更新，需要 upsert
        raise NotImplementedError("Milvus does not support direct metadata update. Use delete + insert instead.")

    def delete(self, collection: str, ids: list[str]) -> None:
        """删除向量。"""
        if self._client is None:
            raise RuntimeError("Not connected to Milvus. Call startup() first.")

        if not self._client.has_collection(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        self._client.delete(
            collection_name=collection,
            ids=ids,
        )

        logger.debug(f"Deleted {len(ids)} vectors from collection '{collection}'")

    async def adelete(self, collection: str, ids: list[str]) -> None:
        """删除向量（异步）。"""
        await asyncio.to_thread(self.delete, collection, ids)

    def count(self, collection: str, filter: dict[str, Any] | None = None) -> int:
        """统计向量数量。

        Args:
            collection: 集合名称
            filter: 可选的过滤条件

        Returns:
            满足条件的向量数量
        """
        if self._client is None:
            raise RuntimeError("Not connected to Milvus. Call startup() first.")

        if not self._client.has_collection(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        # 新 API 简化了统计
        stats = self._client.get_collection_stats(collection)
        total_count = stats.get("row_count", 0)

        if filter is None:
            return total_count

        # 带过滤条件的统计（需要查询）
        expr = FilterConverter.to_milvus_expr(filter)
        results = self._client.query(
            collection_name=collection,
            filter=expr,
            output_fields=["count(*)"],
        )
        return len(results)

    # ==================== 相似度搜索 ====================

    def similarity_search(
        self,
        collection: str,
        query_embedding: list[float],
        k: int = 10,
        filter: dict[str, Any] | None = None,
        score_threshold: float | None = None,
        partition_names: list[str] | None = None,  # Milvus 特有参数
    ) -> list[dict[str, Any]]:
        """相似度搜索。

        Args:
            collection: 集合名称
            query_embedding: 查询向量
            k: 返回结果数量
            filter: 可选的过滤条件
            score_threshold: 可选的最小相似度阈值
            partition_names: 可选的分区列表（Milvus 特有）

        Returns:
            搜索结果列表，按相似度从高到低排序
        """
        if self._client is None:
            raise RuntimeError("Not connected to Milvus. Call startup() first.")

        if not self._client.has_collection(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        # 转换过滤条件
        filter_expr = FilterConverter.to_milvus_expr(filter) if filter else ""

        # 执行搜索
        results = self._client.search(
            collection_name=collection,
            data=[query_embedding],
            limit=k,
            filter=filter_expr,
            output_fields=["id", "document", "metadata"],
            search_params={"metric_type": "COSINE", "params": {"nprobe": 10}},
            partition_names=partition_names,
        )

        # 格式化结果
        formatted_results = []
        for hits in results:
            for hit in hits:
                if score_threshold is None or hit["distance"] >= score_threshold:
                    formatted_results.append({
                        "id": hit["id"],
                        "document": hit["entity"].get("document"),
                        "metadata": hit["entity"].get("metadata", {}),
                        "score": hit["distance"],
                    })

        return formatted_results

    async def asimilarity_search(
        self,
        collection: str,
        query_embedding: list[float],
        k: int = 10,
        filter: dict[str, Any] | None = None,
        score_threshold: float | None = None,
    ) -> list[dict[str, Any]]:
        """相似度搜索（异步）。"""
        return await asyncio.to_thread(
            self.similarity_search, collection, query_embedding, k, filter, score_threshold
        )

    # ==================== 多集合搜索 ====================

    async def amulti_collection_search(
        self,
        collections: list[str],
        query_embedding: list[float],
        k: int = 10,
        filter: dict[str, Any] | None = None,
        per_collection_k: int | None = None,
    ) -> list[dict[str, Any]]:
        """在多个集合中并发搜索并合并结果（异步）。"""
        if not collections:
            return []

        if per_collection_k is None:
            per_collection_k = k

        async def search_one(collection_name: str):
            try:
                results = await self.asimilarity_search(
                    collection=collection_name,
                    query_embedding=query_embedding,
                    k=per_collection_k,
                    filter=filter,
                )
                # 标记来源
                for result in results:
                    result["_collection"] = collection_name
                return results
            except Exception as e:
                logger.warning(f"Search failed for collection {collection_name}: {e}")
                return []

        # 并发搜索
        results_list = await asyncio.gather(
            *[search_one(c) for c in collections],
            return_exceptions=False,
        )

        # 合并所有结果
        all_results = []
        for results in results_list:
            all_results.extend(results)

        # 排序 + top-k
        all_results.sort(key=lambda x: x["score"], reverse=True)
        return all_results[:k]
