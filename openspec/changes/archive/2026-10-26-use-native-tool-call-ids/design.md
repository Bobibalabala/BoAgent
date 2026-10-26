## Context

The current adapter consumes `astream_events(version='v2')`. Although `AIMessageChunk.tool_call_chunks` exposes the model tool-call ID, LangChain's externally emitted `on_tool_start` event omits `tool_call_id`; `on_tool_end` only recovers it when the result is a `ToolMessage`. The adapter consequently correlates through tool `run_id`, and the SSE router has added name/order fallbacks. Those are not the model's call identity and are unsafe for parallel or same-name calls.

The installed LangGraph version exposes native `astream(..., stream_mode=('messages', 'tools'), version='v2')`. The `messages` channel yields `(AIMessageChunk, metadata)`; the `tools` channel emits `tool-started`, `tool-finished`, and `tool-error` payloads with the original `tool_call_id`.

## Goals / Non-Goals

**Goals:**

- Use the model's real `tool_call_id` from streamed tool-call chunks as the only identity for a tool invocation.
- Forward LangGraph native tool lifecycle events with that same ID through runtime and SSE.
- Keep concurrent and same-name tool calls distinct without name/order/run-id inference.
- Preserve ordered assistant text segments, loading tool cards, and in-place result updates.
- Preserve existing `AgentRuntime` and `RuntimeEvent` abstraction for consumers.

**Non-Goals:**

- Change Agent scheduling, parallelism, persistence, or public turn endpoint shapes.
- Treat LangGraph tool execution `run_id` as a public tool-call identity.
- Create a synthetic tool-call identity when the native stream does not provide one.

## Decisions

### Consume native `messages` and `tools` stream modes

For framework graph implementations that expose `astream`/`stream`, consume native stream modes `('messages', 'tools')` with v2 parts. The messages part carries the model chunk and metadata; the tools part carries a lifecycle payload whose `tool_call_id` is explicitly attached by LangGraph's `StreamToolCallHandler`. Keep `astream_events` only as a compatibility path for non-graph runnables that do not support native stream modes; compatibility events may forward an explicit call ID but MUST NOT map `run_id` into `tool_call_id`.

Alternative: keep `astream_events` and infer the tool identity from the child run's parent metadata. Rejected because metadata is not a stable public contract and the current emitted `on_tool_start` payload omits the ID.

### Preserve chunk identity by model run and tool-call index

Each messages part's metadata `run_id` identifies its assistant model run and remains `message_id`. For tool chunks, retain the explicit provider call ID. When a provider only supplies the ID on the first chunk, track the mapping `(message_id, index) -> tool_call_id` for subsequent argument fragments; if the first chunk has no ID, forward its index/name/arguments but do not fabricate an ID. The runtime may keep the fragment in the internal event stream, but the router/frontend must not invent a different invocation identity.

### Normalize tools channel events directly

Map `tool-started` to `tool.call.started` and `tool-finished` / `tool-error` to `tool.message`, preserving the `tool_call_id` and name/input/output/status. Events without `tool_call_id` are ignored for invocation lifecycle presentation. No matching by tool name, arrival order, or tool run ID is allowed.

### Keep router and reducer ID-only

The SSE router serializes the normalized runtime ID without a second correlation table. The frontend creates the pending card from an identified `tool.call.delta`; start/completion/result update that record by exact ID. Missing IDs do not create synthetic cards or complete another pending call.

### Keep model text suppression semantics

When a model chunk contains tool-call deltas, the router emits tool delta events and does not also render that model decision content as an assistant answer. Empty model runs do not get visible assistant completions.

## Risks / Trade-offs

- [Some graph wrappers do not implement native `stream_mode`] → use an explicit compatibility path only when the capability exists; it forwards explicit IDs only and never guesses.
- [Some providers omit call ID on later argument chunks] → retain the first explicit ID by `(message_id, index)`; missing initial ID remains uncorrelated rather than creating a false ID.
- [LangGraph native tool events may be suppressed for nested subgraphs] → enable subgraph streaming where needed and test the current ReAct and Planning graph constructors before rollout.
- [Existing tests/fakes model `astream_events` only] → update fakes to exercise native v2 stream parts and retain a focused fallback test.

## Migration Plan

1. Update `FrameworkAgentRuntime` sync/async streaming adapters to normalize native message/tools parts and preserve explicit IDs.
2. Remove run-id-to-call-id mapping and heuristic correlation in runtime/router/frontend.
3. Update tests for a single tool, distinct tools, same-name concurrent tools, and missing-ID events.
4. Run targeted frontend/backend tests and import checks. No database migration or client endpoint migration is required.
5. Rollback by restoring the prior adapter/router/reducer behavior; no persisted data format changes.

## Open Questions

- Confirm whether both React and Planning agent wrappers expose native `astream` with v2 multi-mode parts; adapt only the unsupported wrapper if not.
- Confirm whether nested Planning subagent tool events should be included in the top-level debug stream or remain scoped to their subgraph.
