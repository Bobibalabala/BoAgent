## Context

BoAgent 需要向量数据库支持语义搜索场景（Agent 记忆、RAG 知识库、技能匹配）。技术选型使用 **Milvus**（生产环境）和 **ChromaDB**（本地开发测试）。

**选择 ChromaDB 的原因**：
- 纯 Python 实现，无需额外服务（Milvus 需要 Docker）
- 自动持久化到本地文件
- API 简单友好，与 Milvus 类似
- 适合开发测试、小规模部署、离线环境

当前 `core/infra` 已有 database、cache、storage 模块。向量模块需要对齐这些模块的设计模式。

现有 `core/infra/vector/` 目录包含初步骨架（base.py、milvus.py、memory.py），但设计不完整且不符合项目规范。

## Goals / Non-Goals

**Goals:**
- 实现 **MilvusClient**（生产环境）：分布式、高性能、Partition 支持
- 实现 **ChromaClient**（本地开发）：轻量级、纯 Python、自动持久化
- 提供 **BaseVectorStore** 抽象基类，统一两种实现的接口
- 统一过滤语法（MongoDB 风格），自动转换为各向量库表达式
- 提供 **工厂函数** `get_vector_store()`，根据配置返回对应客户端
- 同步/异步双接口，对齐 database/cache 模块的 `a` 前缀约定
- 生命周期管理（startup/shutdown），集成到 main.py
- 完整的单元测试和集成测试（ChromaDB、Milvus）

**Non-Goals:**
- 不封装 Embedding 模型调用（由业务层负责）
- 不支持其他向量库（Qdrant、FAISS 等，按需扩展）
- ChromaDB 不支持 Partition（Milvus 特性）

## Decisions

### 1. 抽象基类定义核心接口，具体实现扩展特有能力

**决策**: `BaseVectorStore` 定义所有向量库的**共有核心接口**，具体实现类（MilvusClient、ChromaClient）在各自文件中扩展**特有能力**

**理由**:
- **共有能力保证**：BaseVectorStore 定义核心 CRUD、搜索、集合管理等所有向量库都支持的操作
- **特有能力扩展**：各实现类在自己的文件中添加特有方法（如 MilvusClient 的 Partition 管理）
- **接口一致性**：业务代码依赖 BaseVectorStore，保证基础功能可用
- **灵活扩展**：需要特定功能时，可以直接使用具体实现类

**架构**:
```python
# base.py - 定义共有接口（所有向量库都必须实现）
class BaseVectorStore(ABC):
    # 生命周期（共有）
    @abstractmethod
    def startup(self) -> None: pass
    
    # 集合管理（共有）
    @abstractmethod
    def create_collection(self, name: str, dimension: int, ...) -> None: pass
    
    # 向量操作（共有）
    @abstractmethod
    def insert(self, collection, documents, embeddings, ...) -> list[str]: pass
    
    # 相似度搜索（共有）
    @abstractmethod
    def similarity_search(self, collection, query_embedding, k, filter) -> list: pass
    
    # ... 其他共有方法

# milvus.py - Milvus 实现 + 特有能力
class MilvusClient(BaseVectorStore):
    # 实现所有 BaseVectorStore 的抽象方法
    def startup(self) -> None: ...
    def insert(self, ...) -> list[str]: ...
    
    # Milvus 特有能力（Partition 管理）
    def create_partition(self, collection: str, partition_name: str) -> None:
        """创建分区（Milvus 特有功能）。"""
    
    def list_partitions(self, collection: str) -> list[str]:
        """列出分区（Milvus 特有功能）。"""
    
    # Milvus 特有能力（高级搜索）
    def range_search(self, collection, query_embedding, radius) -> list:
        """范围搜索（Milvus 特有功能）。"""

# chroma.py - ChromaDB 实现（只实现共有接口）
class ChromaClient(BaseVectorStore):
    # 实现所有 BaseVectorStore 的抽象方法
    def startup(self) -> None: ...
    def insert(self, ...) -> list[str]: ...
    
    # ChromaDB 没有 Partition，不提供该方法
    # 如果业务代码依赖 BaseVectorStore，不会调用 Partition 方法
```

