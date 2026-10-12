# published-agent-invoke-h5 Specification

## Purpose
TBD

## Requirements

### Requirement: Agent 列表提供正式调用入口

Agent 卡片和列表 SHALL 为每个 Agent 提供可识别的“调用”操作。调用操作 MUST 打开调用方式选择界面，而不是直接执行 draft 调试或改变 Agent 配置。

#### Scenario: 用户从卡片打开调用方式
- **WHEN** 已登录用户在 Agent 卡片上点击“调用”
- **THEN** 系统打开调用方式界面，并显示 H5 对话和 API 调用两个选项

#### Scenario: 用户从列表打开调用方式
- **WHEN** 已登录用户在 Agent 列表行上点击“调用”
- **THEN** 系统打开与卡片视图一致的调用方式界面

#### Scenario: 调用操作不改变 Agent 配置
- **WHEN** 用户打开或关闭调用方式界面
- **THEN** 系统不得修改 Agent 草稿、启用状态、发布版本或资源配置

### Requirement: 调用方式界面提供 H5 和 API 选项

调用方式界面 SHALL 展示当前 Agent 的 H5 对话和 API 调用选项。界面 MUST 标识正式调用使用已发布版本，并在 Agent 未启用或未发布时给出不可用或发布引导信息，不得绕过后端资格校验。

#### Scenario: 已发布且启用的 Agent 展示可用选项
- **WHEN** 当前 Agent 已启用且存在已发布版本
- **THEN** H5 对话选项和 API 调用选项均可被选择

#### Scenario: 未发布或已禁用的 Agent 展示限制
- **WHEN** 当前 Agent 未发布或已禁用
- **THEN** 调用方式界面明确说明正式调用不可用，并提供适合的下一步提示；系统不得伪造成功调用

#### Scenario: 关闭调用方式界面
- **WHEN** 用户点击关闭或取消
- **THEN** 调用方式界面关闭且用户仍停留在 Agent 列表页面

### Requirement: H5 对话在新浏览器页签打开

系统 SHALL 在用户主动选择 H5 对话时，在新浏览器页签打开 `/chat/:agentId`。新页面 MUST 使用现有登录态并显示独立的移动优先对话界面，不得显示 Agent 管理页面的侧边栏和顶部管理导航。

#### Scenario: 用户打开 H5 对话
- **WHEN** 已登录用户在调用方式界面点击 H5 对话
- **THEN** 系统在新浏览器页签打开当前 Agent 对应的 `/chat/:agentId` 页面

#### Scenario: H5 页面通过登录守卫
- **WHEN** 未登录用户直接访问 `/chat/:agentId`
- **THEN** 系统使用现有登录守卫跳转到登录页面，并在登录成功后遵循现有返回路径语义

#### Scenario: H5 页面加载已发布 Agent
- **WHEN** 已登录用户打开 `/chat/:agentId`
- **THEN** 页面显示 Agent 的可用基本信息和对话区域，并准备调用已发布版本接口

### Requirement: H5 对话调用已发布流式接口

H5 对话 SHALL 使用 `POST /api/v1/agents/{agent_id}/turn/stream`，携带当前登录用户的 Bearer Token 和用户消息。客户端 MUST 消费 SSE `turn.chunk` 事件并将消息增量渲染为最终回复。

#### Scenario: 发送首条消息
- **WHEN** 用户在 H5 输入非空消息并发送
- **THEN** 客户端向当前 Agent 的 `turn/stream` 发送消息，并在收到 `message.delta` 时逐步显示回复

#### Scenario: 复用页面内临时会话
- **WHEN** 首次请求返回 `session_id` 且用户继续发送消息
- **THEN** 客户端在后续请求中携带同一 `session_id`

#### Scenario: 正式接口只使用 published 版本
- **WHEN** H5 发起正式对话请求
- **THEN** 请求使用 `version: 'published'` 或依赖接口默认 published 语义，且不得请求 draft 版本

#### Scenario: 空消息不可发送
- **WHEN** 输入框为空或仅包含空白字符
- **THEN** 发送操作不发起网络请求，并保持输入提示

#### Scenario: 流式回复完成
- **WHEN** 客户端收到 `message.completed` 和 `run.completed`
- **THEN** 当前消息标记为完成，保留累计的增量文本，并恢复输入操作

