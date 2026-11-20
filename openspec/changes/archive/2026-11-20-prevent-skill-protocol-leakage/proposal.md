## Why

当前 Agent 的 Skill 提示只约定了入口路径，但没有明确禁止其它运行环境常见的 `skills://`、`skills__list` 等协议。模型误用这些协议后，资源错误会被当作普通 assistant 文本通过 SSE 返回，向用户暴露内部 URI、工具名和资源错误。需要统一 Skill 访问契约，并在输出边界提供安全兜底。

## What Changes

- 强化 Agent execution context 中的 Skill 使用约束，明确仅允许使用当前 Agent 已提供的 workspace 文件工具访问 `/skills/<skill_id>/SKILL.md` 及其引用文件。
- 明确禁止生成或调用 `skills://` URI、`skills__list`、`tools.skills__list` 及其它未注册的外部 Skill 工具协议。
- 在 assistant SSE 输出边界识别 Skill 资源未找到、非法 Skill URI 和相关内部工具错误，详细原因写入后端日志，用户只收到稳定的友好提示或正常回答。
- 保留正常用户文本和正常 Skill 内容，不对所有包含 `skills://` 的文本做无条件删除。
- 增加提示词、错误归一化和 SSE 行为的回归测试。

## Capabilities

### New Capabilities
- `skill-protocol-safety`: 约束 Agent 使用项目内 Skill 协议，并防止 Skill 内部错误泄漏到用户可见 assistant 输出。

### Modified Capabilities
- `agent-execution`: 修改 Skill 上下文协议和流式 assistant 输出的错误处理要求。

## Impact

- 影响 `backend/boagent/modules/execution/application/context.py` 的 Skill 系统提示构建。
- 影响 `backend/boagent/modules/execution/presentation/router.py` 的 RuntimeEvent 到 SSE 转换。
- 可能涉及执行领域的错误类型、日志和测试；不新增外部依赖，不改变现有 Skill 物化路径、权限边界或 `/skills/<skill_id>/SKILL.md` 路径格式。
- 前端 API 结构保持不变，仅接收更干净的 assistant SSE 内容。