**使用模式**:
```python
# 模式 1: 使用共有接口（推荐）
from boagent.core.infra.vector import get_vector_store, BaseVectorStore

def search_memory(vector_store: BaseVectorStore, query_emb):
    # 只使用共有接口，兼容所有向量库
    return vector_store.similarity_search("memory", query_emb, k=10)

# 模式 2: 使用特有功能（明确依赖 Milvus）
from boagent.core.infra.vector import MilvusClient

def search_with_partition(vector_store: MilvusClient, query_emb):
    # 使用 Milvus 特有的 Partition 功能
    return vector_store.similarity_search(
        collection="memory",
        query_embedding=query_emb,
        k=10,
        partition_names=["session_001", "session_002"]  # Milvus 特有
    )
```

**优点**:
- ✅ 共有能力明确：BaseVectorStore 是最小接口契约
- ✅ 特有能力灵活：不强制所有实现支持所有功能
- ✅ 业务代码清晰：依赖 BaseVectorStore 就知道只用共有功能
- ✅ 类型安全：需要特有功能时明确声明类型（MilvusClient）

**替代方案**:
- 方案 A：把所有可能功能都放 BaseVectorStore → ChromaDB 需要实现不支持的方法（抛异常），接口臃肿
- 方案 B：每个实现完全独立，无抽象基类 → 业务代码难以切换向量库

### 2. 提供工厂函数

**决策**: 提供 `get_vector_store()` 工厂函数，根据 `settings.vector_store_type` 返回对应客户端

**理由**:
- **配置驱动切换**：开发环境用 ChromaDB，生产环境用 Milvus
- 业务代码统一调用 `get_vector_store()`，无需关心底层实现
- 对齐 database 的 `DatabaseManager.get_instance()` 模式

**实现**:
```python
def get_vector_store() -> BaseVectorStore:
    """根据配置返回向量存储客户端。"""
    if settings.vector_store_type == "milvus":
        return MilvusClient(
            host=settings.milvus_host,
            port=settings.milvus_port,
        )
    elif settings.vector_store_type == "chroma":
        return ChromaClient(
            persist_directory=settings.chroma_persist_directory
        )
    else:
        raise ValueError(f"Unknown vector_store_type: {settings.vector_store_type}")
```

**替代方案**:
- 直接实例化 → 业务代码需要判断环境，代码重复

### 3. 过滤语法转换（支持多后端）

**决策**: 只支持 dict → 各向量库表达式，FilterConverter 支持 Milvus 和 ChromaDB

**理由**:
- dict 提供类型安全、防注入、抽象统一
- MongoDB 风格语法（业界标准）
- FilterConverter 支持多后端转换：
  - `to_milvus_expr()` → Milvus 表达式
  - `to_chroma_filter()` → ChromaDB where 条件

**实现**:
```python
# Milvus 表达式（字符串）
expr = FilterConverter.to_milvus_expr({"age": {"$gte": 18}})
# → "age >= 18"

# ChromaDB 过滤（dict）
where = FilterConverter.to_chroma_filter({"age": {"$gte": 18}})
# → {"age": {"$gte": 18}}  # ChromaDB 本身就用类似语法
```

**替代方案**:
- 混合方案（dict + str） → 增加复杂度，dict 已覆盖 95% 场景
- 只支持字符串 → 无类型检查，易出错，难切换向量库

### 4. 多集合检索设计

**决策**: 提供 `multi_collection_search()` 和 Partition 支持

**理由**:
- 业务场景：跨会话记忆检索、多租户知识库
- Partition（同业务逻辑分片，性能最优）+ multi_collection（跨业务检索）覆盖所有场景
- 异步版本真正并发（asyncio.gather）

