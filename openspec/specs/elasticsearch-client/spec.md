# elasticsearch-client Specification

## Purpose
TBD

## Requirements

### Requirement: 生命周期管理
客户端 SHALL 提供显式的启动和关闭方法，用于建立和释放 Elasticsearch 连接。

#### Scenario: 同步启动成功
- **WHEN** 调用 `startup()` 方法
- **THEN** 系统建立到 Elasticsearch 的连接
- **THEN** 系统执行 `ping()` 验证连接可用
- **THEN** 客户端状态标记为已启动

#### Scenario: 异步启动成功
- **WHEN** 调用 `astartup()` 方法
- **THEN** 系统异步建立到 Elasticsearch 的连接
- **THEN** 系统异步执行 `ping()` 验证连接可用
- **THEN** 客户端状态标记为已启动

#### Scenario: 启动时连接失败
- **WHEN** 调用 `startup()` 且 Elasticsearch 不可达
- **THEN** 系统抛出 `ConnectionError` 异常

#### Scenario: 关闭连接
- **WHEN** 调用 `shutdown()` 或 `ashutdown()`
- **THEN** 系统关闭 Elasticsearch 客户端
- **THEN** 系统释放连接池资源
- **THEN** 客户端状态标记为未启动

#### Scenario: 健康检查通过
- **WHEN** 调用 `health_check()` 且客户端已启动且连接正常
- **THEN** 返回 `True`

#### Scenario: 健康检查失败
- **WHEN** 调用 `health_check()` 且客户端未启动或连接异常
- **THEN** 返回 `False`

### Requirement: 单例模式
客户端 SHALL 默认使用单例模式，进程内只创建一个实例，避免重复创建连接池。

#### Scenario: 默认单例行为
- **WHEN** 多次实例化 `ElasticsearchClient()`
- **THEN** 所有实例都指向同一个对象

#### Scenario: 禁用单例
- **WHEN** 实例化时传入 `singleton=False`
- **THEN** 系统创建新的独立实例

### Requirement: 索引管理
客户端 SHALL 支持创建、删除和检查索引。

#### Scenario: 创建索引
- **WHEN** 调用 `create_index(name, mappings)` 或 `acreate_index(name, mappings)`
- **THEN** 系统在 Elasticsearch 中创建指定名称的索引
- **THEN** 系统应用提供的字段映射定义

#### Scenario: 删除索引
- **WHEN** 调用 `delete_index(name)` 或 `adelete_index(name)`
- **THEN** 系统删除指定名称的索引及其所有数据

#### Scenario: 检查索引是否存在
- **WHEN** 调用 `exists_index(name)` 且索引存在
- **THEN** 返回 `True`

#### Scenario: 索引不存在
- **WHEN** 调用 `exists_index(name)` 且索引不存在
- **THEN** 返回 `False`

### Requirement: 文档索引
客户端 SHALL 支持单个和批量索引文档。

#### Scenario: 索引单个文档
- **WHEN** 调用 `index_document(index, doc_id, document)` 或 `aindex_document(...)`
- **THEN** 系统将文档索引到指定索引中
- **THEN** 文档使用指定的 `doc_id` 作为唯一标识

#### Scenario: 批量索引文档
- **WHEN** 调用 `bulk_index(index, documents)` 或 `abulk_index(...)`
- **THEN** 系统批量索引所有文档
- **THEN** 每个文档的 `id` 字段作为文档 ID

#### Scenario: 批量索引时文档缺少 id
- **WHEN** 调用 `bulk_index()` 且某个文档缺少 `id` 字段
- **THEN** 系统抛出 `ValueError` 异常

### Requirement: 文档读取
客户端 SHALL 支持根据 ID 获取文档。

#### Scenario: 根据 ID 获取文档
- **WHEN** 调用 `get_by_id(index, doc_id)` 或 `aget_by_id(...)`
- **THEN** 系统返回包含文档 ID 和内容的字典：`{"id": str, "source": dict}`

#### Scenario: 文档不存在
- **WHEN** 调用 `get_by_id()` 且文档不存在
- **THEN** 返回 `None`