#### Scenario: 用户停止读取当前回复
- **WHEN** 用户在流式回复期间点击停止
- **THEN** 客户端中止当前读取、将 UI 标记为已停止并允许开始下一条消息，不得报告服务端执行已被取消

### Requirement: H5 对话显示可理解的状态和错误

H5 页面 SHALL 区分加载、发送、流式生成、完成、停止和失败状态，并为登录失效、Agent 不可用、网络失败和服务端 `run.failed` 提供用户可理解的提示。

#### Scenario: Agent 无权访问
- **WHEN** 后端返回未授权、禁止或资源不可见错误
- **THEN** 页面显示访问失败提示，并不得显示 Agent 私有配置

#### Scenario: Agent 未启用或未发布
- **WHEN** `turn/stream` 返回对应资格错误
- **THEN** 页面显示 Agent 当前不可调用的原因，并保留重试或返回入口

#### Scenario: SSE 返回执行失败
- **WHEN** 客户端收到 `run.failed`
- **THEN** 页面显示安全的失败提示，不展示内部堆栈、供应商密钥或敏感配置，并允许用户重试

#### Scenario: 网络连接失败
- **WHEN** 建立流式请求失败或连接中断且未收到完成事件
- **THEN** 页面显示连接失败状态，并允许用户重新发送或重试

### Requirement: API 调用方式展示安全的 cURL 模板

API 调用选项 SHALL 展示已发布 `turn/stream` 的方法、相对请求地址、认证方式、JSON 请求体、SSE 响应说明和可复制的 cURL 模板。模板 MUST 使用 `<ACCESS_TOKEN>` 占位符，不得默认暴露或写入真实 JWT。

#### Scenario: 查看 API 调用示例
- **WHEN** 用户在调用方式界面选择 API 调用
- **THEN** 系统显示当前 Agent ID 对应的 `POST /api/v1/agents/{agent_id}/turn/stream` 请求示例和 `Accept: text/event-stream` 说明

#### Scenario: 复制 cURL 模板
- **WHEN** 用户点击复制 cURL
- **THEN** 系统将包含当前 Agent ID 和 `<ACCESS_TOKEN>` 占位符的模板复制到剪贴板，并显示复制成功反馈

#### Scenario: API 示例不包含真实 Token
- **WHEN** 用户打开或复制 API 调用示例
- **THEN** 示例中不包含当前登录用户的完整 Bearer Token，也不通过 URL 传递 Token

### Requirement: 正式调用保持现有鉴权和发布边界

系统 SHALL 复用现有 JWT Bearer 鉴权和后端 Agent 所有权校验。该能力 MUST NOT 新增匿名访问、分享凭证或 API Key，也不得通过前端绕过 Agent 启用和发布状态校验。

#### Scenario: 已登录有权限用户调用自己的已发布 Agent
- **WHEN** 用户持有有效登录态且 Agent 已启用并已发布
- **THEN** 正式 H5 和 API 调用请求按现有权限规则执行

#### Scenario: 未登录用户调用正式接口
- **WHEN** 请求缺少有效 Bearer Token
- **THEN** 后端按现有鉴权规则拒绝请求，前端显示登录或访问失败提示

#### Scenario: 用户尝试调用无权 Agent
- **WHEN** 当前用户不是 Agent 所有者且不是允许的管理员
- **THEN** 后端拒绝请求，前端不得将该 Agent 的配置内容暴露给用户

### Requirement: 页面生命周期内使用临时会话

H5 对话 SHALL 只在当前页面生命周期内维护 `session_id`。系统 MUST NOT 声称支持刷新后历史恢复，且本次能力不得新增会话、消息或运行记录持久化。

#### Scenario: 页面内连续对话
- **WHEN** 用户在同一 H5 页面连续发送多条消息
- **THEN** 页面复用当前临时 `session_id` 并保持前端消息列表

#### Scenario: 刷新 H5 页面
- **WHEN** 用户刷新或重新打开 H5 页面
- **THEN** 页面创建新的临时对话状态，不保证恢复之前的消息历史

#### Scenario: 关闭 H5 页签
- **WHEN** 用户关闭 H5 页签
- **THEN** 页面临时消息和会话状态结束，不要求服务端提供历史恢复
