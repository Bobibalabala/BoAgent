## ADDED Requirements

### Requirement: 生命周期管理

ChromaClient SHALL 提供 startup/shutdown 方法管理客户端生命周期。

#### Scenario: 启动时初始化客户端
- **WHEN** 调用 startup() 或 astartup()
- **THEN** 系统初始化 ChromaDB 客户端并连接到持久化目录

#### Scenario: 启动时自动创建持久化目录
- **WHEN** 持久化目录不存在时调用 startup()
- **THEN** 系统自动创建目录

#### Scenario: 关闭时释放资源
- **WHEN** 调用 shutdown() 或 ashutdown()
- **THEN** 系统关闭 ChromaDB 客户端连接

### Requirement: 集合管理

ChromaClient SHALL 提供集合的创建、删除、列举和查询功能。

#### Scenario: 创建集合
- **WHEN** 调用 create_collection(name, dimension, metric_type)
- **THEN** 系统在 ChromaDB 中创建指定维度和距离度量的集合

#### Scenario: 创建重复集合
- **WHEN** 创建已存在的集合
- **THEN** 系统抛出异常提示集合已存在

#### Scenario: 删除集合
- **WHEN** 调用 drop_collection(name)
- **THEN** 系统删除指定集合及其所有数据

#### Scenario: 检查集合存在性
- **WHEN** 调用 collection_exists(name)
- **THEN** 系统返回 True（存在）或 False（不存在）

#### Scenario: 列出所有集合
- **WHEN** 调用 list_collections()
- **THEN** 系统返回所有集合名称列表

#### Scenario: 获取集合统计信息
- **WHEN** 调用 get_collection_stats(name)
- **THEN** 系统返回集合的向量数量、维度等信息

### Requirement: 向量插入

ChromaClient SHALL 提供向量插入功能，支持批量插入。

#### Scenario: 插入向量
- **WHEN** 调用 insert(collection, documents, embeddings, metadata, ids)
- **THEN** 系统将向量和元数据插入指定集合，返回向量 ID 列表

#### Scenario: 插入时自定义 ID
- **WHEN** 调用 insert(..., ids=["id1", "id2"])
- **THEN** 系统使用提供的 ID 而不是自动生成

#### Scenario: 向量维度不匹配
- **WHEN** 插入的向量维度与集合定义不符
- **THEN** 系统抛出异常并提示期望维度和实际维度

#### Scenario: 批量插入
- **WHEN** 插入大量向量（如 10000 个）
- **THEN** 系统成功插入所有向量

### Requirement: 向量检索

ChromaClient SHALL 根据 ID 获取向量和元数据。

#### Scenario: 根据 ID 获取向量
- **WHEN** 调用 get_by_id(collection, id)
- **THEN** 系统返回包含 id、document、metadata、embedding 的字典

#### Scenario: 获取不存在的向量
- **WHEN** 查询不存在的 ID
- **THEN** 系统返回 None

#### Scenario: 批量获取向量
- **WHEN** 调用 get_by_ids(collection, [id1, id2, id3])
- **THEN** 系统返回对应向量列表，不存在的 ID 对应 None

### Requirement: 相似度搜索

ChromaClient SHALL 提供向量相似度搜索功能，支持过滤。

#### Scenario: 基本相似度搜索
- **WHEN** 调用 similarity_search(collection, query_embedding, k=10)
- **THEN** 系统返回最相似的 10 个向量，包含 id、document、metadata、score

#### Scenario: 带过滤条件搜索
- **WHEN** 调用 similarity_search(..., filter={"age": {"$gte": 18}})
- **THEN** 系统只返回满足过滤条件的相似向量

#### Scenario: 带分数阈值搜索
- **WHEN** 调用 similarity_search(..., score_threshold=0.8)
- **THEN** 系统只返回相似度 >= 0.8 的结果

#### Scenario: 搜索结果按分数降序排列
- **WHEN** 调用 similarity_search()
- **THEN** 系统返回的结果按相似度从高到低排序

### Requirement: 多集合搜索

