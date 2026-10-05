## Context

Agent 编辑态目前只保存在数据库中。Agent 应用服务已经集中编排创建、更新、复制、启用、禁用和软删除生命周期，HTTP 请求由现有 `UnitOfWork` 在请求成功后提交事务。运行时需要一个相对于进程当前工作目录解析的文件系统配置源，路径由 `AI_DIR` 和 Agent ID 组成。

## Goals / Non-Goals

**Goals:**

- 在 `AI_DIR/agents/{agent_id}/draft/spec.json` 保存仅供运行时加载的 Agent 配置。
- 在创建、更新、复制、重新启用时生成或原子覆盖 spec 文件。
- 在禁用和软删除时幂等删除 spec 文件。
- 通过核心 `Settings` 暴露 `AI_DIR`，默认 `.data`，不自行调用 `os.getenv`。
- 保持 Agent 数据库事务、现有 API 字段和权限模型不变。

**Non-Goals:**

- 不新增数据库表或 spec 数据库字段。
- 不实现发布快照、版本管理、归档文件或 spec 恢复历史。
- 不把 spec 文件作为 Agent 管理信息或权限信息的权威来源。
- 不改变 HTTP 请求和响应格式。
- 不实现运行时加载器本身；本变更只定义并维护运行时文件。

## Decisions

### 1. 在 Agent 基础设施层增加文件存储适配器

新增 Agent 模块基础设施类，负责根据 `AI_DIR` 构造路径、生成运行时 payload、原子写入和幂等删除。应用服务持有该适配器并在生命周期方法中调用它，路由不直接操作文件系统。这样可以遵守模块分层，同时避免把 Agent 业务格式放入 `core`。

考虑过在 `core/infra/storage` 中增加通用 JSON 文件存储，但当前需求只有 Agent 运行时 spec，抽象通用存储会扩大范围且不能承载 Agent payload 规则，因此暂不采用。

### 2. spec payload 只包含运行时字段

spec 使用稳定的运行时配置字段：`agent_id`、`name`、`description`、`agent_type`、`model_id`、`model_config`、`agent_config`、`system_prompt`、`tool_ids`、`mcp_ids` 和 `skill_ids`。不写入 `spec_version`、`owner_id`、`status`、`enabled`、`created_at`、`updated_at` 或 `deleted_at`；文件存在表示该 Agent 有可加载的运行时配置。

payload 从 ORM 当前值构造，空 JSON 对象和列表统一写成 `{}` / `[]`，避免数据库 NULL 值污染运行时格式。

### 3. 文件路径相对于当前工作目录解析

`Settings.ai_dir` 默认值为 `.data`，字段由 Pydantic Settings 从 `AI_DIR` 环境变量映射。适配器使用 `Path(settings.ai_dir)`，不根据源码目录或项目根目录重写相对路径，以保持与进程启动目录一致的约定。

### 4. 使用临时文件和 `os.replace` 原子覆盖

写入时先创建 `draft` 目录并写入同目录临时文件，再通过 `os.replace` 替换目标文件。临时文件使用唯一名称，JSON 使用 UTF-8、缩进格式和 `ensure_ascii=False`。删除使用 `unlink(missing_ok=True)`，只删除 `spec.json`，不递归删除 Agent 目录。

### 5. 在应用服务和应用生命周期中同步文件

AgentService 负责请求内的 Agent 变化：

- `acreate`、`aupdate`、`aduplicate`：保存当前 ORM 配置到 spec。
- `asoft_delete`：删除 spec。
- `aset_enabled`：只更新数据库启用状态，不删除或重建 spec。
- `aarchive`：不操作 spec，保持归档与运行时文件的独立性。

应用 lifespan 负责进程级同步：

- 数据库连接池初始化后，查询所有 `deleted_at IS NULL` 的 Agent，不区分启用状态和归档状态，生成或覆盖各自的 draft spec。
- 服务停止时删除所有 Agent 的 draft spec；删除失败应记录并继续执行其它资源的关闭流程。

文件操作失败时让请求失败，避免成功响应掩盖运行时文件缺失。spec 是可由数据库重建的派生数据，不引入 outbox 或额外事务表。

## Risks / Trade-offs

- [数据库与文件提交不是同一事务] → 文件操作发生在 UnitOfWork commit 前；首版接受极端 commit 失败造成的短暂不一致，并保证写入原子、删除幂等，后续可增加重建命令。
- [同步文件 I/O 发生在异步服务方法中] → 单次 spec 文件很小且生命周期写入频率低；后续若出现高频写入，再迁移到专用异步文件适配器或线程池。
- [禁用不再影响文件] → 启用状态只代表数据库管理状态；服务启动时统一重建所有未软删除 Agent 的 spec，避免依赖单次启用请求修复文件。
- [相对 AI_DIR 依赖启动目录] → 在配置文档和测试中明确当前工作目录语义，部署时建议使用绝对路径以消除歧义。

## Migration Plan

无需数据库迁移。部署代码后，新创建、修改、复制和重新启用的 Agent 会生成 spec；已有 Agent 不自动补写文件，可通过后续重建流程或重新保存来生成。回滚代码不会删除已经生成的文件，旧代码也不会读取它们。

## Open Questions

无。归档 Agent 是否删除 spec 不属于本次需求，保持现有文件不变。
