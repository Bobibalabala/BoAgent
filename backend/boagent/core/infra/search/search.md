# core/infra/search

全文搜索抽象层。用于索引和搜索文本内容。

## 边界

| 在这里 | 不在这里 |
|--------|----------|
| 索引管理和搜索 | 业务文档结构定义 |
| 全文检索 | 索引内容生成逻辑 |
| 聚合分析 | 业务语义（如"搜索技能"） |

业务模块准备好要索引的内容，通过这里的接口索引和搜索。不在此处定义业务文档结构。

## 设计

### 抽象基类：BaseSearchClient

定义全文搜索的统一接口：

- `connect()` / `disconnect()` - 连接管理
- `create_index(name, mappings)` - 创建索引
- `delete_index(name)` - 删除索引
- `exists_index(name)` - 检查索引是否存在
- `index_document(index, doc_id, document)` - 索引文档
- `bulk_index(index, documents)` - 批量索引
- `search(index, query, filters, offset, limit, highlight)` - 全文搜索
- `delete_document(index, doc_id)` - 删除文档
- `delete_by_query(index, query)` - 按查询删除
- `aggregate(index, aggregations)` - 聚合查询

### 实现

#### ElasticsearchClient

Elasticsearch 实现（TODO）。

配置从 `settings.elasticsearch_url` 读取。

### 工厂函数

`get_search_client()` 根据 `settings.search_client_type` 返回对应实例：
- `"elasticsearch"` → ElasticsearchClient
- `"none"` 或未配置 → None

单例模式，进程内只创建一次。

## 使用方式

```python
from core.infra.search import get_search_client

# 获取搜索客户端
search_client = get_search_client()

if search_client is None:
    # 全文搜索未启用
    return

# 创建索引
search_client.create_index(
    "skills",
    mappings={
        "properties": {
            "name": {"type": "text"},
            "description": {"type": "text"},
            "tags": {"type": "keyword"},
        }
    }
)

# 索引文档
search_client.index_document(
    "skills",
    "skill-001",
    {
        "name": "Python 编程",
        "description": "Python 是一门通用编程语言...",
        "tags": ["编程", "后端"],
    }
)

# 批量索引
search_client.bulk_index(
    "skills",
    [
        {"id": "skill-002", "name": "...", "description": "..."},
        {"id": "skill-003", "name": "...", "description": "..."},
    ]
)

# 全文搜索
results = search_client.search(
    "skills",
    query="Python 编程",
    filters={"tags": "编程"},
    limit=10,
    highlight=True,
)
# 返回: {"total": 5, "hits": [...]}

# 聚合查询
agg_results = search_client.aggregate(
    "skills",
    aggregations={
        "tags_count": {
            "terms": {"field": "tags"}
        }
    }
)
```

## 业务层扩展示例

```python
from core.infra.search import BaseSearchClient, get_search_client

class SkillSearchService:
    """技能搜索服务 - 业务语义封装。"""
    
    def __init__(self, search_client: BaseSearchClient | None = None):
        self.search_client = search_client or get_search_client()
    
    def search_skills(
        self,
        keyword: str,
        tags: list[str] | None = None,
        limit: int = 10,
    ) -> list[dict]:
        """搜索技能（业务方法）。"""
        if self.search_client is None:
            return []
        
        filters = {}
        if tags:
            filters["tags"] = tags
        
        results = self.search_client.search(
            "skills",
            query=keyword,
            filters=filters,
            limit=limit,
            highlight=True,
        )
        
        return results.get("hits", [])
```

## 后续开发

当前只提供基础框架和接口定义。具体实现在后续工作中完成：

1. 完成 ElasticsearchClient 的连接和操作实现
2. 根据实际需求扩展接口（如更复杂的查询、分词配置等）
3. 如需支持其他搜索引擎（如 Meilisearch），添加对应实现