ChromaClient SHALL 支持在多个集合中并发搜索并合并结果。

#### Scenario: 多集合并发搜索
- **WHEN** 调用 amulti_collection_search(collections=[c1, c2, c3], query_embedding, k=10)
- **THEN** 系统并发搜索所有集合，返回合并后的 top-10 结果

#### Scenario: 结果带来源标记
- **WHEN** 执行多集合搜索
- **THEN** 每个结果包含 _collection 字段标识来源集合

#### Scenario: 部分集合搜索失败
- **WHEN** 多集合搜索时某个集合不存在或出错
- **THEN** 系统记录警告但继续搜索其他集合，返回可用结果

### Requirement: 向量更新

ChromaClient SHALL 支持更新向量的元数据。

#### Scenario: 更新元数据
- **WHEN** 调用 update_metadata(collection, id, metadata)
- **THEN** 系统更新指定向量的元数据，向量本身不变

### Requirement: 向量删除

ChromaClient SHALL 支持批量删除向量。

#### Scenario: 删除向量
- **WHEN** 调用 delete(collection, ids=[id1, id2, id3])
- **THEN** 系统删除指定的向量

#### Scenario: 删除不存在的向量
- **WHEN** 删除不存在的 ID
- **THEN** 系统不报错，静默跳过

### Requirement: 统计功能

ChromaClient SHALL 提供向量数量统计功能。

#### Scenario: 统计集合向量数
- **WHEN** 调用 count(collection)
- **THEN** 系统返回集合中的向量总数

#### Scenario: 带过滤条件统计
- **WHEN** 调用 count(collection, filter={"status": "active"})
- **THEN** 系统返回满足条件的向量数量

### Requirement: 同步异步接口

ChromaClient SHALL 为所有核心方法提供同步和异步版本。

#### Scenario: 异步方法以 a 开头
- **WHEN** 使用异步方法
- **THEN** 方法名以 a 开头（如 ainsert, asimilarity_search, astartup）

#### Scenario: 异步方法真正非阻塞
- **WHEN** 在 FastAPI 路由中调用异步方法
- **THEN** 方法不阻塞事件循环，支持并发请求

### Requirement: 配置管理

ChromaClient SHALL 从 settings 读取持久化目录配置。

#### Scenario: 使用默认配置
- **WHEN** 实例化 ChromaClient() 不传参数
- **THEN** 系统从 settings.chroma_persist_directory 读取持久化目录

#### Scenario: 支持自定义配置
- **WHEN** 实例化 ChromaClient(persist_directory="/custom/path")
- **THEN** 系统使用传入的配置覆盖 settings

### Requirement: 持久化

ChromaClient SHALL 自动持久化所有数据到本地文件系统。

#### Scenario: 数据自动持久化
- **WHEN** 插入或更新向量
- **THEN** 系统自动将数据持久化到配置的目录

#### Scenario: 重启后数据恢复
- **WHEN** shutdown 后再次 startup
- **THEN** 系统从持久化目录恢复所有集合和向量数据

### Requirement: 错误处理

ChromaClient SHALL 提供清晰的错误信息。

#### Scenario: 错误信息包含上下文
- **WHEN** 操作失败
- **THEN** 异常信息包含操作类型、集合名称、失败原因

### Requirement: Partition 不支持提示

ChromaClient SHALL 在调用 Partition 相关方法时返回友好提示。

#### Scenario: 调用 create_partition 提示不支持
- **WHEN** 调用 create_partition()
- **THEN** 系统抛出 NotImplementedError 并提示 "ChromaDB does not support partitions"

#### Scenario: similarity_search 传入 partition_names 忽略
- **WHEN** 调用 similarity_search(..., partition_names=["p1"])
- **THEN** 系统记录警告并忽略 partition_names 参数

### Requirement: 健康检查

ChromaClient SHALL 提供健康检查方法。

#### Scenario: 检查客户端健康
- **WHEN** 调用 health_check()
- **THEN** 系统返回 True（正常）或 False（异常）
