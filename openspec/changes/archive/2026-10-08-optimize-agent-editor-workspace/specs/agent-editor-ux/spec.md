## ADDED Requirements

### Requirement: Agent editor SHALL provide a compact independently scrolling configuration workspace
桌面端 Agent 编辑器 SHALL 将配置导航、配置表单和调试面板组织为紧凑的并排工作区。配置导航 SHALL 固定在编辑器内部，配置表单 SHALL 独立垂直滚动，导航 SHALL NOT 随表单内容滚动。窄屏 SHALL 保留可操作的纵向布局。

#### Scenario: Desktop configuration navigation remains visible
- **WHEN** 用户在桌面宽度打开 Agent 编辑器并向下滚动配置表单
- **THEN** 配置导航仍保持在编辑器可见区域内，配置内容在自己的滚动容器中移动

#### Scenario: Desktop layout avoids excessive empty space
- **WHEN** 用户在桌面宽度打开 Agent 编辑器
- **THEN** 导航与配置表单使用紧凑列宽和间距，编辑区域靠近工作区左侧，且配置与调试区域之间没有不必要的大块空白

#### Scenario: Narrow editor remains usable
- **WHEN** 用户在窄屏设备打开 Agent 编辑器
- **THEN** 配置区域和调试区域纵向排列，表单字段、导航内容和调试 composer 不产生横向溢出或遮挡

### Requirement: Agent editor SHALL expose Thinking as an accessible switch
Thinking 启用控件 SHALL 使用共享 Switch 组件，并以受控方式读写 `model_config.thinking.enabled`。Thinking 关闭时，强度选择 SHALL 被禁用但 SHALL 保留用户此前选择的 effort 值。

#### Scenario: Enable Thinking with switch
- **WHEN** 用户激活未选中的“启用 Thinking”开关
- **THEN** 表单将 `model_config.thinking.enabled` 更新为 true，并将开关呈现为已开启状态

#### Scenario: Disable Thinking while effort is selected
- **WHEN** 用户关闭 Thinking 且此前选择了 Thinking 强度
- **THEN** `enabled` 更新为 false，强度选择控件不可操作，且此前 effort 值仍保留在表单状态中

#### Scenario: Switch supports keyboard and accessible naming
- **WHEN** 键盘用户聚焦 Thinking 开关并按下空格或回车
- **THEN** 开关状态发生切换，且控件具有可关联的可访问名称和可见焦点状态

### Requirement: New Agent editor SHALL provide a Chinese system prompt template without overwriting existing values
新建 Agent 表单 SHALL 使用中文通用系统提示词模板初始化 system prompt。加载已有 Agent 时，编辑器 SHALL 使用服务端返回的 prompt 值，包含 null 在内，且 SHALL NOT 自动替换为空值或旧值的 system prompt。

#### Scenario: New Agent receives the default template
- **WHEN** 用户打开 `/agents/new`
- **THEN** 系统提示词文本域包含非空的中文基础模板，且该模板可被用户编辑

#### Scenario: Existing Agent keeps server prompt
- **WHEN** 用户打开已有 Agent，且服务端返回自定义 system prompt
- **THEN** 文本域显示服务端内容，且不追加或覆盖中文基础模板

#### Scenario: Existing Agent with empty prompt remains empty
- **WHEN** 用户打开已有 Agent，且服务端 system prompt 为 null
- **THEN** 文本域保持为空，编辑器不将新建模板写入该 Agent

### Requirement: Debug workspace SHALL show a dynamic first-token waiting state
当调试运行已开始但尚未收到非空 assistant 正文或 reasoning 增量时，调试消息区域 SHALL 显示动态循环图标和可访问的等待文本。收到首个有效正文或 reasoning 增量后，等待状态 SHALL 消失。取消、失败或完成时 SHALL NOT 保留首 token 等待状态。

#### Scenario: Show waiting indicator before first output
- **WHEN** 用户发送调试消息且运行中尚未收到正文或 reasoning 内容
- **THEN** 消息区域显示带旋转动画的 loading 图标和“正在等待 Agent 响应”之类的可访问状态文本