**实现**:
```python
# Partition（推荐）
vector.similarity_search(
    collection="agent_memory_alice",
    partition_names=["session_001", "session_002", "session_003"]
)

# 多 Collection
await vector.amulti_collection_search(
    collections=["kb_public", "kb_team_123", "kb_user_456"],
    query_embedding=emb,
    k=10
)
```

### 5. 配置管理

**决策**: 配置从 `settings` 读取，支持以下参数

```python
# settings.py
vector_store_type: str = "chroma"  # "milvus" | "chroma"

# Milvus 配置
milvus_host: str = "localhost"
milvus_port: int = 19530
milvus_user: str = ""
milvus_password: str = ""
milvus_secure: bool = False
milvus_timeout: int = 30
milvus_max_retries: int = 3

# ChromaDB 配置
chroma_persist_directory: str = ".data/chroma"  # 持久化目录

# 通用配置
vector_default_metric_type: str = "COSINE"  # L2, IP, COSINE
```

### 6. 同步/异步接口

**决策**: 所有核心方法提供同步和异步版本，异步方法以 `a` 前缀

**理由**:
- 对齐 database/cache 模块约定
- FastAPI 路由推荐使用异步方法（避免阻塞事件循环）
- 队列任务等场景可用同步方法

**示例**:
```python
# 统一调用方式
from boagent.core.infra.vector import get_vector_store

vector = get_vector_store()  # 根据 settings.vector_store_type 返回

# 同步
vector.insert(collection, docs, embeddings)
results = vector.similarity_search(collection, query_emb, k=10)

# 异步（推荐用于 FastAPI）
await vector.ainsert(collection, docs, embeddings)
results = await vector.asimilarity_search(collection, query_emb, k=10)
```

## Risks / Trade-offs

### 风险 1: Milvus 连接不稳定

**风险**: gRPC 连接可能因网络抖动或 Milvus 重启中断

**缓解**:
- 实现重试机制（max_retries=3）
- startup() 时检查连接，失败快速报错
- health_check() 方法用于健康探测
- 开发环境可切换到 ChromaDB，不依赖 Milvus 服务

### 风险 2: 向量维度不匹配

**风险**: 插入向量维度与 Collection 定义不符会报错

**缓解**:
- create_collection() 时明确指定 dimension
- insert() 时校验向量维度
- 错误信息清晰（包含期望维度和实际维度）

### 风险 3: 过滤表达式差异

**风险**: Milvus 和 ChromaDB 的过滤语法不完全一致

**缓解**:
- FilterConverter 统一输入（dict），各自转换输出
- 文档说明两种向量库的过滤能力差异
- 单元测试覆盖两种后端的转换逻辑

### 风险 4: ChromaDB 性能限制

**风险**: ChromaDB 不适合大规模生产环境（百万级向量）

**缓解**:
- 明确定位：ChromaDB 用于开发测试、小规模部署
- 生产环境强制使用 Milvus
- 文档说明各自的适用场景和性能特性

### Trade-off: 接口统一 vs 特性差异

**权衡**: 统一接口可能无法充分利用各向量库的特有功能

**理由**:
- BaseVectorStore 定义核心 CRUD 接口（80% 场景）
- Milvus 特有功能（如 Partition）仍然暴露
- ChromaDB 不支持 Partition，调用时返回友好提示
- 文档说明各实现的特性差异

### Trade-off: ChromaDB vs Mock

**权衡**: 使用 ChromaDB 测试 vs 使用 Mock

**ChromaDB 优势**:
- 真实的向量搜索行为（ANN 算法）
- 无需维护 Mock 逻辑
- 可以测试真实的相似度排序

**Mock 优势**:
- 测试速度更快
- 不依赖文件系统
- 可以精确控制返回值

**决策**: 两者结合
- 单元测试：Mock MilvusClient（测试逻辑）
- 集成测试：真实 ChromaDB + Milvus（测试行为）
