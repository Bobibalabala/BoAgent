## 1. 依赖和配置

- [x] 1.1 添加 `elasticsearch[async]>=8.0.0,<9.0.0` 到 `pyproject.toml`
- [x] 1.2 运行 `poetry install` 安装依赖
- [x] 1.3 在 `settings.py` 添加配置项：`elasticsearch_url`、`elasticsearch_max_retries`、`elasticsearch_timeout`

## 2. 更新抽象基类

- [x] 2.1 更新 `base.py`：移除 `connect()/disconnect()`，添加 `startup()/astartup()/shutdown()/ashutdown()/health_check()`
- [x] 2.2 为索引管理方法添加异步版本：`acreate_index()`、`adelete_index()`
- [x] 2.3 添加文档读取方法：`get_by_id()/aget_by_id()`、`get_by_ids()/aget_by_ids()`
- [x] 2.4 添加文档更新方法：`update_document()/aupdate_document()`
- [x] 2.5 为现有方法添加异步版本：`aindex_document()`、`abulk_index()`、`adelete_document()`、`asearch()`
- [x] 2.6 更新方法的 docstring，明确参数和返回值格式

## 3. 实现 ElasticsearchClient

- [x] 3.1 实现 `__new__` 方法，支持单例模式和 `singleton=False` 参数
- [x] 3.2 实现 `__init__` 方法，存储配置参数（hosts、max_retries、timeout），不建立连接
- [x] 3.3 实现 `startup()` 方法：创建同步 `Elasticsearch` 客户端，执行 `ping()` 验证连接
- [x] 3.4 实现 `astartup()` 方法：创建异步 `AsyncElasticsearch` 客户端，执行 `ping()` 验证连接
- [x] 3.5 实现 `shutdown()` 和 `ashutdown()` 方法：关闭客户端并释放资源
- [x] 3.6 实现 `health_check()` 方法：检查客户端状态和连接

## 4. 实现索引管理

- [x] 4.1 实现 `create_index()` 和 `acreate_index()`：调用 `indices.create()`
- [x] 4.2 实现 `delete_index()` 和 `adelete_index()`：调用 `indices.delete()`
- [x] 4.3 实现 `exists_index()`：调用 `indices.exists()`

## 5. 实现文档操作

- [x] 5.1 实现 `index_document()` 和 `aindex_document()`：调用 `index()`
- [x] 5.2 实现 `bulk_index()` 和 `abulk_index()`：从文档提取 `id` 字段，调用 `bulk()`
- [x] 5.3 实现 `get_by_id()` 和 `aget_by_id()`：调用 `get()`，返回 `{"id": ..., "source": ...}` 格式
- [x] 5.4 实现 `get_by_ids()` 和 `aget_by_ids()`：调用 `mget()`，返回列表（不存在的为 `None`）
- [x] 5.5 实现 `update_document()` 和 `aupdate_document()`：根据 `partial` 参数调用 `index()` 或 `update()`
- [x] 5.6 实现 `delete_document()` 和 `adelete_document()`：调用 `delete()`

## 6. 实现搜索功能

- [x] 6.1 实现 `search()` 和 `asearch()`：构建查询 DSL（query、filters、offset、limit）
- [x] 6.2 处理 `highlight` 参数：启用时添加 highlight 配置
- [x] 6.3 格式化返回结果：转换为 `{"total": ..., "hits": [...], "took": ...}` 格式
- [x] 6.4 处理 hits 列表：提取 `_id` → `id`、`_source` → `source`、`_score` → `score`、`highlight`

## 7. 未实现方法处理

- [x] 7.1 在 `delete_by_query()` 中抛出 `NotImplementedError("delete_by_query not implemented yet")`
- [x] 7.2 在 `aggregate()` 中抛出 `NotImplementedError("aggregate not implemented yet")`

## 8. 更新导出接口

- [x] 8.1 更新 `__init__.py`：移除 `get_search_client()` 和相关的全局变量
- [x] 8.2 更新 `__all__`：只导出 `BaseSearchClient` 和 `ElasticsearchClient`

## 9. 更新文档

- [x] 9.1 更新 `search.md`：同步新的接口设计（生命周期、异步方法、CRUD）
- [x] 9.2 更新使用示例：展示单例模式、startup/shutdown、异步调用
- [x] 9.3 添加配置说明：列出所有配置项和默认值
- [x] 9.4 说明未实现的方法（delete_by_query、aggregate）

## 10. 编写测试

- [x] 10.1 创建 `tests/core/infra/search/test_elasticsearch.py`
- [x] 10.2 编写单元测试（mock Elasticsearch 客户端）：测试生命周期、单例模式
- [x] 10.3 编写索引管理测试：create_index、delete_index、exists_index
- [x] 10.4 编写文档操作测试：index_document、bulk_index、get_by_id、get_by_ids、update_document、delete_document
- [x] 10.5 编写搜索测试：基础搜索、过滤、分页、高亮、返回格式
- [x] 10.6 编写异步方法测试：所有异步方法的对应测试
- [x] 10.7 编写集成测试（标记 `@pytest.mark.integration`）：需要真实 Elasticsearch 环境
- [x] 10.8 编写错误场景测试：连接失败、索引不存在、文档不存在

## 11. 验证和清理

- [x] 11.1 运行 `python3 scripts/check_imports.py` 检查导入
- [x] 11.2 运行 `pytest tests/core/infra/search/ -m "not integration" -v` 执行单元测试
- [ ] 11.3 运行集成测试（如果有 Elasticsearch 环境）：`pytest tests/core/infra/search/ -m integration -v`
- [x] 11.4 检查代码符合项目规范（无相对导入、正确的模块路径）