#### Scenario: Hide waiting indicator after first delta
- **WHEN** 调试流收到非空 assistant 正文或 reasoning 增量
- **THEN** 首 token loading 状态不再显示，并呈现已收到的消息内容

#### Scenario: Stop waiting on terminal state
- **WHEN** 调试运行被取消、失败或完成且未产生正文
- **THEN** loading 状态消失，消息区域呈现对应的取消、失败或完成状态

### Requirement: Debug workspace SHALL place reasoning before its corresponding assistant output
调试消息聚合 SHALL 将属于某个 assistant message 的 reasoning 作为独立消息放在该 assistant 正式输出之前。后续 reasoning 增量 SHALL 更新同一 reasoning 消息，不得创建重复消息。

#### Scenario: Reasoning appears before assistant content
- **WHEN** 同一 message ID 先后收到 reasoning 和 assistant content 增量
- **THEN** 消息列表中 reasoning 位于对应 assistant 消息之前，assistant 正文仍保持独立消息

#### Scenario: Reasoning arriving before message start is correlated
- **WHEN** reasoning 增量在对应 `message.started` 事件之前到达
- **THEN** 客户端创建必要的 assistant 占位并将 reasoning 放在该占位之前，不丢失 reasoning 内容

#### Scenario: Multiple reasoning deltas are aggregated
- **WHEN** 同一 message ID 收到多个 reasoning 增量
- **THEN** 客户端将增量按到达顺序拼接到一个 reasoning 消息中，不产生多个 reasoning 卡片

### Requirement: Reasoning disclosure SHALL use directional icons and accessible state
思考过程 SHALL 默认折叠。折叠时 SHALL 使用 `ChevronRight`，展开时 SHALL 使用 `ChevronDown`；切换按钮 SHALL 暴露 `aria-expanded` 和唯一的 `aria-controls`，且展开内容可通过键盘操作访问。

#### Scenario: Reasoning is collapsed by default
- **WHEN** 用户首次看到一条 reasoning 消息
- **THEN** reasoning 正文不可见，按钮显示向右 Chevron 图标，且 `aria-expanded` 为 false

#### Scenario: Expand reasoning
- **WHEN** 用户激活 reasoning 折叠按钮
- **THEN** reasoning 正文可见，按钮显示向下 Chevron 图标，且 `aria-expanded` 为 true 并指向对应内容

#### Scenario: Collapse reasoning again
- **WHEN** 用户再次激活已展开的 reasoning 折叠按钮
- **THEN** reasoning 正文隐藏，`aria-expanded` 恢复为 false，且焦点仍保留在折叠按钮上

### Requirement: AI debug messages SHALL render safe Markdown and GFM
assistant 正式消息和 reasoning 消息 SHALL 支持常见 Markdown 与 GFM 语法，包括段落、标题、列表、链接、代码块和表格。渲染器 SHALL NOT 执行模型输出中的原始 HTML，且代码块和长内容 SHALL 在消息容器内可阅读而不造成页面横向溢出。

#### Scenario: Render structured assistant Markdown
- **WHEN** assistant 内容包含标题、列表、行内代码和代码围栏
- **THEN** 消息以对应的结构化 HTML 呈现，代码块保持可滚动或换行，且不再仅作为一段纯文本显示

#### Scenario: Render GFM table
- **WHEN** assistant 内容包含 GFM 表格
- **THEN** 消息呈现可读的表格结构，并适配浅色和深色主题

#### Scenario: Preserve safe links without raw HTML execution
- **WHEN** assistant 内容包含 Markdown 链接或原始 HTML 标签
- **THEN** 链接以可聚焦的安全链接呈现，原始 HTML 不被执行为页面 DOM

#### Scenario: Render incomplete streaming Markdown safely
- **WHEN** 流式 assistant 内容暂时包含未闭合的代码围栏或不完整 Markdown
- **THEN** 渲染不抛出异常、不破坏调试面板布局，并在后续增量到达后更新为完整内容
