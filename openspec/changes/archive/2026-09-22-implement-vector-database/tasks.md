## 1. 准备工作

- [x] 1.1 删除 memory.py 文件（保留 base.py）
- [x] 1.2 添加 pymilvus 和 chromadb 依赖到 requirements.txt
- [x] 1.3 在 settings.py 添加向量库配置项（vector_store_type, milvus, chroma）
- [x] 1.4 创建 BaseVectorStore 抽象基类（base.py）

## 2. 实现 FilterConverter（支持多后端）

- [x] 2.1 创建 filter.py，实现 FilterConverter 类
- [x] 2.2 实现 to_milvus_expr() 方法（Milvus 表达式字符串）
- [x] 2.3 实现 to_chroma_filter() 方法（ChromaDB 过滤字典）
- [x] 2.4 实现比较操作符转换（$eq, $ne, $gt, $gte, $lt, $lte）
- [x] 2.5 实现集合操作符转换（$in, $nin）
- [x] 2.6 实现逻辑操作符转换（$and, $or, $not）
- [x] 2.7 实现值类型格式化（string, bool, int, float）
- [x] 2.8 实现字符串转义（Milvus）
- [x] 2.9 实现错误处理和验证
- [x] 2.10 编写 test_filter_converter.py 单元测试（覆盖两种后端）

## 3. 实现 MilvusClient 基础功能

- [x] 3.1 创建 milvus.py，实现 MilvusClient 类（继承 BaseVectorStore）
- [x] 3.2 实现 __init__ 和配置管理
- [x] 3.3 实现 startup() 和 astartup() 连接管理
- [x] 3.4 实现 shutdown() 和 ashutdown() 断开连接
- [x] 3.5 实现 health_check() 健康检查
- [x] 3.6 实现连接重试机制

## 4. 实现 MilvusClient 集合管理

- [x] 4.1 实现 create_collection() 和 acreate_collection()
- [x] 4.2 实现 drop_collection() 和 adrop_collection()
- [x] 4.3 实现 collection_exists()
- [x] 4.4 实现 list_collections()
- [x] 4.5 实现 get_collection_stats()

## 5. 实现 MilvusClient Partition 管理

- [x] 5.1 实现 create_partition() 和 acreate_partition()
- [x] 5.2 实现 list_partitions()
- [x] 5.3 实现 drop_partition() 和 adrop_partition()

## 6. 实现 MilvusClient 向量操作

- [x] 6.1 实现 insert() 和 ainsert()
- [x] 6.2 实现向量维度校验
- [x] 6.3 实现 get_by_id() 和 aget_by_id()
- [x] 6.4 实现 get_by_ids() 和 aget_by_ids()
- [x] 6.5 实现 update_metadata() 和 aupdate_metadata()
- [x] 6.6 实现 delete() 和 adelete()
- [x] 6.7 实现 count()

## 7. 实现 MilvusClient 相似度搜索

- [x] 7.1 实现 similarity_search() 和 asimilarity_search()
- [x] 7.2 集成 FilterConverter 处理过滤条件
- [x] 7.3 实现 score_threshold 过滤
- [x] 7.4 实现 partition_names 支持
- [x] 7.5 实现结果格式化（id, document, metadata, score）

## 8. 实现 MilvusClient 多集合搜索

- [x] 8.1 实现 multi_collection_search() 同步版本
- [x] 8.2 实现 amulti_collection_search() 异步版本（asyncio.gather）
- [x] 8.3 实现结果合并和排序
- [x] 8.4 实现 _collection 来源标记
- [x] 8.5 实现错误容忍（部分集合失败继续）

## 9. 实现 ChromaClient

