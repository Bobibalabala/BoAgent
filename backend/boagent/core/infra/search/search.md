# core/infra/search

Elasticsearch 全文搜索基础设施层，提供索引管理、文档 CRUD 和全文搜索的同步/异步 API。

## 边界

| 在这里 | 不在这里 |
|--------|----------|
| 连接生命周期管理 | 业务文档结构定义 |
| 索引管理和文档 CRUD | 索引内容生成逻辑 |
| 全文检索 | 业务语义（如“搜索技能”） |

业务模块负责构造待索引的文档和业务查询语义，本层只提供通用 Elasticsearch 操作。

## 依赖和配置

使用官方 `elasticsearch[async]` 客户端，版本范围为 `>=8.0.0,<9.0.0`。

配置位于 `boagent.core.config.settings.Settings`：

| 配置 | 默认值 | 说明 |
|------|--------|------|
| `elasticsearch_url` | `http://localhost:9200` | Elasticsearch 节点地址 |
| `elasticsearch_max_retries` | `3` | 请求最大重试次数 |
| `elasticsearch_timeout` | `30` | 请求超时时间（秒） |

## 客户端和生命周期

`ElasticsearchClient` 默认是进程内单例，复用 Elasticsearch 内部连接池。测试或需要隔离连接池时传入 `singleton=False`。

```python
from boagent.core.infra.search import ElasticsearchClient

client = ElasticsearchClient()

# 同步程序
client.startup()
try:
    result = client.search("docs", query="Python")
finally:
    client.shutdown()
```

异步应用应在 FastAPI lifespan 中使用异步生命周期：

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI

from boagent.core.infra.search import ElasticsearchClient

client = ElasticsearchClient()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await client.astartup()
    try:
        yield
    finally:
        await client.ashutdown()


app = FastAPI(lifespan=lifespan)


async def search_documents(query: str):
    return await client.asearch("docs", query=query)
```

`__init__` 只读取配置，不建立网络连接；调用操作前必须先调用对应的 `startup()` 或 `astartup()`。

## 索引管理

```python
client.create_index(
    "docs",
    mappings={
        "properties": {
            "title": {"type": "text"},
            "tags": {"type": "keyword"},
        }
    },
)

exists = client.exists_index("docs")
client.delete_index("docs")
```

异步版本分别为 `acreate_index()`、`aexists_index()` 和 `adelete_index()`。

## 文档 CRUD

```python
client.index_document(
    "docs",
    "doc-1",
    {"title": "Python", "tags": ["language"]},
)

client.bulk_index(
    "docs",
    [
        {"id": "doc-2", "title": "FastAPI"},
        {"id": "doc-3", "title": "Elasticsearch"},
    ],
)

item = client.get_by_id("docs", "doc-1")
items = client.get_by_ids("docs", ["doc-1", "missing"])
client.update_document("docs", "doc-1", {"title": "Python 3"})
client.update_document("docs", "doc-1", {"tags": ["python"]}, partial=True)
client.delete_document("docs", "doc-1")
```

`bulk_index()` 的每个文档必须包含 `id` 字段；该字段作为 Elasticsearch 文档 ID，不会重复写入 `_source`。读取不存在的文档返回 `None`，删除不存在的文档视为成功。

每个同步文档操作都有以 `a` 开头的异步版本：

- `aindex_document()` / `abulk_index()`
- `aget_by_id()` / `aget_by_ids()`
- `aupdate_document()`
- `adelete_document()`

## 全文搜索

`filters` 使用基础字典格式：标量值转换为 `term`，列表转换为 `terms`，字典转换为 `range`。

```python
result = client.search(
    "docs",
    query="Python 编程",
    filters={"tags": ["language"], "published_at": {"gte": "2024-01-01"}},
    offset=0,
    limit=10,
    highlight=True,
)
```

返回值格式：

```python
{
    "total": 5,
    "hits": [
        {
            "id": "doc-1",
            "score": 1.2,
            "source": {"title": "Python"},
            "highlight": {"title": ["<em>Python</em>"]},
        }
    ],
    "took": 3,
}
```

异步版本为 `asearch()`。

## 健康检查和异常

```python
if not client.health_check():
    # 记录基础设施不可用
    ...
```

未启动客户端执行操作会抛出 `RuntimeError`。连接启动失败会抛出 `ConnectionError`。Elasticsearch 的索引或其他请求错误会透传官方客户端异常。

## 暂未实现

以下接口保留在抽象层中，第一版明确抛出 `NotImplementedError`：

- `delete_by_query()`
- `aggregate()`

后续按通用需求增加实现，不在基础设施层添加业务查询方法。
