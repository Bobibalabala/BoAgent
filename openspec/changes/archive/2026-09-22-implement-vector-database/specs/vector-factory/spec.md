## ADDED Requirements

### Requirement: 工厂函数

get_vector_store() SHALL 根据配置返回对应的向量存储客户端实例。

#### Scenario: 返回 MilvusClient
- **WHEN** settings.vector_store_type == "milvus"
- **THEN** 系统返回 MilvusClient 实例

#### Scenario: 返回 ChromaClient
- **WHEN** settings.vector_store_type == "chroma"
- **THEN** 系统返回 ChromaClient 实例

#### Scenario: 未知类型报错
- **WHEN** settings.vector_store_type 为不支持的值
- **THEN** 系统抛出 ValueError 并提示支持的类型

### Requirement: 返回类型统一

get_vector_store() SHALL 返回 BaseVectorStore 类型，确保接口一致。

#### Scenario: 返回类型为 BaseVectorStore
- **WHEN** 调用 get_vector_store()
- **THEN** 返回值类型标注为 BaseVectorStore

#### Scenario: 支持类型检查
- **WHEN** 使用类型检查工具（mypy）
- **THEN** 工厂函数的返回类型正确识别

### Requirement: 配置传递

get_vector_store() SHALL 将 settings 中的配置传递给对应客户端。

#### Scenario: 传递 Milvus 配置
- **WHEN** 返回 MilvusClient
- **THEN** 系统传递 settings.milvus_host、settings.milvus_port 等配置

#### Scenario: 传递 ChromaDB 配置
- **WHEN** 返回 ChromaClient
- **THEN** 系统传递 settings.chroma_persist_directory 配置

### Requirement: 单例模式

get_vector_store() SHALL 返回单例实例，避免重复创建。

#### Scenario: 多次调用返回同一实例
- **WHEN** 多次调用 get_vector_store()
- **THEN** 系统返回同一个客户端实例

#### Scenario: 重置单例
- **WHEN** 测试环境需要重置单例
- **THEN** 提供 reset 机制清空缓存的实例

### Requirement: 懒加载

get_vector_store() SHALL 懒加载创建客户端实例。

#### Scenario: 首次调用时创建
- **WHEN** 首次调用 get_vector_store()
- **THEN** 系统创建并缓存客户端实例

#### Scenario: 未调用时不创建
- **WHEN** 应用启动但未调用 get_vector_store()
- **THEN** 系统不创建任何向量客户端

### Requirement: 文档导出

模块 __init__.py SHALL 导出工厂函数和基类。

#### Scenario: 导出 get_vector_store
- **WHEN** from boagent.core.infra.vector import get_vector_store
- **THEN** 可以正常导入工厂函数

#### Scenario: 导出 BaseVectorStore
- **WHEN** from boagent.core.infra.vector import BaseVectorStore
- **THEN** 可以正常导入抽象基类

#### Scenario: 导出具体实现（可选）
- **WHEN** from boagent.core.infra.vector import MilvusClient, ChromaClient
- **THEN** 可以正常导入具体实现类
