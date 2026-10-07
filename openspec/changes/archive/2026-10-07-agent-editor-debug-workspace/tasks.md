## 1. Debug Protocol Foundation

- [x] 1.1 Add typed debug event envelope, message union, runtime state, and request/stream result types under the Agent feature.
- [x] 1.2 Implement POST SSE parser that handles arbitrary stream chunk boundaries, parses `data` envelopes, flushes trailing data, and exposes sanitized parser errors.
- [x] 1.3 Add Agent debug service using authenticated `fetch`, POST request bodies, response validation, `ReadableStream` consumption, and `AbortController` cancellation.

## 2. Debug Session State

- [x] 2.1 Implement `useDebugSession` with independent messages, input, running, error, usage, session, and run state.
- [x] 2.2 Omit `session_id` on the first request, store only server-issued session IDs, reuse them subsequently, and validate session/run identity consistency.
- [x] 2.3 Add reducer logic for human messages, assistant deltas, reasoning, usage, tool call/result correlation, and completed/failed/cancelled terminal states.
- [x] 2.4 Add cancel, clear, retry-ready, empty input, and concurrent-submit state transitions without modifying editor form state.

## 3. Debug Workspace UI

- [x] 3.1 Extract or add Agent editor workspace layout with independent configuration and debug panes while preserving existing save and navigation behavior.
- [x] 3.2 Build debug header and empty/disabled states, including the requirement to save a new Agent before debugging and the notice that unsaved edits are excluded.
- [x] 3.3 Build distinct human, assistant, reasoning, tool-call, tool-result, usage, status, error, and cancellation message renderers.
- [x] 3.4 Add fixed-bottom debug composer with submit, disabled, running, cancel, and validation states.
- [x] 3.5 Add desktop split and narrow viewport layouts with independent overflow containers and accessible labels/tooltips for controls.

## 4. Scroll and Stream Interaction

- [x] 4.1 Implement bottom-proximity detection and automatic follow behavior for new output.
- [x] 4.2 Pause viewport movement when the user scrolls upward, retain incoming messages, and show a jump-to-latest down-arrow control.
- [x] 4.3 Restore automatic following and clear unread output when the user clicks jump-to-latest or returns to the bottom threshold.
- [x] 4.4 Ensure stream completion, failure, cancellation, and unmount abort active requests and do not continue updating detached UI.

## 5. Integration and Tests

- [x] 5.1 Integrate the debug workspace into `AgentEditorPage`, unlock it after create returns `agent_id`, and keep editor/debug state independent.
- [x] 5.2 Add parser and service tests for POST body construction, auth, split chunks, malformed events, response failures, cancellation, and server-issued session reuse.
- [x] 5.3 Add hook/reducer/component tests for event aggregation, message styles, new-Agent gating, tool/reasoning handling, terminal states, and composer behavior.
- [x] 5.4 Add scroll interaction tests for paused output, unread indicator, jump-to-latest, and resumed following.
- [x] 5.5 Run frontend tests, TypeScript build, and formatting/lint checks; update relevant frontend/API documentation if implementation details differ from this change.
