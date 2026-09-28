# core/infra

基础设施层：管理所有外部数据存储和服务的连接。

统一管理关系数据库、缓存、对象存储、向量数据库、图数据库、全文搜索等基础设施的抽象和实现。

## 设计原则

1. **统一抽象**：每种基础设施有抽象基类，定义统一接口
2. **懒加载单例**：进程级连接，首次使用时创建
3. **配置驱动**：从 `settings` 读取配置，支持多环境
4. **依赖注入**：业务代码依赖抽象，便于测试和切换实现
5. **职责边界**：只管连接和基础操作，业务语义在模块层

## 子模块

### database/ - 关系数据库

原 `core/db`，保持 API 向后兼容。

**功能**：
- DatabaseManager: 引擎和连接池管理
- Session 工厂：同步/异步 Session
- UnitOfWork: 事务边界管理
- BaseRepository: 仓储基类

**配置**：`settings.database_url`

**文档**：[database.md](database/database.md)

### cache/ - 缓存层

**状态**：✅ 已完成

**功能**：
- KV 存储（get/set/delete/exists/expire/ttl）
- 原子计数（incr/decr）
- 分布式锁（lock/alock）
- Hash 操作（hset/hget/hgetall/hdel）
- 批量操作（mget/mset）
- Python 对象序列化（use_pickle 参数）

**实现**：
- RedisClient（单例，redis-py 封装）

**配置**：
- `settings.redis_url`
- `settings.redis_max_connections`

**文档**：[cache.md](cache/cache.md)

### storage/ - 对象存储

**状态**：✅ 已完成

**功能**：
- 文件上传/下载（put/get）
- 删除（delete）
- 存在检查（exists）
- 获取元数据（get_metadata）
- 列出对象（list）
- 同步/异步双接口（所有方法支持 async 版本）
- Key 自动规范化（去除前导斜杠、防止路径穿越）
- 自动创建 Bucket
- 内置重试机制（3次，自适应模式）

**实现**：
- S3Client（S3/MinIO，boto3 + aioboto3）

**配置**：
- `settings.s3_endpoint`: 默认 "http://localhost:9000"
- `settings.s3_access_key`: 默认 "boagents"
- `settings.s3_secret_key`: 默认 "boagents123"
- `settings.s3_bucket`: 默认 "boagent"
- `settings.s3_region`: 默认 "us-east-1"
- `settings.s3_use_ssl`: 默认 false
- `settings.s3_max_retries`: 默认 3
- `settings.s3_connect_timeout`: 默认 5
- `settings.s3_read_timeout`: 默认 60

**工厂**：`get_storage_client()`

**文档**：[storage/GUIDE.md](storage/GUIDE.md)

### vector/ - 向量数据库

**状态**：✅ 已完成

**功能**：
- 向量插入/查询/删除（insert/get_by_id/delete）
- 相似度搜索（similarity_search）
- 多集合并发搜索（amulti_collection_search）
- 集合管理（create_collection/drop_collection/list_collections）
- 元数据更新（update_metadata）
- 统一过滤语法（MongoDB 风格，自动转换）
- 同步/异步双接口（所有方法支持 async 版本）

**实现**：
- MilvusClient（Milvus，生产环境，支持 Partition）
- ChromaClient（ChromaDB，本地开发，纯 Python）

**配置**：
- `settings.vector_store_type`: "milvus" | "chroma"
- Milvus: `settings.milvus_host`, `settings.milvus_port`, `settings.milvus_user`, `settings.milvus_password`
- ChromaDB: `settings.chroma_persist_directory`
- 通用: `settings.vector_default_metric_type`

**工厂**：`get_vector_store()`

**文档**：[vector/vector.md](vector/vector.md)

**注意**：Embedding 生成由业务层负责，这里只管向量存储。

### graph/ - 图数据库

**功能**：
- 原始查询执行（execute_query）
- Schema 管理（create_vertex_type/create_edge_type）
- 顶点和边操作（insert_vertex/insert_edge）
- 邻居查询（get_neighbors）

**实现**（TODO）：
- NebulaClient（NebulaGraph，生产）

**配置**：
- `settings.graph_store_type`: "nebula" | "none"
- `settings.nebula_host`, `settings.nebula_port`, `settings.nebula_user`, `settings.nebula_password`

**工厂**：`get_graph_store()`（返回 None 表示未启用）

**文档**：[graph.md](graph/graph.md)

### search/ - 全文搜索

**功能**：
- 生命周期管理（startup/shutdown）
- 索引管理（create_index/delete_index/exists_index）
- 文档 CRUD（index/bulk/get/update/delete）
- 全文搜索（search）

**实现**：
- ElasticsearchClient（Elasticsearch 8.x，支持同步和异步）

**配置**：
- `settings.elasticsearch_url`
- `settings.elasticsearch_max_retries`
- `settings.elasticsearch_timeout`

