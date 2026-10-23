## Context

当前发布链路横跨 Agent 编辑器前端、Agent 发布 API、应用服务和 `boagent_agent_published` 持久化模型。前端 `VersionPanel` 已能加载版本历史并调用发布接口，但发布按钮没有根据编辑态 `status` 限制，发布接口也没有发布备注。后端现有发布记录是不可变版本快照，Agent 更新或回滚后会回到 `draft`，同时保留旧的 `published_version`。

本变更必须保持现有版本快照、物化 published spec、权限校验和回滚语义不变，并使新字段兼容已有发布记录。项目当前没有独立迁移框架假设，因此数据库变更需要遵循仓库现有 schema 初始化/升级方式，并为历史行提供空备注默认值。

## Goals / Non-Goals

**Goals:**

- 以当前 Agent 的 `status` 作为发布资格：只有 `draft` 可以发布；前后端均执行该约束。
- 将发布操作变为可确认的交互，提交可选、最多 500 字的发布备注。
- 将备注写入不可变发布记录，并从发布 API、版本列表和版本详情返回。
- 在前端版本历史中展示备注，并覆盖成功、校验失败、非草稿和加载等关键路径测试。
- 同步 API、表结构和能力规格文档。

**Non-Goals:**

- 不改变 `published_version` 的指针语义、线上运行资格或 debug/stream 行为。
- 不修改 Agent 自身的 `description` 字段，也不把发布备注写入 Agent 编辑记录或 snapshot 配置中。
- 不增加发布记录编辑、删除、搜索、筛选或批量发布能力。
- 不改变归档、启用/禁用、回滚和版本号递增规则。

## Decisions

### 1. 在发布记录上使用独立的 `release_note` 字段

发布备注属于一次发布，而 Agent `description` 属于 Agent 长期编辑信息，因此在 `boagent_agent_published` 增加可空 `release_note` 字段，并在请求、响应和前端类型中统一使用 `release_note`。历史行读取为 `null`，避免将旧版本误显示为有备注。

备选方案是复用已有 `description` 字段，但会产生语义混淆并使版本历史与 Agent 描述耦合，因而不采用。

### 2. 前端保留发布入口但按状态禁用，并通过确认对话框提交

`VersionPanel` 接收完整的 Agent 状态。`draft` 状态显示可用的“发布新版本”按钮；`published` 和 `archived` 状态保留按钮但禁用，并提供可访问的状态说明。点击可用按钮只打开对话框，不立即调用 API；确认按钮提交备注，取消则不产生请求。

备选方案是隐藏非草稿按钮或仅依赖前端判断。隐藏会降低状态可见性，单独依赖前端又可被直接 HTTP 调用绕过，因此采用“禁用展示 + 后端校验”。

### 3. 后端在服务层执行状态校验

发布路由新增严格请求模型，允许 `release_note` 为 `null` 或空白；服务层对值做 trim，空白归一化为 `null`，超过 500 字由 schema 拒绝。服务层在生成快照和创建发布记录前校验 `agent.status == 'draft'`，否则返回稳定的冲突错误，不创建新发布记录、不改当前指针和 published spec。

状态校验放在服务层而不是仅放路由层，以覆盖所有调用入口并保持领域规则集中。路由仍负责请求解析与响应封装。

### 4. 备注不进入运行时 snapshot

`release_note` 仅作为发布记录元数据保存，不复制到 Agent 配置 snapshot，也不写入 draft/published runtime spec。这样不会影响运行时 schema，并保持配置快照只表示可执行 Agent 配置。版本列表/详情响应直接从发布记录返回备注。

### 5. 兼容既有客户端和历史记录

发布请求体从空对象扩展为可选 JSON 字段；缺少 `release_note` 等价于 `null`，因此旧客户端仍可发布 draft Agent。数据库已有记录的备注按 `NULL` 处理。响应新增字段不删除现有字段。前端新 UI 默认提交 `null` 或规范化后的文本。

## Risks / Trade-offs

- [旧数据库未添加字段] → 按仓库现有数据库初始化/升级机制增加 nullable 列，并在测试中验证空备注历史记录可读取；部署前运行 schema 检查。
- [用户绕过前端调用发布接口] → 服务层拒绝非 `draft` 状态，并测试 published/archived 两种状态均不创建记录。
- [按钮禁用原因不清晰] → 使用可访问描述/辅助文本明确“只有草稿状态可发布”，同时保留查看版本入口。
- [备注与 Agent 描述混淆] → API、ORM、文档和 UI 均使用 `release_note` 命名，不复用 `description`。
- [发布失败留下部分记录] → 沿用现有发布物化和指针更新顺序；状态校验发生在创建记录前，备注字段不改变现有失败时旧指针保持有效的保证。

## Migration Plan

1. 增加 `boagent_agent_published.release_note` 可空字段，并更新 ORM、schema、服务和文档。
2. 部署后端兼容版本：旧请求不带备注仍可发布 draft，旧记录返回 `null`。
3. 部署前端：按 Agent 状态启用发布入口，使用确认对话框提交备注并显示历史备注。
4. 回滚时先回滚前端（恢复空对象发布调用），再回滚后端代码；新增 nullable 列可保留，不影响旧代码读取。

## Open Questions

- 当前方案将发布备注定义为可选字段；如产品要求必须填写，需要在前端和 schema 增加非空/非空白校验。
