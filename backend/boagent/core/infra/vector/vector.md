# core/infra/vector

向量数据库抽象层。用于存储和检索向量（embeddings），支持语义搜索。

## 边界

| 在这里 | 不在这里 |
|--------|----------|
| 向量存储和检索 | Embedding 模型调用（由业务层负责） |
| 集合管理 | 向量生成逻辑 |
| 相似度搜索 | 业务语义（如"搜索记忆"） |

业务模块调用 Embedding 模型生成向量，然后通过这里的接口存储和检索。不在此处封装模型调用。

## 设计

### 抽象基类：BaseVectorStore

定义向量数据库的统一接口：

- `connect()` / `disconnect()` - 连接管理
- `create_collection(name, dimension)` - 创建集合
- `insert(collection, documents, embeddings, metadata)` - 插入向量
- `similarity_search(collection, query_embedding, k, filter)` - 相似度搜索
- `delete(collection, ids)` - 删除向量

### 实现

#### MilvusClient

Milvus 向量数据库实现（TODO）。

配置从 `settings.milvus_host` 和 `settings.milvus_port` 读取。

#### InMemoryVectorStore

内存实现，用于测试和开发（TODO）。

使用简单的余弦相似度或欧氏距离计算相似度。

### 工厂函数

`get_vector_store()` 根据 `settings.vector_store_type` 返回对应实例：
- `"milvus"` → MilvusClient
- `"memory"` → InMemoryVectorStore

单例模式，进程内只创建一次。

## 使用方式

```python
from core.infra.vector import get_vector_store

# 获取向量存储
vector_store = get_vector_store()

# 创建集合
vector_store.create_collection("agent_memory_123", dimension=768)

# 插入向量（embeddings 由业务层生成）
ids = vector_store.insert(
    collection="agent_memory_123",
    documents=["对话内容1", "对话内容2"],
    embeddings=[[0.1, 0.2, ...], [0.3, 0.4, ...]],
    metadata=[{"type": "conversation"}, {"type": "conversation"}],
)

# 相似度搜索
results = vector_store.similarity_search(
    collection="agent_memory_123",
    query_embedding=[0.15, 0.25, ...],
    k=5,
)
# 返回: [{"id": "...", "document": "...", "metadata": {...}, "score": 0.95}, ...]
```

## 业务层扩展示例

```python
from core.infra.vector import BaseVectorStore, get_vector_store

class AgentMemoryStore:
    """Agent 记忆存储 - 业务语义封装。"""
    
    def __init__(self, vector_store: BaseVectorStore | None = None):
        self.vector_store = vector_store or get_vector_store()
    
    def save_conversation(
        self,
        agent_id: str,
        messages: list[str],
        embeddings: list[list[float]],
    ) -> None:
        """保存对话记忆（业务方法）。"""
        collection = f"agent_memory_{agent_id}"
        self.vector_store.insert(
            collection=collection,
            documents=messages,
            embeddings=embeddings,
            metadata=[{"type": "conversation"} for _ in messages],
        )
```

## 后续开发

当前只提供基础框架和接口定义。具体实现在后续工作中完成：

1. 完成 MilvusClient 的连接和操作实现
2. 完成 InMemoryVectorStore 的相似度计算
3. 根据实际需求扩展接口（如批量操作、混合搜索等）