- [x] 9.1 创建 chroma.py，实现 ChromaClient 类（继承 BaseVectorStore）
- [x] 9.2 实现 __init__ 和配置管理（persist_directory）
- [x] 9.3 实现 startup() 和 astartup() 初始化客户端
- [x] 9.4 实现 shutdown() 和 ashutdown() 释放资源
- [x] 9.5 实现 health_check() 健康检查
- [x] 9.6 实现 create_collection() 和 acreate_collection()
- [x] 9.7 实现 drop_collection() 和 adrop_collection()
- [x] 9.8 实现 collection_exists() 和 list_collections()
- [x] 9.9 实现 get_collection_stats()
- [x] 9.10 实现 insert() 和 ainsert()
- [x] 9.11 实现 get_by_id()、get_by_ids()
- [x] 9.12 实现 similarity_search() 和 asimilarity_search()
- [x] 9.13 集成 FilterConverter.to_chroma_filter()
- [x] 9.14 实现 amulti_collection_search()
- [x] 9.15 实现 update_metadata()、delete()、count()
- [x] 9.16 实现 Partition 方法的友好提示（NotImplementedError）

## 10. 实现工厂函数

- [x] 10.1 实现 get_vector_store() 工厂函数
- [x] 10.2 支持根据 settings.vector_store_type 返回对应客户端
- [x] 10.3 实现单例模式（缓存实例）
- [x] 10.4 提供 reset 机制（测试用）
- [x] 10.5 更新 __init__.py 导出（get_vector_store, BaseVectorStore, MilvusClient, ChromaClient）

## 11. MilvusClient 单元测试

- [x] 11.1 创建 test_milvus_client.py
- [x] 11.2 测试生命周期管理（startup/shutdown）
- [x] 11.3 测试集合管理（Mock pymilvus）
- [x] 11.4 测试 Partition 管理
- [x] 11.5 测试向量插入（Mock）
- [x] 11.6 测试相似度搜索（Mock）
- [x] 11.7 测试多集合搜索（Mock）
- [x] 11.8 测试错误处理

## 12. ChromaClient 单元测试

- [x] 12.1 创建 test_chroma_client.py
- [x] 12.2 测试生命周期管理
- [x] 12.3 测试集合管理
- [x] 12.4 测试向量 CRUD
- [x] 12.5 测试相似度搜索（真实向量检索）
- [x] 12.6 测试过滤条件（ChromaDB where）
- [x] 12.7 测试多集合搜索
- [x] 12.8 测试持久化和恢复
- [x] 12.9 测试 Partition 方法抛出 NotImplementedError

## 13. 工厂函数测试

- [x] 13.1 创建 test_factory.py
- [x] 13.2 测试返回 MilvusClient
- [x] 13.3 测试返回 ChromaClient
- [x] 13.4 测试未知类型报错
- [x] 13.5 测试单例模式
- [x] 13.6 测试 reset 机制

## 14. 集成测试

- [x] 14.1 创建 test_integration.py
- [x] 14.2 配置 pytest marker @pytest.mark.integration
- [x] 14.3 测试真实 Milvus 连接和 CRUD
- [x] 14.4 测试真实 ChromaDB 连接和 CRUD
- [x] 14.5 测试相似度搜索真实结果
- [x] 14.6 测试过滤条件（Milvus + ChromaDB）
- [x] 14.7 测试 Partition 和多集合搜索

## 15. 集成到应用

- [x] 15.1 在 main.py 的 lifespan 中使用 get_vector_store()
- [x] 15.2 添加 vector startup/shutdown 生命周期管理
- [x] 15.3 验证应用启动和关闭流程（Milvus 和 ChromaDB 模式）

## 16. 文档

- [x] 16.1 创建 vector.md 使用文档（包含 Milvus 和 ChromaDB）
- [x] 16.2 更新 core/infra/infra.md（添加 vector 模块说明）
- [x] 16.3 添加配置说明到 .env.example（vector_store_type 切换）
- [x] 16.4 添加开发环境 Milvus 启动说明（Docker）
- [x] 16.5 添加 ChromaDB 使用说明（本地文件持久化）
- [x] 16.6 说明 Milvus 和 ChromaDB 的特性差异和适用场景

## 17. 代码检查

- [x] 17.1 运行 python3 scripts/check_imports.py
- [x] 17.2 确认所有导入使用绝对路径
- [x] 17.3 运行所有测试确保通过（包括 ChromaDB 测试）
- [x] 17.4 验证两种向量库模式切换正常