#### Scenario: 批量获取文档
- **WHEN** 调用 `get_by_ids(index, doc_ids)` 或 `aget_by_ids(...)`
- **THEN** 系统返回文档列表，每个元素对应一个 ID
- **THEN** 不存在的 ID 对应 `None`

### Requirement: 文档更新
客户端 SHALL 支持全量和部分更新文档。

#### Scenario: 全量更新文档
- **WHEN** 调用 `update_document(index, doc_id, document, partial=False)` 或 `aupdate_document(...)`
- **THEN** 系统使用新文档内容完全替换原文档

#### Scenario: 部分更新文档
- **WHEN** 调用 `update_document(index, doc_id, document, partial=True)`
- **THEN** 系统将新字段合并到原文档，只更新指定字段

### Requirement: 文档删除
客户端 SHALL 支持根据 ID 删除文档。

#### Scenario: 删除单个文档
- **WHEN** 调用 `delete_document(index, doc_id)` 或 `adelete_document(...)`
- **THEN** 系统从索引中删除指定 ID 的文档

#### Scenario: 删除不存在的文档
- **WHEN** 调用 `delete_document()` 且文档不存在
- **THEN** 操作成功，不抛出异常

### Requirement: 全文搜索
客户端 SHALL 支持全文搜索并返回统一格式的结果。

#### Scenario: 基础搜索
- **WHEN** 调用 `search(index, query)` 或 `asearch(...)`
- **THEN** 系统执行全文搜索
- **THEN** 返回格式化结果：`{"total": int, "hits": [...], "took": int}`

#### Scenario: 带过滤条件的搜索
- **WHEN** 调用 `search(index, query, filters={...})`
- **THEN** 系统应用过滤条件到搜索查询

#### Scenario: 分页搜索
- **WHEN** 调用 `search(index, query, offset=10, limit=20)`
- **THEN** 系统返回从第 10 个结果开始的 20 条结果

#### Scenario: 高亮显示
- **WHEN** 调用 `search(index, query, highlight=True)`
- **THEN** 系统在结果中包含匹配片段的高亮信息
- **THEN** 每个结果的 `highlight` 字段包含高亮内容

#### Scenario: 搜索结果格式
- **WHEN** 调用 `search()` 返回结果
- **THEN** 结果包含 `total`（总命中数）
- **THEN** 结果包含 `hits` 列表，每个元素包含 `id`、`score`、`source`、`highlight`
- **THEN** 结果包含 `took`（查询耗时毫秒数）

### Requirement: 同步和异步支持
所有核心方法 SHALL 同时提供同步和异步两个版本。

#### Scenario: 异步方法命名
- **WHEN** 使用异步版本的方法
- **THEN** 方法名以 `a` 开头（如 `asearch`、`aindex_document`）

#### Scenario: 同步方法可在普通代码中使用
- **WHEN** 在非异步上下文中调用同步方法
- **THEN** 方法正常执行，不需要 `await`

#### Scenario: 异步方法可在异步代码中使用
- **WHEN** 在异步上下文中调用异步方法
- **THEN** 方法不阻塞事件循环

### Requirement: 配置管理
客户端 SHALL 从配置或参数中读取连接信息。

#### Scenario: 使用默认配置
- **WHEN** 实例化时不传参数
- **THEN** 系统从 `settings.elasticsearch_url` 读取地址
- **THEN** 系统从 `settings.elasticsearch_max_retries` 读取重试次数
- **THEN** 系统从 `settings.elasticsearch_timeout` 读取超时时间

#### Scenario: 覆盖配置
- **WHEN** 实例化时传入 `hosts`、`max_retries`、`timeout` 参数
- **THEN** 系统使用传入的参数覆盖默认配置

### Requirement: 错误处理
客户端 SHALL 提供清晰的错误处理和异常信息。

#### Scenario: 连接失败时抛出异常
- **WHEN** Elasticsearch 服务不可达
- **THEN** 系统抛出 `ConnectionError` 异常，包含错误详情

#### Scenario: 索引不存在时的操作
- **WHEN** 对不存在的索引执行操作
- **THEN** 系统抛出适当的异常（如 `NotFoundError`）

#### Scenario: 未实现的方法
- **WHEN** 调用 `delete_by_query()` 或 `aggregate()`
- **THEN** 系统抛出 `NotImplementedError`，提示"待实现"
