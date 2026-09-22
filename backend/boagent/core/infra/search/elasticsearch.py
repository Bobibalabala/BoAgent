"""Elasticsearch 全文搜索客户端。"""

from collections.abc import Mapping
from typing import Any, ClassVar

from elasticsearch import AsyncElasticsearch
from elasticsearch import Elasticsearch
from elasticsearch import NotFoundError

from boagent.core.config import settings
from boagent.core.infra.search.base import BaseSearchClient


class ElasticsearchClient(BaseSearchClient):
    """提供 Elasticsearch 的同步和异步基础设施操作。"""

    _instance: ClassVar["ElasticsearchClient | None"] = None

    def __new__(
        cls,
        hosts: list[str] | None = None,
        max_retries: int | None = None,
        timeout: int | None = None,
        singleton: bool = True,
    ) -> "ElasticsearchClient":
        """创建客户端实例。"""
        if not singleton:
            return super().__new__(cls)
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(
        self,
        hosts: list[str] | None = None,
        max_retries: int | None = None,
        timeout: int | None = None,
        singleton: bool = True,
    ) -> None:
        """初始化客户端配置。

        :param hosts: Elasticsearch 节点地址列表。
        :param max_retries: 请求最大重试次数。
        :param timeout: 请求超时时间（秒）。
        :param singleton: 是否使用进程内单例。
        """
        if getattr(self, "_initialized", False):
            return

        self.hosts = hosts or [settings.elasticsearch_url]
        self.max_retries = (
            max_retries
            if max_retries is not None
            else getattr(settings, "elasticsearch_max_retries", 3)
        )
        self.timeout = (
            timeout
            if timeout is not None
            else getattr(settings, "elasticsearch_timeout", 30)
        )
        self._client: Elasticsearch | None = None
        self._async_client: AsyncElasticsearch | None = None
        self._is_started = False
        self._initialized = True

    def startup(self) -> None:
        """创建同步客户端并验证连接。"""
        if self._client is not None:
            self._is_started = True
            return

        client = Elasticsearch(
            self.hosts,
            max_retries=self.max_retries,
            request_timeout=self.timeout,
        )
        try:
            if not client.ping():
                raise ConnectionError("Elasticsearch ping failed")
        except Exception as exc:
            client.close()
            if isinstance(exc, ConnectionError):
                raise
            raise ConnectionError("Unable to connect to Elasticsearch") from exc

        self._client = client
        self._is_started = True

    async def astartup(self) -> None:
        """创建异步客户端并验证连接。"""
        if self._async_client is not None:
            self._is_started = True
            return

        client = AsyncElasticsearch(
            self.hosts,
            max_retries=self.max_retries,
            request_timeout=self.timeout,
        )
        try:
            if not await client.ping():
                raise ConnectionError("Elasticsearch ping failed")
        except Exception as exc:
            await client.close()
            if isinstance(exc, ConnectionError):
                raise
            raise ConnectionError("Unable to connect to Elasticsearch") from exc

        self._async_client = client
        self._is_started = True

    def shutdown(self) -> None:
        """关闭同步客户端并释放连接池。"""
        if self._client is not None:
            self._client.close()
            self._client = None
        self._is_started = self._async_client is not None

    async def ashutdown(self) -> None:
        """关闭异步客户端并释放连接池。"""
        if self._async_client is not None:
            await self._async_client.close()
            self._async_client = None
        self._is_started = self._client is not None

    def health_check(self) -> bool:
        """检查已启动的客户端连接。"""
        try:
            if self._client is not None:
                return bool(self._client.ping())
            return self._async_client is not None and self._is_started
        except Exception:
            return False

    def _sync_client(self) -> Elasticsearch:
        """返回已启动的同步客户端。"""
        if self._client is None:
            raise RuntimeError("Elasticsearch sync client is not started")
        return self._client

    def _async_client_or_raise(self) -> AsyncElasticsearch:
        """返回已启动的异步客户端。"""
        if self._async_client is None:
            raise RuntimeError("Elasticsearch async client is not started")
        return self._async_client

    @staticmethod
    def _build_query(
        query: str,
        filters: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """构造全文查询及简单字段过滤条件。"""
        must: dict[str, Any]
        if query:
            must = {"multi_match": {"query": query}}
        else:
            must = {"match_all": {}}

        filter_clauses: list[dict[str, Any]] = []
        for field, value in (filters or {}).items():
            if isinstance(value, Mapping):
                filter_clauses.append({"range": {field: dict(value)}})
            elif isinstance(value, list):
                filter_clauses.append({"terms": {field: value}})
            else:
                filter_clauses.append({"term": {field: value}})

        if not filter_clauses:
            return must
        return {"bool": {"must": [must], "filter": filter_clauses}}

    @staticmethod
    def _format_search_response(response: Any) -> dict[str, Any]:
        """将 Elasticsearch 响应转换为统一结构。"""
        body = response.body if hasattr(response, "body") else response
        raw_hits = body.get("hits", {})
        raw_total = raw_hits.get("total", 0)
        total = raw_total.get("value", 0) if isinstance(raw_total, Mapping) else raw_total
        hits = []
        for hit in raw_hits.get("hits", []):
            hits.append(
                {
                    "id": hit.get("_id"),
                    "score": hit.get("_score"),
                    "source": hit.get("_source", {}),
                    "highlight": hit.get("highlight"),
                }
            )
        return {
            "total": int(total),
            "hits": hits,
            "took": body.get("took", 0),
        }

    def create_index(
        self,
        name: str,
        mappings: dict[str, Any],
    ) -> None:
        """创建索引。"""
        self._sync_client().indices.create(index=name, mappings=mappings)

    async def acreate_index(
        self,
        name: str,
        mappings: dict[str, Any],
    ) -> None:
        """异步创建索引。"""
        await self._async_client_or_raise().indices.create(
            index=name,
            mappings=mappings,
        )

    def delete_index(self, name: str) -> None:
        """删除索引。"""
        self._sync_client().indices.delete(index=name)

    async def adelete_index(self, name: str) -> None:
        """异步删除索引。"""
        await self._async_client_or_raise().indices.delete(index=name)

    def exists_index(self, name: str) -> bool:
        """检查索引是否存在。"""
        return bool(self._sync_client().indices.exists(index=name))

    async def aexists_index(self, name: str) -> bool:
        """异步检查索引是否存在。"""
        return bool(await self._async_client_or_raise().indices.exists(index=name))

    def index_document(
        self,
        index: str,
        doc_id: str,
        document: dict[str, Any],
    ) -> None:
        """索引单个文档。"""
        self._sync_client().index(index=index, id=doc_id, document=document)

    async def aindex_document(
        self,
        index: str,
        doc_id: str,
        document: dict[str, Any],
    ) -> None:
        """异步索引单个文档。"""
        await self._async_client_or_raise().index(
            index=index,
            id=doc_id,
            document=document,
        )

    @staticmethod
    def _bulk_operations(
        index: str,
        documents: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """构造 Elasticsearch bulk 操作列表。"""
        operations: list[dict[str, Any]] = []
        for document in documents:
            if "id" not in document:
                raise ValueError("Each bulk document must contain an 'id' field")
            doc_id = document["id"]
            source = {key: value for key, value in document.items() if key != "id"}
            operations.extend(
                [
                    {"index": {"_index": index, "_id": doc_id}},
                    source,
                ]
            )
        return operations

    def bulk_index(
        self,
        index: str,
        documents: list[dict[str, Any]],
    ) -> None:
        """批量索引文档。"""
        if not documents:
            return
        self._sync_client().bulk(operations=self._bulk_operations(index, documents))

    async def abulk_index(
        self,
        index: str,
        documents: list[dict[str, Any]],
    ) -> None:
        """异步批量索引文档。"""
        if not documents:
            return
        await self._async_client_or_raise().bulk(
            operations=self._bulk_operations(index, documents),
        )

    def get_by_id(
        self,
        index: str,
        doc_id: str,
    ) -> dict[str, Any] | None:
        """根据 ID 获取文档。"""
        try:
            response = self._sync_client().get(index=index, id=doc_id)
        except NotFoundError:
            return None
        return {"id": response["_id"], "source": response.get("_source", {})}

    async def aget_by_id(
        self,
        index: str,
        doc_id: str,
    ) -> dict[str, Any] | None:
        """异步根据 ID 获取文档。"""
        try:
            response = await self._async_client_or_raise().get(index=index, id=doc_id)
        except NotFoundError:
            return None
        return {"id": response["_id"], "source": response.get("_source", {})}

    def get_by_ids(
        self,
        index: str,
        doc_ids: list[str],
    ) -> list[dict[str, Any] | None]:
        """批量根据 ID 获取文档。"""
        response = self._sync_client().mget(index=index, ids=doc_ids)
        return self._format_mget_response(response, doc_ids)

    async def aget_by_ids(
        self,
        index: str,
        doc_ids: list[str],
    ) -> list[dict[str, Any] | None]:
        """异步批量根据 ID 获取文档。"""
        response = await self._async_client_or_raise().mget(index=index, ids=doc_ids)
        return self._format_mget_response(response, doc_ids)

    @staticmethod
    def _format_mget_response(
        response: Any,
        doc_ids: list[str],
    ) -> list[dict[str, Any] | None]:
        """格式化批量读取响应并保持输入顺序。"""
        body = response.body if hasattr(response, "body") else response
        by_id = {
            item["_id"]: {"id": item["_id"], "source": item.get("_source", {})}
            for item in body.get("docs", [])
            if item.get("found", False)
        }
        return [by_id.get(doc_id) for doc_id in doc_ids]

    def update_document(
        self,
        index: str,
        doc_id: str,
        document: dict[str, Any],
        partial: bool = False,
    ) -> None:
        """全量或部分更新文档。"""
        client = self._sync_client()
        if partial:
            client.update(index=index, id=doc_id, doc=document)
        else:
            client.index(index=index, id=doc_id, document=document)

    async def aupdate_document(
        self,
        index: str,
        doc_id: str,
        document: dict[str, Any],
        partial: bool = False,
    ) -> None:
        """异步全量或部分更新文档。"""
        client = self._async_client_or_raise()
        if partial:
            await client.update(index=index, id=doc_id, doc=document)
        else:
            await client.index(index=index, id=doc_id, document=document)

    def delete_document(self, index: str, doc_id: str) -> None:
        """删除文档；文档不存在时视为成功。"""
        try:
            self._sync_client().delete(index=index, id=doc_id)
        except NotFoundError:
            return

    async def adelete_document(self, index: str, doc_id: str) -> None:
        """异步删除文档；文档不存在时视为成功。"""
        try:
            await self._async_client_or_raise().delete(index=index, id=doc_id)
        except NotFoundError:
            return

    def search(
        self,
        index: str,
        query: str,
        filters: dict[str, Any] | None = None,
        offset: int = 0,
        limit: int = 10,
        highlight: bool = False,
    ) -> dict[str, Any]:
        """执行全文搜索。"""
        body: dict[str, Any] = {
            "query": self._build_query(query, filters),
            "from": offset,
            "size": limit,
        }
        if highlight:
            body["highlight"] = {"fields": {"*": {}}}
        response = self._sync_client().search(index=index, **body)
        return self._format_search_response(response)

    async def asearch(
        self,
        index: str,
        query: str,
        filters: dict[str, Any] | None = None,
        offset: int = 0,
        limit: int = 10,
        highlight: bool = False,
    ) -> dict[str, Any]:
        """异步执行全文搜索。"""
        body: dict[str, Any] = {
            "query": self._build_query(query, filters),
            "from": offset,
            "size": limit,
        }
        if highlight:
            body["highlight"] = {"fields": {"*": {}}}
        response = await self._async_client_or_raise().search(index=index, **body)
        return self._format_search_response(response)

    def delete_by_query(
        self,
        index: str,
        query: dict[str, Any],
    ) -> None:
        """按查询删除文档。"""
        raise NotImplementedError("delete_by_query not implemented yet")

    def aggregate(
        self,
        index: str,
        aggregations: dict[str, Any],
    ) -> dict[str, Any]:
        """执行聚合查询。"""
        raise NotImplementedError("aggregate not implemented yet")