**使用**：直接实例化 `ElasticsearchClient()`，默认复用进程内单例；测试时可传入 `singleton=False`。

**文档**：[search.md](search/search.md)

### http_client/ - 出站 HTTP 客户端

**功能**：
- 同步和异步 HTTP 请求；
- 常用 HTTP 方法、查询参数、请求头和认证；
- JSON、表单、文本和字节请求体；
- 统一响应模型和网络异常；
- 超时、代理、TLS/证书、连接池和显式重试配置。

**实现**：
- `HttpClient`：基于 `httpx` 的同步客户端；
- `AsyncHttpClient`：基于 `aiohttp` 的异步客户端。

**配置**：
- `settings.http_*`，从 `.env` 或进程环境变量加载；
- 当前不限制调用方提供的 URL、域名或 IP 地址。

**文档**：[http_client.md](http_client/http_client.md)


### 直接使用客户端

```python
from boagent.core.infra.search import ElasticsearchClient

search = ElasticsearchClient()
search.startup()
try:
    result = search.search("docs", query="Python")
finally:
    search.shutdown()
```

### 依赖注入（推荐）

```python
from boagent.core.infra.cache import BaseCacheStore, get_cache_store

class MyService:
    def __init__(self, cache: BaseCacheStore | None = None):
        self.cache = cache or get_cache_store()
    
    def do_something(self):
        self.cache.set("key", "value")

# 生产环境
service = MyService()

# 测试环境
from boagent.core.infra.cache import MemoryCacheClient
service = MyService(cache=MemoryCacheClient())
```

### 业务层扩展

业务模块可以继承基类添加业务语义：

```python
from boagent.core.infra.vector import BaseVectorStore, get_vector_store

class AgentMemoryStore:
    """Agent 记忆存储 - 业务语义封装。"""
    
    def __init__(self, vector_store: BaseVectorStore | None = None):
        self.vector_store = vector_store or get_vector_store()
    
    def save_conversation(self, agent_id: str, messages: list[str], embeddings):
        """保存对话记忆（业务方法）。"""
        collection = f"agent_memory_{agent_id}"
        self.vector_store.insert(collection, messages, embeddings)
```

## 与其他 core 模块的关系

```
core/
├── config/         → 提供配置给 infra
├── common/         → 通用工具（ID、时钟）
├── http/           → HTTP 协议层
├── security/       → 安全机制
├── middleware/     → 请求拦截（使用 infra/database）
├── logging/        → 日志
└── infra/          → 基础设施层 ⭐
    ├── database/   → 中间件、业务模块使用
    ├── cache/      → 业务模块使用
    ├── storage/    → 业务模块使用
    ├── vector/     → 业务模块使用
    ├── graph/      → 业务模块使用
    └── search/     → 业务模块使用
```

## 配置清单

所有基础设施配置集中在 `core/config/settings.py`：

```python
class Settings(BaseSettings):
    # 关系数据库
    database_url: str
    
    # 缓存
    cache_type: str = "redis"
    redis_url: str
    
    # 对象存储
    storage_type: str = "s3"
    s3_endpoint: str
    s3_access_key: str
    s3_secret_key: str
    s3_bucket: str
    
    # 向量数据库
    vector_store_type: str = "chroma"  # "milvus" | "chroma"
    
    # Milvus 配置
    milvus_host: str = "localhost"
    milvus_port: int = 19530
    milvus_user: str = ""
    milvus_password: str = ""
    milvus_secure: bool = False
    milvus_timeout: int = 30
    
    # ChromaDB 配置
    chroma_persist_directory: str = ".data/chroma"
    
    # 通用向量配置
    vector_default_metric_type: str = "COSINE"
    
    # 图数据库
    graph_store_type: str = "nebula"
    nebula_host: str = "localhost"
    nebula_port: int = 9669
    nebula_user: str = "root"
    nebula_password: str = "nebula"
    
    # 全文搜索
    elasticsearch_url: str = "http://localhost:9200"
    elasticsearch_max_retries: int = 3
    elasticsearch_timeout: int = 30
```

## 测试策略

1. **单元测试**：使用内存实现（MemoryCacheClient, LocalStorageClient, InMemoryVectorStore）
2. **集成测试**：使用真实外部服务（Docker Compose 启动依赖）
3. **Mock 测试**：Mock 抽象基类

## 后续工作

当前状态：
- ✅ database: 已完成，功能完整
- ✅ cache: 已完成，RedisClient 实现
- ✅ storage: 已完成，S3/MinIO 实现
- ✅ vector: 已完成，Milvus + ChromaDB 实现
- ⏳ graph: 基础设计完成，TODO 具体实现
- ✅ search: ElasticsearchClient 已完成基础实现

后续开发优先级：
1. 完成 search 的 Elasticsearch 实现（用于技能/工具索引）
2. 完成 graph 的 NebulaGraph 实现（用于知识图谱）
