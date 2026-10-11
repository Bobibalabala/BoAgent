## Context

Agent 编辑态数据库记录以 `tool_ids` 保存工具绑定，不复制工具配置。现有普通用户工具目录只返回 enabled 且 implementation_available 的条目；这无法满足绑定界面显示所有启用工具并标识实现状态的需求。当前草稿 spec 由 `AgentSpecStorage._payload()` 生成，但 `tools` 被固定为 `[]`；发布流程则在 `AgentService.apublish()` 中按 ID 读取工具并生成快照。执行器 `AgentAssembler._create_tools()` 已能从内嵌 spec 字段实例化 builtin 与 HTTP 工具。

本变更涉及 Agent、工具目录、spec 持久化和前端编辑器。继续使用现有数据库和 API 边界，不在前端传递或拼装运行时工具配置。工具配置中的认证秘密不能通过目录响应暴露；spec 快照应沿用现有秘密过滤规则，运行时只通过受控引用解析秘密，不将明文写入 spec。

## Goals / Non-Goals

**Goals:**

- 提供支持 keyword 模糊搜索和分页的 Agent 工具候选目录，候选范围为未删除且 `enabled=1` 的工具；返回 `implementation_available`，使实现不可用工具可以显示但不可新绑定。
- 在 Agent 编辑器中提供可滚动、可搜索的工具列表和每项绑定 checkbox，保存的 Agent 编辑记录仍只存 `tool_ids`。
- Agent 保存后生成包含所绑定工具运行时实例化信息的 draft spec；发布快照遵循相同的工具数据结构和有效性规则。
- 让执行器能够直接使用 spec 中的工具快照实例化工具，并用测试覆盖保存、快照和装配链路。
- 对已绑定后转为不可用的工具保留 ID 和可见状态，允许用户解除绑定，避免静默丢失。

**Non-Goals:**

- 不在 Agent 表中冗余存储工具名称、参数或 HTTP 配置。
- 不允许绑定 `enabled=0`、已删除或 `implementation_available=0` 的工具。
- 不实现 MCP / Skill 资源绑定运行时。
- 不在本变更中引入新的秘密管理服务或将明文凭据写入 spec。
- 不改变现有 Agent 的所有权、发布版本和会话协议。

## Decisions

### 1. 扩展用户工具目录语义，不复用管理员目录

为 `GET /api/v1/tools/` 增加 `keyword`、`page`、`page_size` 参数，按名称或描述进行大小写不敏感的部分匹配，响应包含 `items` 和 `total`。该查询返回未删除且 `enabled=1` 的 builtin / HTTP 工具，即使 `implementation_available=0` 也返回；响应保留 `enabled` 与 `implementation_available`，不暴露敏感配置。`enabled=0` 和已删除工具不进入候选列表。管理员目录仍用于管理全部未删除工具。

**理由：** 用户工具目录正是 Agent 绑定 UI 的候选来源；把不可用实现状态从候选范围过滤掉，会使用户无法理解已有绑定为何不能执行。区分目录可见与允许绑定能满足可发现性和有效性约束。

**替代方案：** 新建仅供 Agent 编辑的 `/tools/bindable` 端点。暂不采用，因为它与普通用户可见目录查询语义相同，会新增重复路由和服务接口。

### 2. 编辑态只保存 ID，spec 由后端生成配置快照

创建/更新 Agent 的现有 `tool_ids` 字段继续作为唯一绑定事实来源。Agent 服务在持久化后生成 spec 时，按 ID 批量查询工具记录，按 `tool_ids` 顺序构建快照，验证每个 ID 唯一、存在、未删除、启用且实现可用。缺失 ID、重复 ID 或不可执行的绑定应以稳定冲突错误拒绝写入可运行的 spec，并让 Agent 更新失败而不产生半成品状态。

**理由：** 前端不应掌握工具运行配置，也不应把可被篡改的配置提交给 Agent API。服务端从目录记录生成快照，能保持 ID 记录和执行配置的一致性。

**替代方案：** 前端提交完整工具定义，后端直接落入 spec。拒绝，因为这会允许客户端伪造 URL、参数 schema 或实现类型，并复制敏感配置。

### 3. 统一 draft 与 published 工具快照构建

