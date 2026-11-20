## Context

当前 Skill 运行时由 `ContextManager` 向 Agent 注入 `/skills/<skill_id>/SKILL.md`，并由受限 workspace 文件工具提供读取能力。代码库没有 `skills://`、`skills__list` 或 `tools.skills__list` 协议，但模型可能从其它运行环境带入这套协议。当前 assistant SSE 转换会把模型产生的 `Resource not found` 等内部资源错误按普通文本转发。

该变更同时涉及执行上下文和 SSE 输出边界，属于安全与跨层行为变更。必须保留现有 Skill 绑定、物化、路径隔离和只读权限，不新增第二套 Skill 访问协议。

## Goals / Non-Goals

**Goals:**

- 明确模型只能使用当前 Agent 提供的 workspace 文件工具和 `/skills/<skill_id>/SKILL.md` 路径。
- 明确禁止外部 `skills://` URI、`skills__list`、`tools.skills__list` 以及未注册 Skill 工具。
- 在 SSE 输出边界识别内部 Skill 资源错误，详细上下文进入后端日志，用户获得稳定且不泄漏内部协议的提示。
- 保留正常 assistant 内容、用户讨论中的普通文本和正常 Skill 文件内容。

**Non-Goals:**

- 不实现 `skills://` 或 `skills__list` 兼容层。
- 不改变 Skill 的数据库模型、S3 对象、物化目录、权限校验或 `/skills/<skill_id>/SKILL.md` 路径格式。
- 不尝试判断所有模型幻觉内容，只处理可明确识别的内部 Skill 资源错误模式。
- 不改变前端 SSE 协议结构。

## Decisions

### 1. 使用现有 workspace 作为唯一 Skill 访问协议

在 Skill catalog 系统提示中增加显式协议约束：入口和引用文件必须通过当前 Agent 提供的 workspace 文件工具访问，入口路径只能是 `/skills/<skill_id>/SKILL.md`；禁止生成 `skills://` URI、调用 `skills__list` 或 `tools.skills__list`，也禁止猜测未出现在 catalog 中的 Skill ID。这样与现有物化目录和绑定权限保持一致。

备选方案是增加一个 Skill 专用工具或兼容外部 URI。该方案会引入重复能力，绕开当前 workspace 的绑定与只读边界，因此不采用。

### 2. 在 SSE 适配层设置可见性边界

在 RuntimeEvent 转换为 SSE 的路径中维护当前 assistant message 的增量文本，并对可识别的内部 Skill 资源错误进行归一化。错误判定应至少覆盖 `Resource not found` 与 `skills://`/`skills__list` 组合，避免仅因用户正常提及 `skills://` 就误删内容。

检测到错误时：记录原始内容、turn/session 标识和 message 标识的结构化错误日志；不向客户端发送原始 URI、内部工具名或 traceback；如果同一消息还有正常内容，则仅发送清理后的正常部分，否则发送稳定的用户提示，例如“当前 Skill 暂时不可用，请稍后重试”。

备选方案是只在前端过滤字符串。该方案无法保护其它客户端，也会让内部错误继续进入持久化答案，因此不采用。仅在后端日志层处理而继续转发原文也不满足泄漏防护要求。

### 3. 保持事件协议不变

继续使用现有 `message.delta`、`message.completed` 和 `turn.failed` 事件结构。清理发生在生成 SSE payload 之前，客户端无需知道内部错误分类，也不需要改动前端状态机。

### 4. 对内部错误使用窄匹配而不是通用敏感词过滤

过滤器只在同一文本片段同时表现为 Skill 资源错误时触发，例如包含资源未找到提示并包含 `skills://` 或 Skill 工具调用痕迹。普通回答中的“Skill”“resource”或用户提供的 URI 不单独触发过滤。无法可靠识别的内容保持原样，避免破坏合法回答。

## Risks / Trade-offs

- [模型仍可能使用其它未知协议] → 系统提示明确禁止已知外部协议；输出边界只承诺拦截可识别的 Skill 资源错误，不承担通用模型内容审查。
- [误删用户正常讨论的错误文本] → 使用组合模式窄匹配，并覆盖普通文本保留测试。
- [错误被隐藏后用户缺少技术细节] → 后端记录结构化原始错误，用户提示只提供可操作的重试建议。
- [流式输出已发送部分错误文本后才识别] → 在发送每个 delta 前进行检测，并对 completion 使用同一归一化逻辑；必要时只从检测到错误的片段起停止发送，避免错误继续泄漏。
- [Skill 资源错误与正常模型回答混合] → 保留可识别的正常内容并以稳定提示替换错误部分，同时确保最终持久化答案不包含原始内部错误。
