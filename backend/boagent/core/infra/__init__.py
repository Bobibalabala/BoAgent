"""基础设施层 - 统一管理所有外部数据存储和服务。

本模块提供关系数据库、缓存、对象存储、向量数据库、图数据库、全文搜索等
基础设施的抽象和实现。

子模块：
- database: 关系数据库（PostgreSQL/SQLite）
- cache: 缓存层（Redis/内存）
- storage: 对象存储（S3/MinIO/本地）
- vector: 向量数据库（Milvus/内存）
- graph: 图数据库（NebulaGraph）
- search: 全文搜索（Elasticsearch）

设计原则：
1. 统一抽象 - 每种基础设施有抽象基类
2. 懒加载单例 - 进程级连接，首次使用时创建
3. 配置驱动 - 从 settings 读取，支持多环境
4. 依赖注入 - 业务代码依赖抽象，便于测试
5. 职责边界 - 只管连接和基础操作，业务语义在模块层

详见：infra.md
"""