抽取一个后端工具快照构建路径，供 Agent 创建、更新、复制、发布和启动重建使用。每项快照包含 `tool_id`、`tool_type`、`version`、`name`、`description`、`input_schema`、`parameters` 与运行所需的 `config` 字段。builtin 保留稳定 ID 供注册表查找；HTTP 保留已校验的 URL、method、参数映射、headers（经过既有安全过滤）、response mode 和 timeout。草稿 spec 从当前 Agent 的 `tool_ids` 生成；published spec 从 immutable snapshot 中固化的工具快照生成，不因目录后续变更而漂移。

**理由：** `AgentAssembler._create_tools()` 已消费上述快照形状；统一构造避免草稿与发布执行不一致，并保留发布不可变语义。

**替代方案：** 在 `AgentSpecStorage` 内部直接访问数据库。拒绝，因为 storage 是文件持久化组件，不应越过应用服务访问工具仓储。

### 4. Agent 保存与 spec 文件写入需要一致性处理

Agent 数据库记录与 spec 文件目前由同一应用服务协调但不是单一事务资源。实现时应先构建并校验全部快照，再保存 Agent 记录并写出对应 spec；如果 spec 写入失败，操作应失败并确保数据库状态不会被误报为成功。优先利用请求 UnitOfWork 与写入前验证；如文件写入发生在数据库事务提交前，确保异常会回滚 DB。禁止在校验失败时覆盖已有 spec。

**理由：** 用户期望保存后的 ID 记录与 draft spec 同步，且错误时不能留下虚假的成功状态。

### 5. 搜索列表采用服务端查询，绑定状态由 Agent `tool_ids` 派生

前端通过 `toolService` 远程请求目录；搜索关键字变化时请求新结果，空关键字代表默认目录查询。每条记录的 checkbox 状态由本地 `values.tool_ids` 决定，切换只更新本地数组，点击 Agent 保存时统一提交。实现不可用的条目呈现状态并禁用“未绑定”项的勾选；若该项已绑定则保持勾选状态可操作以便解除绑定。列表容器独立滚动，分页或触底加载按响应 total 实现。

**理由：** 延续编辑器 dirty/save 模型，避免每次 checkbox 操作立即写 API；服务端搜索适合增长的目录。

### 6. 秘密信息不进入明文快照

工具快照不得包含 API key 或认证明文。沿用工具管理的安全配置转换，只保留安全引用标识；如果现有 HTTP 运行时路径无法通过引用解析完成实例化，则该认证能力不在本次暗中放宽，而应作为明确后续能力处理。所有新测试需断言敏感 header/auth 值不会出现在 spec 文件或错误信息中。

## Risks / Trade-offs

- [搜索接口改为分页 envelope 可能影响已有工具目录消费者] → 保持响应 `items` 字段并增加 `total`，更新所有使用方与服务测试；默认参数确保旧请求仍然有效。
- [Agent 配置引用的工具可能在保存后被管理员禁用] → 保存和发布均校验；下一次编辑显示缺失/不可用状态并允许移除，执行时仍使用 published immutable snapshot。
- [spec 文件与数据库不能由一个事务原子提交] → 先完成全部查询和校验，再写 spec；失败时通过 UnitOfWork 回滚记录，确保不吞写入异常，并为文件写入失败增加测试。
- [目录响应需包含不可用工具但不能泄露配置] → 响应只返回展示和状态字段，使用公开的安全响应 schema，不复用管理员配置详情。
- [大目录分页加载会让已绑定项不在当前搜索页] → 已绑定 ID 状态保存在 Agent 值中；UI 将已选计数和绑定摘要独立于当前搜索结果，并为不可用已绑定项提供可见的解除入口。

## Migration Plan

1. 先实现并测试工具目录查询的参数和兼容响应，不改 Agent 持久化格式。
2. 实现统一工具快照构建，将当前 Agent `tool_ids` 应用于 draft 与 published spec。
3. 更新执行装配测试，验证生成的 builtin / HTTP 工具快照可被现有 assembler 实例化。
4. 接入前端搜索列表和 checkbox，并补齐交互/API 测试。
5. 执行后端导入检查、非集成测试及前端类型/测试/构建验证。

本变更无数据库 schema migration。回滚时可恢复旧前端调用方式；新增 spec 的 `tools` 是现有 loader 和 assembler 已支持的数组结构，旧运行时可继续读取无工具的空数组 spec。

## Open Questions

- 无待产品决策项。认证秘密引用解析不扩展为本次功能；当前配置若无法安全运行，应明确报告而不是把明文凭据写入 spec。
