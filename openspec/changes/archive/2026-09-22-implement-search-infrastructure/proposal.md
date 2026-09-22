## Why

`core.infra.search` 当前只有空壳实现，所有方法都抛出 `NotImplementedError`。需要完成 Elasticsearch 的实际实现，为业务模块提供全文搜索能力（如技能搜索、Agent 搜索、知识库搜索等）。

## What Changes

- 更新 `BaseSearchClient` 抽象基类，添加生命周期管理（startup/shutdown/health_check）和异步方法支持
- 实现完整的 `ElasticsearchClient`，支持同步+异步操作
- 添加 CRUD 完整方法：get_by_id、get_by_ids、update_document
- 实现单例模式，避免重复创建连接池
- 添加依赖：`elasticsearch[async]>=8.0.0,<9.0.0`
- 移除 `get_search_client()` 工厂函数，业务层直接使用 `ElasticsearchClient`
- 更新设计文档 `search.md`，同步新的接口和使用方式
- 编写完整的测试用例（单元测试 + 集成测试）

## Capabilities

### New Capabilities
- `elasticsearch-client`: Elasticsearch 全文搜索客户端实现，支持索引管理、文档 CRUD、全文搜索

### Modified Capabilities
<!-- 无需修改已有能力的需求 -->

## Impact

**影响的代码**：
- `backend/boagent/core/infra/search/base.py` - 更新抽象接口
- `backend/boagent/core/infra/search/elasticsearch.py` - 完整实现
- `backend/boagent/core/infra/search/__init__.py` - 移除工厂函数，只导出类
- `backend/boagent/core/infra/search/search.md` - 更新设计文档

**依赖变更**：
- 添加 `elasticsearch[async]>=8.0.0,<9.0.0`

**配置项**：
- `elasticsearch_url`: Elasticsearch 地址（默认 `http://localhost:9200`）
- `elasticsearch_max_retries`: 最大重试次数（默认 3）
- `elasticsearch_timeout`: 超时时间秒数（默认 30）

**不影响**：
- 现有业务模块（当前无业务使用搜索功能）
- 其他 infra 组件
