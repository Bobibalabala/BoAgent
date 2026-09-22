"""向量数据库抽象基类。

定义所有向量库的共有核心接口。
具体实现类（MilvusClient、ChromaClient）可以在各自文件中扩展特有能力。
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseVectorStore(ABC):
    """向量数据库抽象基类。

    定义所有向量库都必须实现的核心接口：
    - 生命周期管理（startup/shutdown）
    - 集合管理（create/drop/list/exists/stats）
    - 向量操作（insert/get/delete/update/count）
    - 相似度搜索（similarity_search）
    - 多集合搜索（multi_collection_search）

    具体实现类可以在各自文件中添加特有方法。
    例如：MilvusClient 可以添加 Partition 管理方法。
    """

    # ==================== 生命周期管理 ====================

    @abstractmethod
    def startup(self) -> None:
        """启动（同步）：建立连接、初始化资源。"""

    @abstractmethod
    async def astartup(self) -> None:
        """启动（异步）：建立连接、初始化资源。"""

    @abstractmethod
    def shutdown(self) -> None:
        """关闭（同步）：释放所有连接和资源。"""

    @abstractmethod
    async def ashutdown(self) -> None:
        """关闭（异步）：释放所有连接和资源。"""

    @abstractmethod
    def health_check(self) -> bool:
        """健康检查。

        Returns:
            True 表示连接正常，False 表示异常
        """

    # ==================== 集合管理 ====================

    @abstractmethod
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
            **kwargs: 其他实现特定的参数
        """

    @abstractmethod
    async def acreate_collection(
        self,
        name: str,
        dimension: int,
        metric_type: str = "COSINE",
        **kwargs: Any,
    ) -> None:
        """创建集合（异步）。"""

    @abstractmethod
    def drop_collection(self, name: str) -> None:
        """删除集合及其所有数据。"""

    @abstractmethod
    async def adrop_collection(self, name: str) -> None:
        """删除集合（异步）。"""

    @abstractmethod
    def collection_exists(self, name: str) -> bool:
        """检查集合是否存在。"""

    @abstractmethod
    def list_collections(self) -> list[str]:
        """列出所有集合名称。"""

    @abstractmethod
    def get_collection_stats(self, name: str) -> dict[str, Any]:
        """获取集合统计信息。

        Returns:
            包含 count（向量数量）、dimension（维度）等信息的字典
        """

    # ==================== 向量操作 ====================

    @abstractmethod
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
            embeddings: 向量列表（预先计算好）
            metadata: 可选的元数据列表
            ids: 可选的自定义 ID 列表

        Returns:
            插入的文档 ID 列表
        """

    @abstractmethod
    async def ainsert(
        self,
        collection: str,
        documents: list[str],
        embeddings: list[list[float]],
        metadata: list[dict[str, Any]] | None = None,
        ids: list[str] | None = None,
    ) -> list[str]:
        """插入向量（异步）。"""

    @abstractmethod
    def get_by_id(self, collection: str, id: str) -> dict[str, Any] | None:
        """根据 ID 获取向量。

        Returns:
            包含 id、document、metadata、embedding 的字典，不存在则返回 None
        """

    @abstractmethod
    def get_by_ids(self, collection: str, ids: list[str]) -> list[dict[str, Any] | None]:
        """批量获取向量。

        Returns:
            向量列表，不存在的 ID 对应 None
        """

    @abstractmethod
    def update_metadata(
        self,
        collection: str,
        id: str,
        metadata: dict[str, Any],
    ) -> None:
        """更新向量的元数据（不改变向量本身）。"""

    @abstractmethod
    def delete(self, collection: str, ids: list[str]) -> None:
        """删除向量。"""

    @abstractmethod
    async def adelete(self, collection: str, ids: list[str]) -> None:
        """删除向量（异步）。"""

    @abstractmethod
    def count(self, collection: str, filter: dict[str, Any] | None = None) -> int:
        """统计向量数量。

        Args:
            collection: 集合名称
            filter: 可选的过滤条件

        Returns:
            满足条件的向量数量
        """

    # ==================== 相似度搜索 ====================

    @abstractmethod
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
            filter: 可选的过滤条件（统一格式）
            score_threshold: 可选的最小相似度阈值

        Returns:
            搜索结果列表，每个结果包含：
            - id: 文档 ID
            - document: 文档文本
            - metadata: 元数据
            - score: 相似度分数

            结果按相似度从高到低排序
        """

    @abstractmethod
    async def asimilarity_search(
        self,
        collection: str,
        query_embedding: list[float],
        k: int = 10,
        filter: dict[str, Any] | None = None,
        score_threshold: float | None = None,
    ) -> list[dict[str, Any]]:
        """相似度搜索（异步）。"""

    # ==================== 多集合搜索 ====================

    @abstractmethod
    async def amulti_collection_search(
        self,
        collections: list[str],
        query_embedding: list[float],
        k: int = 10,
        filter: dict[str, Any] | None = None,
        per_collection_k: int | None = None,
    ) -> list[dict[str, Any]]:
        """在多个集合中并发搜索并合并结果（异步）。

        Args:
            collections: 集合名称列表
            query_embedding: 查询向量
            k: 最终返回的 top-k 结果数量
            filter: 过滤条件（应用于所有集合）
            per_collection_k: 每个集合取多少个结果（默认等于 k）

        Returns:
            合并后的 top-k 结果，每个结果额外包含 _collection 字段标识来源
        """
