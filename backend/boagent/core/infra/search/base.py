"""全文搜索抽象基类。"""

from abc import ABC, abstractmethod
from typing import Any


class BaseSearchClient(ABC):
    """定义全文搜索客户端的同步和异步公共接口。"""

    @abstractmethod
    def startup(self) -> None:
        """启动同步客户端。"""

    @abstractmethod
    async def astartup(self) -> None:
        """启动异步客户端。"""

    @abstractmethod
    def shutdown(self) -> None:
        """关闭同步客户端。"""

    @abstractmethod
    async def ashutdown(self) -> None:
        """关闭异步客户端。"""

    @abstractmethod
    def health_check(self) -> bool:
        """检查客户端连接是否健康。"""

    @abstractmethod
    def create_index(
        self,
        name: str,
        mappings: dict[str, Any],
    ) -> None:
        """创建索引。"""

    @abstractmethod
    async def acreate_index(
        self,
        name: str,
        mappings: dict[str, Any],
    ) -> None:
        """异步创建索引。"""

    @abstractmethod
    def delete_index(self, name: str) -> None:
        """删除索引。"""

    @abstractmethod
    async def adelete_index(self, name: str) -> None:
        """异步删除索引。"""

    @abstractmethod
    def exists_index(self, name: str) -> bool:
        """检查索引是否存在。"""

    @abstractmethod
    async def aexists_index(self, name: str) -> bool:
        """异步检查索引是否存在。"""

    @abstractmethod
    def index_document(
        self,
        index: str,
        doc_id: str,
        document: dict[str, Any],
    ) -> None:
        """索引单个文档。"""

    @abstractmethod
    async def aindex_document(
        self,
        index: str,
        doc_id: str,
        document: dict[str, Any],
    ) -> None:
        """异步索引单个文档。"""

    @abstractmethod
    def bulk_index(
        self,
        index: str,
        documents: list[dict[str, Any]],
    ) -> None:
        """批量索引文档；每个文档必须包含 `id` 字段。"""

    @abstractmethod
    async def abulk_index(
        self,
        index: str,
        documents: list[dict[str, Any]],
    ) -> None:
        """异步批量索引文档。"""

    @abstractmethod
    def get_by_id(
        self,
        index: str,
        doc_id: str,
    ) -> dict[str, Any] | None:
        """根据 ID 获取文档，不存在时返回 None。"""

    @abstractmethod
    async def aget_by_id(
        self,
        index: str,
        doc_id: str,
    ) -> dict[str, Any] | None:
        """异步根据 ID 获取文档。"""

    @abstractmethod
    def get_by_ids(
        self,
        index: str,
        doc_ids: list[str],
    ) -> list[dict[str, Any] | None]:
        """批量根据 ID 获取文档。"""

    @abstractmethod
    async def aget_by_ids(
        self,
        index: str,
        doc_ids: list[str],
    ) -> list[dict[str, Any] | None]:
        """异步批量根据 ID 获取文档。"""

    @abstractmethod
    def update_document(
        self,
        index: str,
        doc_id: str,
        document: dict[str, Any],
        partial: bool = False,
    ) -> None:
        """全量或部分更新文档。"""

    @abstractmethod
    async def aupdate_document(
        self,
        index: str,
        doc_id: str,
        document: dict[str, Any],
        partial: bool = False,
    ) -> None:
        """异步全量或部分更新文档。"""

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
        """全文搜索并返回统一结果格式。"""

    @abstractmethod
    async def asearch(
        self,
        index: str,
        query: str,
        filters: dict[str, Any] | None = None,
        offset: int = 0,
        limit: int = 10,
        highlight: bool = False,
    ) -> dict[str, Any]:
        """异步全文搜索并返回统一结果格式。"""

    @abstractmethod
    def delete_document(self, index: str, doc_id: str) -> None:
        """删除文档；文档不存在时视为成功。"""

    @abstractmethod
    async def adelete_document(self, index: str, doc_id: str) -> None:
        """异步删除文档。"""

    @abstractmethod
    def delete_by_query(
        self,
        index: str,
        query: dict[str, Any],
    ) -> None:
        """按查询删除文档。"""

    @abstractmethod
    def aggregate(
        self,
        index: str,
        aggregations: dict[str, Any],
    ) -> dict[str, Any]:
        """执行聚合查询。"""
