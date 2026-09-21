"""全文搜索抽象基类。"""

from abc import ABC, abstractmethod
from typing import Any


class BaseSearchClient(ABC):
    """全文搜索抽象基类。

    业务模块可以继承此类添加业务语义方法，
    但核心的索引和搜索操作在这里定义。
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
    def create_index(
        self,
        name: str,
        mappings: dict[str, Any],
    ) -> None:
        """创建索引。

        Args:
            name: 索引名称
            mappings: 字段映射定义
        """
        pass

    @abstractmethod
    def delete_index(self, name: str) -> None:
        """删除索引。

        Args:
            name: 索引名称
        """
        pass

    @abstractmethod
    def exists_index(self, name: str) -> bool:
        """检查索引是否存在。

        Args:
            name: 索引名称

        Returns:
            是否存在
        """
        pass

    @abstractmethod
    def index_document(
        self,
        index: str,
        doc_id: str,
        document: dict[str, Any],
    ) -> None:
        """索引文档。

        Args:
            index: 索引名称
            doc_id: 文档 ID
            document: 文档内容
        """
        pass

    @abstractmethod
    def bulk_index(
        self,
        index: str,
        documents: list[dict[str, Any]],
    ) -> None:
        """批量索引文档。

        Args:
            index: 索引名称
            documents: 文档列表（每个文档需包含 id 字段）
        """
        pass

    @abstractmethod
    def search(
        self,
        index: str,
        query: str,
        filters: dict[str, Any] | None = None,
        offset: int = 0,
        limit: int = 10,
        highlight: bool = False,
    ) -> dict[str, Any]:
        """全文搜索。

        Args:
            index: 索引名称
            query: 搜索查询
            filters: 可选的过滤条件
            offset: 偏移量
            limit: 返回数量
            highlight: 是否高亮显示

        Returns:
            搜索结果（包含 total, hits 等）
        """
        pass

    @abstractmethod
    def delete_document(self, index: str, doc_id: str) -> None:
        """删除文档。

        Args:
            index: 索引名称
            doc_id: 文档 ID
        """
        pass

    @abstractmethod
    def delete_by_query(
        self,
        index: str,
        query: dict[str, Any],
    ) -> None:
        """按查询删除文档。

        Args:
            index: 索引名称
            query: 查询条件
        """
        pass

    @abstractmethod
    def aggregate(
        self,
        index: str,
        aggregations: dict[str, Any],
    ) -> dict[str, Any]:
        """聚合查询。

        Args:
            index: 索引名称
            aggregations: 聚合定义

        Returns:
            聚合结果
        """
        pass
