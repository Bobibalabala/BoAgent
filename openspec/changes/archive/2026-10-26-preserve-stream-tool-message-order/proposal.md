## Why

多工具执行时，工具结果可能无法关联到发起调用的记录，导致已完成的工具仍显示加载状态。调试面板也把一轮内的工具调用集中放到 assistant 文本之前，丢失了流事件的先后关系，无法阅读“说明、工具调用、后续说明、下一工具调用”的真实执行过程。

## What Changes

- 为运行时工具调用建立稳定的调用 ID 关联，使工具开始、参数完成和结果事件更新同一调用；结果到达后立即结束对应加载状态，并保留成功或失败状态。
- 调整调试消息聚合与呈现，按实际 SSE 事件顺序保留 assistant 文本片段和工具调用的位置，不再把同一轮工具调用堆叠在统一位置。
- 明确不推断模型未生成的说明文字；同一批次产生的多个工具调用只按实际事件次序呈现。
- 增加覆盖多工具调用、结果关联、加载状态结束及文本/工具交错顺序的测试。

## Capabilities

### New Capabilities

### Modified Capabilities
- `agent-turn-api`: 规范工具调用开始、完成和结果事件的关联字段及可依赖的事件顺序。
- `agent-editor-debug-workspace`: 规范调试消息按 SSE 到达顺序交错呈现 assistant 文本片段与工具调用，并在收到结果时更新调用状态。

## Impact

- 后端：`backend/boagent/core/aicore/agent/runtime.py`、`backend/boagent/modules/execution/presentation/router.py` 及对应运行时和 SSE 测试。
- 前端：`frontend/apps/web/src/features/agents/useDebugSession.ts`、`debug-types.ts`、`components/DebugPanel.tsx` 及对应 reducer 和组件测试。
- SSE 事件格式在既有工具事件上补充/规范关联信息；不新增 endpoint，不改变请求体和持久化结构。
