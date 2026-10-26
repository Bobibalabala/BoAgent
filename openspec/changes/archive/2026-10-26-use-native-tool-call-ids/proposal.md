## Why

目前 Agent 调试流从 `astream_events` 获取 `on_tool_start` 时无法稳定取得模型产生的 `tool_call_id`，结果依赖 `run_id` 映射及工具名/事件顺序回退。遇到并行或同名工具调用时，这些关联不可靠，导致一个工具调用出现多张卡片或错误的加载状态。

## What Changes

- 使用 LangGraph 原生 `messages` 与 `tools` stream channels 传递模型工具调用和工具执行生命周期。
- 从模型工具调用 chunks 获取真实 `tool_call_id`，并从 `tool-started`、`tool-finished`、`tool-error` payload 继续使用同一 ID。
- 移除基于 `run_id` 充当 `tool_call_id`、工具名称、调用顺序或唯一 pending 卡片的推测式关联；ID 缺失时不错误关联到另一张卡片。
- 增加一个调用、多个不同工具调用、并发同名调用的 runtime、SSE 与前端 reducer 回归测试。

## Capabilities

### New Capabilities

### Modified Capabilities

- `agent-turn-api`: 要求工具 delta、开始和结果按同一真实 `tool_call_id` 关联；禁止使用工具运行 `run_id` 替代调用 ID 或通过名称/顺序猜测，并保持并发调用独立。
- `agent-editor-debug-workspace`: 保证工具卡片按调用 ID 更新，同一调用只有一张卡片；缺失 ID 时不串联其他调用。

## Impact

影响 AICore `FrameworkAgentRuntime`、execution SSE router、调试面板 reducer 与相关 runtime/SSE/前端测试。复用已安装 LangGraph 的 `astream(..., stream_mode=('messages', 'tools'), version='v2')` 原生通道，不新增依赖、endpoint 或持久化结构。