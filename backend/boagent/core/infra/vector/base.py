"""向量数据库抽象基类。"""

from abc import ABC, abstractmethod
from typing import Any


class BaseVectorStore(ABC):
    """向量数据库抽象基类。

    业务模块可以继承此类添加业务语义方法，
    但核心的 CRUD 操作在这里定义。
    """

    @abstractmethod
    def connect(self) -> None:
        """建立连接。"""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """关闭连接。"""
        pass

    @abstractmethod
    def create_collection(
        self,
        name: str,
        dimension: int,
        **kwargs: Any,
    ) -> None:
        """创建集合/索引。

        Args:
            name: 集合名称
            dimension: 向量维度
            **kwargs: 其他参数（如元数据字段定义）
        """
        pass

    @abstractmethod
    def insert(
        self,
        collection: str,
        documents: list[str],
        embeddings: list[list[float]],
        metadata: list[dict[str, Any]] | None = None,
    ) -> list[str]:
        """插入文档和向量。

        Args:
            collection: 集合名称
            documents: 文档文本列表
            embeddings: 向量列表（预先计算好）
            metadata: 可选的元数据列表

        Returns:
            插入的文档 ID 列表
        """
        pass

    @abstractmethod
    def similarity_search(
        self,
        collection: str,
        query_embedding: list[float],
        k: int = 10,
        filter: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """相似度搜索。

        Args:
            collection: 集合名称
            query_embedding: 查询向量
            k: 返回的结果数量
            filter: 可选的元数据过滤条件

        Returns:
            搜索结果列表，每个结果包含 id, document, metadata, score
        """
        pass

    @abstractmethod
    def delete(
        self,
        collection: str,
        ids: list[str],
    ) -> None:
        """删除向量。

        Args:
            collection: 集合名称
            ids: 要删除的文档 ID 列表
        """
        pass
