# core/infra/graph

图数据库抽象层。用于存储和查询图结构数据（顶点和边）。

## 边界

| 在这里 | 不在这里 |
|--------|----------|
| 图连接和查询 | 业务实体建模 |
| Schema 管理（顶点类型、边类型） | 业务语义（如"查找技能依赖"） |
| 基础 CRUD 操作 | 复杂业务查询逻辑 |

业务模块通过这里的接口操作图数据库，业务语义封装在业务层。

## 设计

### 抽象基类：BaseGraphStore

定义图数据库的统一接口：

- `connect()` / `disconnect()` - 连接管理
- `execute_query(query, params)` - 执行原始查询（支持不同数据库的查询语言）
- `execute_batch(queries)` - 批量执行查询（事务）
- `create_vertex_type(name, properties)` - 创建顶点类型
- `create_edge_type(name, from_type, to_type, properties)` - 创建边类型
- `insert_vertex(vertex_type, properties)` - 插入顶点
- `insert_edge(edge_type, from_id, to_id, properties)` - 插入边
- `get_neighbors(vertex_id, edge_type, direction)` - 获取邻居

### 实现

#### NebulaClient

NebulaGraph 实现（TODO）。

使用 nGQL 查询语言。配置从 `settings.nebula_*` 读取。

### 工厂函数

`get_graph_store()` 根据 `settings.graph_store_type` 返回对应实例：
- `"nebula"` → NebulaClient
- `"none"` 或未配置 → None

单例模式，进程内只创建一次。

## 使用方式

```python
from core.infra.graph import get_graph_store

# 获取图存储
graph_store = get_graph_store()

if graph_store is None:
    # 图数据库未启用
    return

# 创建 Schema
graph_store.create_vertex_type("Skill", {"name": "string", "description": "string"})
graph_store.create_edge_type("depends_on", "Skill", "Skill")

# 插入顶点
skill1_id = graph_store.insert_vertex("Skill", {"name": "Python", "description": "编程语言"})
skill2_id = graph_store.insert_vertex("Skill", {"name": "Django", "description": "Web框架"})

# 插入边
graph_store.insert_edge("depends_on", skill2_id, skill1_id)

# 查询邻居
neighbors = graph_store.get_neighbors(skill2_id, "depends_on", direction="out")

# 原始查询（nGQL）
results = graph_store.execute_query(
    "MATCH (s:Skill)-[:depends_on*1..3]->(dep:Skill) WHERE id(s) == $id RETURN dep",
    params={"id": skill2_id}
)
```

## 查询语言抽象

不同图数据库使用不同查询语言：
- NebulaGraph: nGQL
- Neo4j: Cypher

抽象基类提供 `execute_query()` 接受原始查询，业务层根据具体实现选择查询语法。

便捷方法（如 `insert_vertex`, `get_neighbors`）提供跨实现的可移植操作。

## 后续开发

当前只提供基础框架和接口定义。具体实现在后续工作中完成：

1. 完成 NebulaClient 的连接和操作实现
2. 根据实际需求扩展接口（如路径查询、子图提取等）
3. 如需支持 Neo4j，添加 Neo4jClient 实现
