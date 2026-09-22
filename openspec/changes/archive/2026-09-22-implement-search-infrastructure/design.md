## Context

当前 `core.infra.search` 已有基础框架：
- `BaseSearchClient` 抽象基类定义了 10 个方法
- `ElasticsearchClient` 是空实现（所有方法抛 `NotImplementedError`）
- 使用 `get_search_client()` 工厂函数返回单例

项目约束：
- 需对齐 `core.infra.vector` 和 `core.infra.database` 的设计模式（同步+异步）
- FastAPI 异步环境，需避免阻塞事件循环
- 使用 `lifespan` 模式管理基础设施生命周期

## Goals / Non-Goals

**Goals:**
- 实现完整的 Elasticsearch 客户端，支持索引管理、文档 CRUD、全文搜索
- 对齐其他 infra 组件的设计模式（生命周期、异步支持、单例）
- 提供清晰的接口定义和返回值格式
- 编写完整的测试用例

**Non-Goals:**
- 不实现高级功能（aggregate、delete_by_query）- 第一版留空
- 不实现其他搜索引擎（Meilisearch、Typesense）- 未来扩展
- 不涉及业务层搜索服务 - 纯基础设施层

## Decisions

### D1: 同步 + 异步双接口

**决策**：所有核心方法提供同步和异步两个版本（如 `search()` / `asearch()`）

**理由**：
- 对齐 `vector` 层设计（`BaseVectorStore` 所有方法都有异步版本）
- FastAPI 路由主要用异步，脚本/任务可能用同步
- Elasticsearch 官方库同时提供 `Elasticsearch` 和 `AsyncElasticsearch`

**备选方案**：
- 只提供异步 - 脚本中需要 `asyncio.run()`，不便
- 只提供同步 - FastAPI 中阻塞事件循环，性能差

### D2: 显式生命周期管理

**决策**：添加 `startup()/astartup()` 和 `shutdown()/ashutdown()` 方法，移除 `connect()/disconnect()`

**理由**：
- 对齐 `vector` 层命名（`startup` 语义比 `connect` 更广）
- 在应用启动时建立连接，避免首次请求慢
- 配合 FastAPI `lifespan` 统一管理所有基础设施
- 启动时可以检测配置错误，提前暴露问题

**实现**：
- `__init__` 只存储配置，不建立连接
- `startup()` 创建 Elasticsearch 客户端并测试连接（`ping()`）
- `shutdown()` 关闭客户端并释放连接池

**备选方案**：
- 懒加载（当前设计）- 首次请求慢，配置错误延迟发现

### D3: 单例模式

**决策**：使用 `__new__` 实现单例，支持 `singleton=False` 参数

**理由**：
- Elasticsearch 客户端内部维护连接池（默认 10 个连接）
- 多个实例 = 多个连接池 = 资源浪费
- 对齐 `vector.MilvusClient` 的实现方式
- 支持测试时创建独立实例

**实现**：
```python
_instance: ClassVar["ElasticsearchClient | None"] = None

def __new__(cls, singleton: bool = True):
    if not singleton:
        return super().__new__(cls)
    if cls._instance is None:
        cls._instance = super().__new__(cls)
    return cls._instance
```

### D4: 移除工厂函数

**决策**：去掉 `get_search_client()`，业务层直接使用 `ElasticsearchClient()`

**理由**：
- 当前只有一个实现，工厂函数无意义
- 对齐 `vector` 层（没有 `get_vector_store()`）
- 简化设计，减少间接层
- 未来如需切换实现，可以用依赖注入或配置类

**备选方案**：
- 保留工厂函数（`graph` 层的做法）- 增加复杂度，与 `vector` 不一致

### D5: 完整的 CRUD 方法

**决策**：补充 `get_by_id`、`get_by_ids`、`update_document` 方法

**理由**：
- 完整的 CRUD 操作：Create（index_document）、Read（get_by_id）、Update（update_document）、Delete（delete_document）
- 对齐 `vector` 层（也有 `get_by_id` / `get_by_ids`）
- 业务场景：根据 ID 获取文档详情、更新文档元数据

