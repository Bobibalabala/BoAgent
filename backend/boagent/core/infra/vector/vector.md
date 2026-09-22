# 向量存储层

BoAgent 的向量存储层提供统一的向量数据库接口，支持多种向量数据库后端。

## 设计理念

- **抽象接口**：`BaseVectorStore` 定义所有向量存储必须实现的核心接口
- **多后端支持**：通过具体实现类支持不同的向量数据库（Milvus、ChromaDB）
- **扩展能力**：各实现类可以添加自己的特有功能（如 Milvus 的 Partition）
- **统一过滤**：MongoDB 风格的过滤语法，自动转换为各后端的格式
- **工厂模式**：配置驱动的客户端实例化，运行时切换后端

## 支持的后端

### ChromaDB（本地开发）

- **特点**：纯 Python 实现，本地文件持久化，无需外部服务
- **适用场景**：本地开发、测试、小规模部署
- **配置**：
  ```python
  vector_store_type = "chroma"
  chroma_persist_directory = ".data/chroma"
  ```

### Milvus（生产环境）

- **特点**：分布式向量数据库，支持大规模数据，提供 Partition 等高级特性
- **适用场景**：生产环境、大规模向量检索
- **配置**：
  ```python
  vector_store_type = "milvus"
  milvus_host = "localhost"
  milvus_port = 19530
  milvus_user = ""
  milvus_password = ""
  milvus_secure = False
  milvus_timeout = 30
  ```

## 核心接口

### BaseVectorStore

所有向量存储实现必须继承此抽象基类：

```python
from boagent.core.infra.vector import BaseVectorStore

class MyVectorStore(BaseVectorStore):
    def startup(self) -> None:
        """初始化连接"""
        pass
    
    async def astartup(self) -> None:
        """异步初始化连接"""
        pass
    
    # ... 实现其他抽象方法
```

### 核心方法

所有方法都提供同步和异步两个版本（异步方法以 `a` 开头）：

#### 生命周期管理

```python
# 启动连接
vector.startup()
await vector.astartup()

# 关闭连接
vector.shutdown()
await vector.ashutdown()

# 健康检查
is_healthy = vector.health_check()
```

#### 集合管理

```python
# 创建集合
vector.create_collection(name="documents", dimension=768)
await vector.acreate_collection(name="documents", dimension=768)

# 检查集合是否存在
exists = vector.collection_exists("documents")

# 列出所有集合
collections = vector.list_collections()

# 获取集合统计信息
stats = vector.get_collection_stats("documents")
# 返回: {"count": 1000, "dimension": 768, ...}

# 删除集合
vector.drop_collection("documents")
await vector.adrop_collection("documents")
```

#### 向量操作

```python
# 插入向量
ids = vector.insert(
    collection="documents",
    documents=["文档内容1", "文档内容2"],
    embeddings=[[0.1, 0.2, ...], [0.3, 0.4, ...]],
    metadatas=[{"source": "file1"}, {"source": "file2"}],  # 可选
)

# 通过 ID 获取
result = vector.get_by_id("documents", "id1")
# 返回: {"id": "id1", "document": "...", "metadata": {...}, "embedding": [...]}

# 批量获取
results = vector.get_by_ids("documents", ["id1", "id2"])

# 更新元数据
vector.update_metadata("documents", "id1", {"updated": True})

# 删除向量
vector.delete("documents", ids=["id1", "id2"])
await vector.adelete("documents", ids=["id1", "id2"])

# 统计数量
count = vector.count("documents")
```

#### 相似度搜索

```python
# 基础搜索
results = vector.similarity_search(
    collection="documents",
    query_embedding=[0.1, 0.2, ...],
    k=10,  # 返回前 10 个结果
)

# 带过滤条件搜索
results = vector.similarity_search(
    collection="documents",
    query_embedding=[0.1, 0.2, ...],
    k=10,
    filter={
        "source": {"$eq": "file1"},
        "score": {"$gte": 0.8}
    },
)

# 异步搜索
results = await vector.asimilarity_search(
    collection="documents",
    query_embedding=[0.1, 0.2, ...],
    k=10,
)
```

