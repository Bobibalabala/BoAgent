## Context

当前 `AgentSpecStorage` 从 `AgentORM` 直接生成扁平 JSON，写入 `model_id`、`system_prompt` 等数据库字段；模型目录记录中的 `model_name`、`provider` 和 `model_kind` 尚未参与 spec 生成。Agent 数据库使用 `system_prompt` 文本字段，而运行时目标结构需要 JSON prompt。现有 Agent 生命周期和 spec 文件管理已经稳定，本变更只规范化内容及其来源，不改变文件路径和生命周期。

## Goals / Non-Goals

**Goals:**

- 建立由数据库 Agent 记录和关联 Model 记录生成的规范化 spec。
- 使用 `agent_info`、`model`、`prompt`、`agent_config`、`tools`、`mcps`、`skills` 顶层结构。
- 将 `model_id` 作为数据库查询关系，使用关联模型的非敏感信息填充 spec，不把 ID 或凭据写入文件。
- 将 Agent 的 Prompt 迁移为 JSON 对象并在 API、数据库、spec 之间保持一致。
- 保持现有 draft 路径、原子写入、启动/关闭同步、归档和软删除行为。

**Non-Goals:**

- 不实现 Agent 发布接口、历史版本仓库或不可变版本快照。
- 不新增 `schema_version`、fallback model、tool-call model 或 instruction blocks。
- 不添加当前项目不存在的 execution 参数或推测性的 Agent Creator 参数。
- 不实现 tools、MCP、skills 的资源管理或查询；当前仅保留空数组字段。
- 不把 description 从数据库移除；它只是不进入运行时 spec。

## Decisions

### 1. Spec 由应用层组装，存储层只负责文件

Agent service 或启动同步流程负责读取 Agent，并按 `model_id` 查询 ModelORM，再组装不可变的 spec payload；`AgentSpecStorage` 接收已解析 payload，只负责路径、JSON 编码、原子替换和删除。这样避免文件基础设施自行创建数据库会话或隐藏跨模块查询。

### 2. 顶层字段和数据映射固定

```text
agent_info.agent_id ← AgentORM.agent_id
agent_info.name     ← AgentORM.name
agent_info.version  ← AgentORM.status (draft/published)
model.primary_model ← ModelORM.model_name
model.provider      ← ModelORM.provider
model.model_kind    ← ModelORM.model_kind
model.config        ← AgentORM.model_config 或 {}
prompt              ← AgentORM.prompt 或默认对象
agent_config        ← AgentORM.agent_config 或 {}
tools               ← []
mcps                ← []
skills              ← []
```

`description`、所有权、启用状态、时间戳、删除时间、`model_id` 和敏感凭据排除在 spec 外。没有关联模型时模型名称及关联模型字段使用 `null`，不伪造模型名称。

### 3. Prompt 使用 JSON 列

Agent ORM 将 `system_prompt` 替换为非空 JSON `prompt` 列。其规范化形状为 `{"system": ..., "developer": ...}`；缺失值归一化为 `null`。API 创建、更新和响应同步使用 `prompt` 对象，避免保留两套 Prompt 来源。

### 4. 生命周期保持现有实现

继续使用 `AI_DIR/agents/{agent_id}/draft/spec.json`，创建、编辑和复制时写入，启动时为未软删除记录重建，关闭时删除，归档和软删除按当前代码删除或保持现有行为。`agent_info.version` 是文件内容中的状态映射，不改变路径布局。

### 5. 数据库迁移采用一次性字段迁移

迁移将已有 `system_prompt` 字符串转换为 `prompt.system`，`prompt.developer` 填充 `null`，再移除旧列。回滚迁移时将 `prompt.system` 恢复到 `system_prompt`；无法表达的 developer 内容不回写旧字段。应用层对空值继续提供默认对象。

## Risks / Trade-offs

- [Risk] 只保存模型名称可能存在同名模型 → 生成时优先使用当前有效关联记录；运行时名称解析若不唯一必须报配置错误，不能随机选择。
- [Risk] 现有旧 spec 仍是扁平格式 → 启动同步以数据库为权威并覆盖生成新格式，测试覆盖重建行为；不把旧文件当作新的数据来源。
- [Risk] `agent_config` 中可能包含当前 Creator 尚未消费的键 → 本变更只负责保存现有数据库配置，不声明新增运行时能力；后续装配层单独定义白名单。
- [Risk] Agent 写入成功但模型查询失败会导致 spec 不完整 → 生成前完成模型查询；明确无 model_id 时输出空模型值，查询异常按现有服务错误边界处理并避免写入错误快照。
- [Risk] prompt 列迁移影响旧 API 客户端 → 这是有意的兼容性变更；同步更新 API schema、文档和测试，不保留旧字段别名。
