## 1. Runtime Tool Correlation

- [x] 1.1 Inspect actual LangChain `on_tool_start`/`on_tool_end` event metadata and identify a stable parent-to-tool-call association for concurrent tool calls.
- [x] 1.2 Suppress tool-decision assistant content when chunks contain tool calls; stream `tool.call.delta` with stable call IDs and preserve model-run message IDs for ordinary assistant text.
- [x] 1.3 Add runtime adapter tests for two calls to different tools and concurrent same-name calls, asserting each result keeps its originating ID.
- [x] 1.4 Add execution SSE tests that verify correlated call lifecycle fields and strictly increasing event order.

## 2. Ordered Frontend Message Model

- [x] 2.1 Update debug message types and reducer so assistant output is represented as ordered text segments separated by tool-call events.
- [x] 2.2 Update tool lifecycle handling so delta, completion, and result events update the same record in place and only the matching result ends loading.
- [x] 2.3 Ensure `message.completed` finalizes existing streamed content without duplication or repositioning; empty tool-decision lifecycle events do not create visible assistant rows.
- [x] 2.4 Update `DebugPanel` rendering to preserve reducer order while retaining markdown, reasoning disclosure, tool details, status and scrolling behavior.

## 3. Verification

- [x] 3.1 Add reducer and component tests for text/tool/text/tool ordering, batched calls without fabricated text, and independent completion of two tool rows.
- [x] 3.2 Run targeted frontend tests and project frontend checks for the affected files.
- [x] 3.3 Run targeted backend runtime/SSE tests and the required backend import check.