每个搜索结果包含：
```python
{
    "id": "向量 ID",
    "document": "文档内容",
    "metadata": {"key": "value"},
    "score": 0.95  # 相似度分数（0-1，越高越相似）
}
```

#### 多集合搜索

跨多个集合并发搜索（仅异步）：

```python
results = await vector.amulti_collection_search(
    collections=["documents", "articles", "notes"],
    query_embedding=[0.1, 0.2, ...],
    k=5,  # 每个集合返回 5 个结果
    filter={"category": {"$eq": "tech"}},  # 应用于所有集合
)

# 返回: {"documents": [...], "articles": [...], "notes": [...]}
```

## 过滤语法

使用 MongoDB 风格的过滤语法，自动转换为各后端格式：

### 比较操作符

```python
# 等于
{"age": {"$eq": 18}}

# 不等于
{"status": {"$ne": "deleted"}}

# 大于/大于等于
{"score": {"$gt": 0.8}}
{"score": {"$gte": 0.8}}

# 小于/小于等于
{"price": {"$lt": 100}}
{"price": {"$lte": 100}}
```

### 集合操作符

```python
# 在列表中
{"category": {"$in": ["tech", "science"]}}

# 不在列表中
{"status": {"$nin": ["draft", "archived"]}}
```

### 逻辑操作符

```python
# AND（所有条件都满足）
{
    "$and": [
        {"age": {"$gte": 18}},
        {"status": {"$eq": "active"}}
    ]
}

# OR（任一条件满足）
{
    "$or": [
        {"category": {"$eq": "tech"}},
        {"category": {"$eq": "science"}}
    ]
}

# NOT（条件取反）
{
    "$not": {
        "status": {"$eq": "deleted"}
    }
}

# 复合条件
{
    "$and": [
        {"age": {"$gte": 18}},
        {
            "$or": [
                {"city": {"$eq": "Beijing"}},
                {"city": {"$eq": "Shanghai"}}
            ]
        }
    ]
}
```

## Milvus 特有功能

MilvusClient 提供额外的 Partition 管理功能：

```python
from boagent.core.infra.vector import MilvusClient

milvus = MilvusClient(host="localhost", port=19530)
milvus.startup()

# 创建分区
milvus.create_partition("documents", "partition_2024")

# 列出分区
partitions = milvus.list_partitions("documents")
# 返回: ["_default", "partition_2024"]

# 向指定分区插入
ids = milvus.insert(
    collection="documents",
    documents=["文档"],
    embeddings=[[0.1, 0.2, ...]],
    partition_name="partition_2024",
)

# 在指定分区搜索
results = milvus.similarity_search(
    collection="documents",
    query_embedding=[0.1, 0.2, ...],
    k=10,
    partition_names=["partition_2024"],  # 只在此分区搜索
)

# 删除分区
milvus.drop_partition("documents", "partition_2024")
```

## 工厂函数

使用工厂函数获取配置驱动的向量存储实例（单例）：

```python
from boagent.core.infra.vector import get_vector_store

# 根据 settings.vector_store_type 返回对应实例
vector = get_vector_store()  # MilvusClient 或 ChromaClient
await vector.astartup()

# 执行操作
results = await vector.asimilarity_search(...)

await vector.ashutdown()
```

测试时重置单例：

```python
from boagent.core.infra.vector import reset_vector_store

reset_vector_store()
```

## 配置说明

在 `.env` 或环境变量中配置：

```bash
# 向量存储类型（必选）
VECTOR_STORE_TYPE=chroma  # "milvus" | "chroma"

# ChromaDB 配置
CHROMA_PERSIST_DIRECTORY=.data/chroma

# Milvus 配置
MILVUS_HOST=localhost
MILVUS_PORT=19530
MILVUS_USER=
MILVUS_PASSWORD=
MILVUS_SECURE=false
MILVUS_TIMEOUT=30
MILVUS_MAX_RETRIES=3

# 通用配置
VECTOR_DEFAULT_METRIC_TYPE=COSINE  # L2 | IP | COSINE
```