**新增方法**：
- `get_by_id(index, doc_id) -> dict | None`
- `get_by_ids(index, doc_ids) -> list[dict | None]`
- `update_document(index, doc_id, document, partial=False)`

### D6: bulk_index 格式

**决策**：文档列表中每个 dict 必须包含 `"id"` 字段

**理由**：
- 与 `index_document` 保持一致的数据结构
- 业务层从数据库查询结果自然包含 id
- Elasticsearch bulk API 本身也是这种格式

**格式**：
```python
documents = [
    {"id": "doc1", "title": "Python", "content": "..."},
    {"id": "doc2", "title": "Java", "content": "..."},
]
```

### D7: 返回值格式

**决策**：明确 `search()` 的返回格式，简化 Elasticsearch 原生响应

**格式**：
```python
{
    "total": int,           # 总命中数
    "hits": [               # 结果列表
        {
            "id": str,      # 文档 ID
            "score": float, # 相关性分数
            "source": dict, # 文档内容
            "highlight": dict | None,  # 高亮片段
        }
    ],
    "took": int,            # 查询耗时（毫秒）
}
```

**理由**：
- 简化嵌套层级（Elasticsearch 原生响应有 `hits.hits`）
- 统一字段命名（`_id` → `id`，`_source` → `source`）
- 便于业务层使用

### D8: 使用官方 elasticsearch 库

**决策**：使用 `elasticsearch[async]>=8.0.0,<9.0.0`

**理由**：
- 官方维护，功能最全，文档完善
- 同时提供同步和异步客户端
- 支持 Elasticsearch 8.x（当前主流版本）

**备选方案**：
- `elasticsearch-dsl` - 增加抽象层，对 infra 层不必要
- `opensearch-py` - 仅在使用 OpenSearch 时需要

## Risks / Trade-offs

**[风险] 方法数量多（26 个函数）**
→ 每个核心方法都有同步+异步版本，增加维护成本
→ 缓解：实现时异步方法调用同步方法，或反之，减少重复代码

**[风险] Elasticsearch 版本兼容性**
→ 不同版本 API 可能有差异
→ 缓解：锁定 8.x 版本，并在文档中说明

**[风险] 单例模式在测试中的问题**
→ 多个测试共享同一实例可能互相影响
→ 缓解：测试中使用 `singleton=False` 创建独立实例

**[权衡] 第一版不实现 aggregate 和 delete_by_query**
→ 业务层可能需要这些功能
→ 缓解：在方法中抛出清晰的 `NotImplementedError`，说明"待实现"

**[权衡] filters 参数格式未统一**
→ 不同实现（Elasticsearch、Meilisearch）的 filter 语法不同
→ 缓解：第一版接受 `dict[str, Any]`，直接透传给 Elasticsearch；未来可扩展 FilterBuilder

## Migration Plan

**部署步骤**：
1. 添加依赖到 `pyproject.toml`：`elasticsearch[async]>=8.0.0,<9.0.0`
2. 运行 `poetry install`
3. 更新配置项（`settings.py`）：`elasticsearch_url`、`elasticsearch_max_retries`、`elasticsearch_timeout`
4. 在 FastAPI `lifespan` 中添加启动/关闭逻辑

**向后兼容性**：
- 现有代码无业务使用搜索功能，无兼容性问题
- `get_search_client()` 移除，但当前无调用方

**回滚策略**：
- 如果 Elasticsearch 连接失败，应用仍可启动（捕获异常并记录日志）
- 业务层调用时检查 `search_client` 是否可用

## Open Questions

1. **中文分词器配置**：是否需要在 `create_index` 时预设中文友好的默认分词器（如 `ik_smart`）？
   - 建议：第一版不预设，由业务层在 `mappings` 中指定

2. **连接池配置**：是否需要暴露更多 Elasticsearch 客户端参数（如 `max_connections`、`retry_on_timeout`）？
   - 建议：第一版只暴露必要参数（url、max_retries、timeout），未来按需扩展

3. **索引别名支持**：是否需要支持 Elasticsearch 的 alias 功能？
   - 建议：第一版不支持，业务层可以直接调用底层客户端
