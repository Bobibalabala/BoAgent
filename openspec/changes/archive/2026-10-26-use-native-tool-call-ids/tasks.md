## 1. Runtime Native Stream Adapter

- [x] 1.1 Add sync/async normalization for LangGraph v2 `messages` and `tools` stream parts while preserving assistant model run IDs.
- [x] 1.2 Preserve original model `tool_call_id` across argument chunks by model message ID and call index; never substitute tool `run_id`.
- [x] 1.3 Normalize native `tool-started`, `tool-finished`, and `tool-error` payloads using their explicit `tool_call_id`; ignore identity-less lifecycle events.
- [x] 1.4 Keep a narrowly scoped `astream_events` compatibility path for non-native runtimes that forwards explicit IDs only and has no heuristic correlation.

## 2. SSE and Frontend Correlation

- [x] 2.1 Simplify the execution router to serialize runtime tool-call IDs without matching by tool name, event order, or pending-call uniqueness.
- [x] 2.2 Update the debug reducer to create/update tool cards only by exact `tool_call_id` and keep IDs stable through start/result events.
- [x] 2.3 Ensure identity-less lifecycle events cannot create synthetic cards or complete an existing call.

## 3. Regression Tests and Verification

- [x] 3.1 Test one native tool call where streamed chunks omit the ID after the initial fragment and assert every lifecycle event has the same original ID.
- [x] 3.2 Test two distinct tools and concurrent same-name calls finishing out of order; assert exact ID preservation.
- [x] 3.3 Test missing-ID native events do not fabricate IDs or mutate another pending call in runtime, SSE, and reducer layers.
- [x] 3.4 Run targeted backend runtime/SSE tests, frontend reducer/component tests and TypeScript checks, plus backend import check.