## 应用集成

向量存储已集成到 FastAPI 应用的生命周期：

```python
# boagent/main.py
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    vector = get_vector_store()
    await vector.astartup()
    logger.info("✓ 向量存储已初始化")
    
    yield
    
    # Shutdown
    await vector.ashutdown()
    logger.info("✓ 向量存储已关闭")
```

## 使用示例

### 基础用例

```python
from boagent.core.infra.vector import get_vector_store

# 获取实例
vector = get_vector_store()
await vector.astartup()

# 创建集合
await vector.acreate_collection("articles", dimension=768)

# 插入文档
ids = await vector.ainsert(
    collection="articles",
    documents=["人工智能的发展", "机器学习简介"],
    embeddings=[[0.1] * 768, [0.2] * 768],
    metadatas=[
        {"category": "AI", "author": "张三"},
        {"category": "ML", "author": "李四"}
    ],
)

# 搜索相似文档
results = await vector.asimilarity_search(
    collection="articles",
    query_embedding=[0.15] * 768,
    k=5,
    filter={"category": {"$eq": "AI"}},
)

for result in results:
    print(f"相似度: {result['score']:.2f}")
    print(f"文档: {result['document']}")
    print(f"元数据: {result['metadata']}")
```

### 多集合搜索

```python
# 跨多个集合搜索
all_results = await vector.amulti_collection_search(
    collections=["articles", "papers", "books"],
    query_embedding=[0.1] * 768,
    k=3,
)

for collection, results in all_results.items():
    print(f"\n来自 {collection} 的结果:")
    for r in results:
        print(f"  - {r['document']} (score: {r['score']:.2f})")
```

## 架构说明

```
core/infra/vector/
├── __init__.py       # 导出和工厂函数
├── base.py           # BaseVectorStore 抽象基类
├── filter.py         # FilterConverter（过滤条件转换）
├── milvus.py         # MilvusClient 实现
└── chroma.py         # ChromaClient 实现
```

## 测试

```bash
# 运行单元测试（使用 Mock）
pytest tests/core/infra/vector/test_milvus_client.py
pytest tests/core/infra/vector/test_chroma_client.py
pytest tests/core/infra/vector/test_factory.py

# 运行集成测试（需要真实服务）
# ChromaDB: 无需额外服务
# Milvus: docker run -d -p 19530:19530 milvusdb/milvus:latest
pytest tests/core/infra/vector/test_integration.py -m integration

# 跳过集成测试
pytest tests/core/infra/vector/ -m "not integration"
```

## 注意事项

1. **异步优先**：在 FastAPI 路由中推荐使用异步方法（`astartup`、`asimilarity_search` 等）
2. **单例模式**：`get_vector_store()` 返回单例，多次调用返回同一实例
3. **集合 Schema**：所有集合使用统一的 Schema（id、embedding、document、metadata）
4. **分数归一化**：所有后端的相似度分数都归一化到 0-1 范围（越高越相似）
5. **过滤限制**：ChromaDB 的过滤能力较弱，复杂查询建议使用 Milvus
6. **Partition 隔离**：Milvus 的 Partition 功能不是 BaseVectorStore 的一部分，仅在 MilvusClient 中可用

## 扩展新后端

添加新的向量数据库后端：

1. 创建新文件 `core/infra/vector/newdb.py`
2. 继承 `BaseVectorStore` 并实现所有抽象方法
3. 在 `__init__.py` 的工厂函数中添加分支
4. 在 `settings.py` 中添加配置
5. 编写单元测试和集成测试

```python
# core/infra/vector/newdb.py
from boagent.core.infra.vector.base import BaseVectorStore

class NewDBClient(BaseVectorStore):
    def startup(self) -> None:
        # 实现连接逻辑
        pass
    
    # ... 实现其他方法
```
