## Why

当前 Debug 工作区已经能够聚合并折叠展示 reasoning，但正式对话页面会丢弃并隐藏 reasoning，导致同一个 Agent 在调试和正式使用时的反馈能力不一致。需要统一两条对话链路的 thinking 展示边界，让用户在模型开启 thinking 时能够看到 provider 返回的可展示摘要，同时避免暴露私有原始推理或改变正式会话历史结构。

## What Changes

- 为正式对话补充可展示 reasoning 的 SSE 增量转发，包含只有 reasoning、暂时没有普通回答文本的流式片段。
- 统一正式对话和 Debug 的 reasoning 展示行为：单独显示在最终回答之前，默认折叠，提供可访问的展开/收起控制。
- 两条链路仅展示 provider 标记为可展示的 reasoning 内容，不展示或拼接私有原始推理内容。
- 保持 reasoning 与 assistant 文本分离，继续使用现有 Markdown 安全渲染能力。
- 不将 reasoning 写入正式 Session/Turn 的历史 answer，也不在刷新或恢复历史时重建 thinking 内容。
- 为后端 SSE 路由、前端消息聚合、正式对话 UI 和 Debug UI 增加覆盖 reasoning-only、交错输出、无 reasoning 等场景的测试。

## Capabilities

### New Capabilities
- `conversation-thinking-display`: 正式对话与 Debug 对 reasoning 内容的统一筛选、流式聚合和折叠展示行为。

### Modified Capabilities
- `agent-turn-api`: 修改 AI 消息 SSE 事件的 reasoning 可见性要求，明确正式流与 Debug 流均可转发允许展示的 reasoning 增量，并保持私有 reasoning 默认不可见。

## Impact

- 后端：`backend/boagent/modules/execution/presentation/router.py` 及其 SSE 测试，可能涉及允许展示 reasoning 的事件过滤逻辑。
- 前端：`frontend/apps/web/src/features/agents/useDebugSession.ts`、`usePublishedSession.ts`、`pages/chat.tsx`、Debug 展示组件及相关测试。
- 会话持久化：保持现有 `answer` JSON 和历史恢复协议不变，不新增数据库字段或迁移。
- API：沿用现有 `message.delta.reasoning_delta` 字段，不新增 endpoint；仅明确并修正已有 SSE 行为。
