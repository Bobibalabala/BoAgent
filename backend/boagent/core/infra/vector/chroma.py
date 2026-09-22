"""ChromaDB 向量数据库客户端。"""

import logging
from typing import Any, ClassVar

from boagent.core.config import settings
from boagent.core.infra.vector.base import BaseVectorStore
from boagent.core.infra.vector.filter import FilterConverter

logger = logging.getLogger(__name__)


class ChromaClient(BaseVectorStore):
    """ChromaDB 向量数据库客户端实现。

    本地开发/测试环境向量存储，支持：
    - 纯 Python 实现，无需额外服务
    - 自动持久化到本地文件
    - 完整的向量 CRUD 和相似度搜索

    不支持 Partition（Milvus 特有功能）。

    配置从 settings 读取：
    - chroma_persist_directory
    """

    _instance: ClassVar["ChromaClient | None"] = None

    def __new__(
        cls,
        persist_directory: str | None = None,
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
        persist_directory: str | None = None,
        singleton: bool = True,
    ):
        """初始化 ChromaDB 客户端。

        Args:
            persist_directory: 持久化目录（默认使用 settings.chroma_persist_directory）
            singleton: 是否使用单例模式（默认 True）
        """
        # 单例模式下避免重复初始化
        if singleton and hasattr(self, "_initialized"):
            return

        self.persist_directory = persist_directory or settings.chroma_persist_directory
        self._client = None
        self._initialized = True

    @classmethod
    def reset_singleton(cls) -> None:
        """重置单例（测试用）。"""
        cls._instance = None

    # ==================== 生命周期管理 ====================

    def startup(self) -> None:
        """启动：初始化 ChromaDB 客户端。"""
        if self._client is not None:
            logger.warning("ChromaClient already initialized")
            return

        try:
            import chromadb

            # 创建持久化客户端
            self._client = chromadb.PersistentClient(path=self.persist_directory)
            logger.info(f"Initialized ChromaDB at {self.persist_directory}")

        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise

    async def astartup(self) -> None:
        """启动（异步）：初始化 ChromaDB 客户端。"""
        self.startup()

    def shutdown(self) -> None:
        """关闭：释放 ChromaDB 资源。"""
        if self._client is None:
            return

        # ChromaDB 会自动持久化，无需显式关闭
        self._client = None
        logger.info("ChromaDB client closed")

    async def ashutdown(self) -> None:
        """关闭（异步）：释放 ChromaDB 资源。"""
        self.shutdown()

    def health_check(self) -> bool:
        """健康检查。

        Returns:
            True 表示客户端正常，False 表示异常
        """
        try:
            return self._client is not None and self._client.heartbeat() > 0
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
            dimension: 向量维度（ChromaDB 会自动推断，此参数仅用于校验）
            metric_type: 距离度量类型（l2, ip, cosine）
            **kwargs: 其他参数
        """
        if self._client is None:
            raise RuntimeError("Not connected. Call startup() first.")

        # 映射度量类型
        distance_map = {
            "COSINE": "cosine",
            "L2": "l2",
            "IP": "ip",
        }
        distance = distance_map.get(metric_type.upper(), "cosine")

        try:
            # 检查是否已存在
            try:
                self._client.get_collection(name=name)
                raise ValueError(f"Collection '{name}' already exists")
            except Exception:
                # 不存在，继续创建
                pass

            # 创建集合
            metadata = {"dimension": dimension, **kwargs.get("metadata", {})}
            self._client.create_collection(
                name=name,
                metadata=metadata,
                embedding_function=None,  # 我们提供预计算的向量
            )

            logger.info(f"Created collection '{name}' with dimension {dimension}")

        except ValueError:
            # 已存在的异常需要重新抛出
            raise
        except Exception as e:
            logger.error(f"Failed to create collection: {e}")
            raise

    async def acreate_collection(
        self,
        name: str,
        dimension: int,
        metric_type: str = "COSINE",
        **kwargs: Any,
    ) -> None:
        """创建集合（异步）。"""
        self.create_collection(name, dimension, metric_type, **kwargs)

    def drop_collection(self, name: str) -> None:
        """删除集合及其所有数据。"""
        if self._client is None:
            raise RuntimeError("Not connected. Call startup() first.")

        try:
            self._client.delete_collection(name=name)
            logger.info(f"Dropped collection '{name}'")
        except Exception as e:
            logger.warning(f"Failed to drop collection '{name}': {e}")

    async def adrop_collection(self, name: str) -> None:
        """删除集合（异步）。"""
        self.drop_collection(name)

    def collection_exists(self, name: str) -> bool:
        """检查集合是否存在。"""
        if self._client is None:
            raise RuntimeError("Not connected. Call startup() first.")

        try:
            self._client.get_collection(name=name)
            return True
        except Exception:
            return False

    def list_collections(self) -> list[str]:
        """列出所有集合名称。"""
        if self._client is None:
            raise RuntimeError("Not connected. Call startup() first.")

        collections = self._client.list_collections()
        return [c.name for c in collections]

    def get_collection_stats(self, name: str) -> dict[str, Any]:
        """获取集合统计信息。

        Returns:
            包含 count（向量数量）、dimension（维度）等信息的字典
        """
        if self._client is None:
            raise RuntimeError("Not connected. Call startup() first.")

        if not self.collection_exists(name):
            raise ValueError(f"Collection '{name}' does not exist")

        collection = self._client.get_collection(name=name)

        stats = {
            "name": name,
            "count": collection.count(),
            "metadata": collection.metadata,
        }

        # 尝试从 metadata 获取维度
        if "dimension" in collection.metadata:
            stats["dimension"] = collection.metadata["dimension"]

        return stats

    # ==================== 向量操作 ====================

    def insert(
        self,
        collection: str,
        documents: list[str],
        embeddings: list[list[float]],
        metadata: list[dict[str, Any]] | None = None,
        ids: list[str] | None = None,
    ) -> list[str]:
        """插入向量。

        Args:
            collection: 集合名称
            documents: 文档文本列表
            embeddings: 向量列表
            metadata: 可选的元数据列表
            ids: 可选的自定义 ID 列表

        Returns:
            插入的文档 ID 列表
        """
        if self._client is None:
            raise RuntimeError("Not connected. Call startup() first.")

        if not self.collection_exists(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        # 参数校验
        if len(documents) != len(embeddings):
            raise ValueError("documents and embeddings must have same length")

        if metadata is not None and len(metadata) != len(documents):
            raise ValueError("metadata must have same length as documents")

        # 生成 ID
        if ids is None:
            import uuid
            ids = [str(uuid.uuid4()) for _ in range(len(documents))]
        elif len(ids) != len(documents):
            raise ValueError("ids must have same length as documents")

        # 准备元数据
        if metadata is None:
            metadata = [{} for _ in range(len(documents))]

        # 插入数据
        coll = self._client.get_collection(name=collection)
        coll.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadata,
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
        return self.insert(collection, documents, embeddings, metadata, ids)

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
            raise RuntimeError("Not connected. Call startup() first.")

        if not self.collection_exists(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        coll = self._client.get_collection(name=collection)

        # 查询
        results = coll.get(
            ids=ids,
            include=["documents", "metadatas", "embeddings"],
        )

        # 构建结果映射
        result_map = {}
        for i, id in enumerate(results["ids"]):
            result_map[id] = {
                "id": id,
                "document": results["documents"][i] if results["documents"] else None,
                "metadata": results["metadatas"][i] if results["metadatas"] else {},
                "embedding": results["embeddings"][i] if results["embeddings"] else None,
            }

        # 按原始顺序返回
        return [result_map.get(id) for id in ids]

    def update_metadata(
        self,
        collection: str,
        id: str,
        metadata: dict[str, Any],
    ) -> None:
        """更新向量的元数据（不改变向量本身）。"""
        if self._client is None:
            raise RuntimeError("Not connected. Call startup() first.")

        if not self.collection_exists(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        coll = self._client.get_collection(name=collection)
        coll.update(ids=[id], metadatas=[metadata])

        logger.debug(f"Updated metadata for vector '{id}' in collection '{collection}'")

    def delete(self, collection: str, ids: list[str]) -> None:
        """删除向量。"""
        if self._client is None:
            raise RuntimeError("Not connected. Call startup() first.")

        if not self.collection_exists(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        coll = self._client.get_collection(name=collection)
        coll.delete(ids=ids)

        logger.debug(f"Deleted {len(ids)} vectors from collection '{collection}'")

    async def adelete(self, collection: str, ids: list[str]) -> None:
        """删除向量（异步）。"""
        self.delete(collection, ids)

    def count(self, collection: str, filter: dict[str, Any] | None = None) -> int:
        """统计向量数量。

        Args:
            collection: 集合名称
            filter: 可选的过滤条件

        Returns:
            满足条件的向量数量
        """
        if self._client is None:
            raise RuntimeError("Not connected. Call startup() first.")

        if not self.collection_exists(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        coll = self._client.get_collection(name=collection)

        if filter is None:
            return coll.count()

        # 带过滤条件的统计
        where = FilterConverter.to_chroma_filter(filter)
        results = coll.get(where=where, include=[])
        return len(results["ids"])

    # ==================== 相似度搜索 ====================

    def similarity_search(
        self,
        collection: str,
        query_embedding: list[float],
        k: int = 10,
        filter: dict[str, Any] | None = None,
        score_threshold: float | None = None,
    ) -> list[dict[str, Any]]:
        """相似度搜索。

        Args:
            collection: 集合名称
            query_embedding: 查询向量
            k: 返回结果数量
            filter: 可选的过滤条件
            score_threshold: 可选的最小相似度阈值

        Returns:
            搜索结果列表，按相似度从高到低排序
        """
        if self._client is None:
            raise RuntimeError("Not connected. Call startup() first.")

        if not self.collection_exists(collection):
            raise ValueError(f"Collection '{collection}' does not exist")

        coll = self._client.get_collection(name=collection)

        # 转换过滤条件
        where = FilterConverter.to_chroma_filter(filter) if filter else None

        # 执行搜索
        results = coll.query(
            query_embeddings=[query_embedding],
            n_results=k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        # 格式化结果
        formatted_results = []
        if results["ids"] and len(results["ids"]) > 0:
            for i in range(len(results["ids"][0])):
                # ChromaDB 返回距离，需要转换为相似度分数
                # 假设使用 cosine，距离越小相似度越高
                # score = 1 - distance (对于 cosine)
                distance = results["distances"][0][i]
                score = 1 - distance  # 简化处理

                if score_threshold is None or score >= score_threshold:
                    formatted_results.append({
                        "id": results["ids"][0][i],
                        "document": results["documents"][0][i] if results["documents"] else None,
                        "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                        "score": score,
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
        return self.similarity_search(collection, query_embedding, k, filter, score_threshold)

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
        import asyncio

        if not collections:
            return []

        if per_collection_k is None:
            per_collection_k = k

        async def search_one(collection_name: str):
            try:
                results = self.similarity_search(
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
