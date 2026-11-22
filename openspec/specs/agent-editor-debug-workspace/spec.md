# agent-editor-debug-workspace Specification

## Purpose
TBD
## Requirements
### Requirement: Debug workspace SHALL expose first-token feedback and structured message presentation
调试工作区 SHALL 在首 token 到达前提供动态等待反馈，并 SHALL 将 reasoning 放在对应 assistant 输出之前。该展示优化 SHALL 保持既有 SSE 消费、session_id 复用、消息聚合、自动跟随滚动、独立 composer 和取消能力不变。

#### Scenario: Existing debug protocol remains unchanged
- **WHEN** 用户开始首轮或后续调试请求
- **THEN** 客户端继续使用现有 POST SSE endpoint，首次请求不发送 session_id，后续请求只复用服务端返回的 session_id

#### Scenario: Message presentation does not mutate editor state
- **WHEN** 调试流产生等待状态、reasoning 或 Markdown assistant 输出且编辑器存在未保存修改
- **THEN** 调试工作区只更新自身消息状态，不修改编辑器表单值或 dirty 状态

### Requirement: Agent editor SHALL provide a separate debug workspace
The Agent editor SHALL present configuration and debug conversation areas as independent workspaces. On desktop-sized viewports they SHALL appear side by side inside a fixed-height editor viewport; configuration and debug areas SHALL maintain independent scroll behavior, each area SHALL maintain its own state, and the debug stream SHALL NOT mutate unsaved editor values.

#### Scenario: Open an existing Agent editor
- **WHEN** an authorized user opens an existing Agent editor on a desktop-sized viewport
- **THEN** the page displays the saved Agent configuration and an independent debug conversation area within the available viewport height, without the configuration content increasing the outer page height

#### Scenario: Edit while debugging
- **WHEN** the user changes a configuration field while a debug stream is running
- **THEN** the editor marks the configuration dirty without changing already received debug messages or the active stream state

#### Scenario: Debug while editing
- **WHEN** the user receives debug output while configuration fields contain unsaved changes
- **THEN** the debug output remains visible and the editor values remain unchanged

#### Scenario: Configuration content exceeds desktop height
- **WHEN** the configuration form contains more content than the available desktop editor height
- **THEN** only the configuration form viewport scrolls while the editor toolbar and configuration navigation remain usable and the outer editor viewport does not grow

#### Scenario: Debug content exceeds desktop height
- **WHEN** the debug message list contains more content than the available desktop debug height
- **THEN** only the debug message viewport scrolls while the debug header, usage/error status, and composer remain visible

### Requirement: New Agents SHALL be saved before debug
The editor SHALL disable debug submission until a newly created Agent has been successfully saved and the server has returned an `agent_id`. Debugging SHALL use the latest saved draft configuration and SHALL NOT implicitly save unsaved editor values.

#### Scenario: Debug a new unsaved Agent
- **WHEN** the user opens the new Agent editor before the first successful save
- **THEN** the debug composer and debug submission control are disabled and the page explains that saving is required first

#### Scenario: Unlock debug after save
- **WHEN** a new Agent is saved successfully
- **THEN** the editor receives the returned `agent_id`, navigates to the Agent editor route, and enables the debug workspace without clearing the form state

#### Scenario: Debug with unsaved changes
- **WHEN** an existing Agent has unsaved configuration changes and the user submits a debug message
- **THEN** the request executes the latest saved draft and the UI indicates that unsaved changes are not included

### Requirement: Debug client SHALL consume POST SSE events
The frontend SHALL call the authenticated debug turn endpoint with `fetch` and a POST body, parse the `text/event-stream` response incrementally across arbitrary network chunk boundaries, and expose cancellation through `AbortController`. The debug composer SHALL support uploading text/image attachments, removing any pending attachment before submission, and submitting no more than five attachments with a turn. After submission, the debug transcript SHALL display those attachments on the corresponding user message, including authorized image previews.

#### Scenario: Start a debug request
- **WHEN** the user submits a non-empty debug message for a saved Agent with zero to five fully uploaded valid attachments
- **THEN** the client sends `POST /api/v1/agents/{agent_id}/turn/debug` with the message, attachment IDs, authorization token, and any stored server-issued debug session ID, then consumes SSE events

#### Scenario: Parse split SSE data
- **WHEN** one SSE event is split across multiple readable stream chunks
- **THEN** the client buffers the partial text and emits one parsed event only after the event delimiter is complete

#### Scenario: Cancel a running request
- **WHEN** the user cancels an active debug request
- **THEN** the client aborts the request, stops accepting further events for that run, and returns the composer to an available state

#### Scenario: Handle failed response
- **WHEN** the debug endpoint returns a non-success response or a response without a readable body
- **THEN** the debug workspace shows a sanitized request error and does not create a completed assistant message

#### Scenario: Remove an unsent attachment
- **WHEN** the user removes a pending attachment before submitting the message
- **THEN** that attachment ID is omitted from the turn request and no message transcript entry is created for it

#### Scenario: Enforce the per-turn attachment limit
- **WHEN** the user has five pending attachments
- **THEN** the add control prevents selecting a sixth attachment and communicates the five-item limit accessibly

#### Scenario: Display sent debug attachments
- **WHEN** a debug turn is accepted with text or image attachments
- **THEN** the human transcript row displays each attachment's safe metadata and loads image previews through the authorized content endpoint

### Requirement: Frontend SHALL reuse a server-issued session identifier
The frontend SHALL omit `session_id` from the first debug request, SHALL store the `session_id` received in a valid SSE envelope, and SHALL include only that stored value in subsequent requests. The frontend MUST NOT generate session identifiers.

#### Scenario: Start the first debug turn
- **WHEN** the debug workspace has no server-issued session identifier
- **THEN** the request body omits `session_id`

#### Scenario: Reuse the server session
- **WHEN** the server returns a valid envelope containing `session_id` and the user starts another turn
- **THEN** the next request includes exactly that server-issued `session_id`

#### Scenario: Do not manufacture an identifier
- **WHEN** the debug workspace starts with no session identifier
- **THEN** the frontend does not call UUID, timestamp, or random identifier generation for the session

#### Scenario: Reject inconsistent run identity
- **WHEN** events within one stream contain different `session_id` or `run_id` values after the first valid event
- **THEN** the client stops aggregating that stream and reports a protocol error

### Requirement: Debug messages SHALL aggregate normalized runtime events
The workspace SHALL present tool-call records as the UI for tool invocations. Assistant text SHALL be aggregated by model `message_id` and rendered in the order events arrive. A tool-call delta with an explicit originating `tool_call_id` SHALL create one loading card. Tool start, completion, and result events SHALL update only the card with the exact same `tool_call_id`; the card's key and position SHALL remain stable. The workspace MUST NOT merge or complete calls by tool name, event order, `run_id`, or by selecting a uniquely pending card. Events without an explicit originating `tool_call_id` MUST NOT create a synthetic invocation card or alter another call. Tool result content and completed/failed status SHALL be displayed in the originating call's card. The workspace SHALL preserve event order and MUST NOT synthesize assistant text. User messages SHALL also render sent attachment metadata and authorized image previews without exposing storage keys or permanent URLs.

#### Scenario: Render human input
- **WHEN** a debug request is accepted
- **THEN** the workspace displays the submitted text and associated attachment metadata as one human message

#### Scenario: Aggregate assistant text within a stream segment
- **WHEN** multiple `message.delta` events identify the same assistant message and no tool-call event has intervened
- **THEN** the workspace appends their content in delivery order to one text segment and renders it as safe Markdown

#### Scenario: Render identified tool-call deltas as loading cards
- **WHEN** the model stream emits a tool-call delta with an originating `tool_call_id` and the tool has not returned a result
- **THEN** the workspace renders exactly one loading card keyed by that ID

#### Scenario: Update one card through the native tool lifecycle
- **WHEN** delta, start, and result events carry the same originating `tool_call_id`
- **THEN** the workspace updates one card in place and the result ends only that card's loading state

#### Scenario: Keep concurrent same-name calls separate
- **WHEN** two calls with the same tool name have distinct IDs and their results arrive independently
- **THEN** each result updates only the card with its own ID

#### Scenario: Ignore lifecycle events without call identity
- **WHEN** a start or result event lacks the originating `tool_call_id`
- **THEN** the workspace neither creates a synthetic tool card nor updates/completes another pending card

#### Scenario: Preserve assistant and tool event order
- **WHEN** the stream delivers assistant text, tool-call deltas, later assistant text, and additional calls
- **THEN** the workspace presents them in received order and updates each call card in place

#### Scenario: Do not render empty tool-decision model runs
- **WHEN** a model run emits only tool-call deltas and no assistant text
- **THEN** the workspace displays identified tool-call cards without an empty assistant bubble or stop finish-reason label

#### Scenario: Display reasoning before answer
- **WHEN** a message delta contains an allowed `reasoning_delta`
- **THEN** the workspace displays reasoning separately before the final AI answer, expanded by default, and provides an accessible collapse/expand control; after the user collapses it, later stream increments do not automatically expand it

#### Scenario: Aggregate tool calls and results
- **WHEN** tool call delta, completion, or result events are received
- **THEN** the workspace correlates them by tool call identifier and displays arguments and result status separately from AI text

#### Scenario: Display usage
- **WHEN** a usage event is received
- **THEN** the workspace updates token usage for the active run without presenting credentials or raw provider diagnostics

#### Scenario: Display terminal state
- **WHEN** `run.completed`, `run.failed`, or `run.cancelled` is received
- **THEN** the workspace marks the active run terminal, preserves received messages and attachments, and makes a subsequent message possible

#### Scenario: Render an image attachment safely
- **WHEN** a debug human message contains a persisted image attachment
- **THEN** the workspace displays its preview using the authenticated content endpoint and never renders a permanent S3 URL

### Requirement: Debug workspace SHALL communicate first-token waiting state
The debug workspace SHALL show a dynamic loading indicator with accessible status text while a run is active and no non-empty assistant or reasoning content has arrived. It SHALL hide that indicator after the first valid content delta or terminal event. Pending attachment upload progress SHALL be presented separately from model first-token waiting state.

#### Scenario: Waiting before output
- **WHEN** a run is active after the human message and no assistant or reasoning content has arrived
- **THEN** the viewport shows a dynamic loading indicator and accessible waiting text

#### Scenario: Waiting ends at first content
- **WHEN** a non-empty assistant or reasoning delta arrives
- **THEN** the waiting indicator is hidden while the received message remains visible

#### Scenario: Distinguish upload from model waiting
- **WHEN** an attachment is still uploading or being validated
- **THEN** the composer shows that attachment's upload state and does not indicate that the model turn has started

### Requirement: Debug messages SHALL render Markdown without executing raw HTML
Assistant and reasoning presentation SHALL render Markdown/GFM content for common structured text, including lists, links, code blocks, and tables, while raw HTML from model output SHALL NOT be executed.

#### Scenario: Render Markdown answer
- **WHEN** an assistant message contains Markdown or GFM syntax
- **THEN** the workspace renders the syntax as structured, readable content within the message container

#### Scenario: Reject executable raw HTML
- **WHEN** an assistant message contains raw HTML markup
- **THEN** the markup is not executed as DOM content and the workspace remains safe and usable

### Requirement: Debug viewport SHALL pause and resume automatic scrolling
The debug message viewport SHALL automatically follow new assistant text, reasoning, and tool message content while the user is at or within its bottom threshold. When the user scrolls upward beyond that threshold, it SHALL continue collecting output without moving the viewport and SHALL show a control to jump to the latest output.

#### Scenario: Follow output at bottom
- **WHEN** new output arrives while the viewport is within the bottom threshold
- **THEN** the viewport scrolls to the latest output

#### Scenario: Pause while reading history
- **WHEN** the user scrolls upward beyond the bottom threshold while output continues
- **THEN** new messages are collected but the viewport remains at the user-selected position

#### Scenario: Jump to latest
- **WHEN** the user activates the down-arrow control for unread output
- **THEN** the viewport scrolls to the latest message, clears the unread indicator, and resumes automatic following

#### Scenario: Resume at bottom
- **WHEN** the user manually scrolls back within the bottom threshold
- **THEN** the workspace hides the unread control and resumes automatic following

### Requirement: Debug composer SHALL remain fixed within its workspace
The debug input composer SHALL remain at the bottom of the debug area while only the message viewport scrolls. It SHALL provide clear disabled, running, sending, empty, upload, and error states. It SHALL allow removal of pending uploaded attachment chips before submission and SHALL disable attachment addition at five pending items. On desktop-sized viewports the composer SHALL remain visible while the editor viewport is fixed; on narrow screens it SHALL remain visible within the debug panel as the page scrolls between vertically arranged workspaces.

#### Scenario: Keep composer visible
- **WHEN** the message list grows beyond the available debug height
- **THEN** the message list scrolls independently while the composer remains visible at the bottom of the debug workspace

#### Scenario: Prevent empty submission
- **WHEN** the composer contains only whitespace and no attachments
- **THEN** the submit control remains disabled and no request is sent

#### Scenario: Submit attachments without text
- **WHEN** the composer has at least one fully uploaded attachment and no text
- **THEN** the submit control is enabled and submits the attachment-only user turn

#### Scenario: Submit while running
- **WHEN** a debug request is active
- **THEN** the composer prevents concurrent submission and provides a cancellation control

#### Scenario: Keep composer reachable on narrow screens
- **WHEN** the user scrolls the vertically arranged narrow-screen editor to the debug workspace
- **THEN** the composer is not pushed out by message content and remains reachable after scrolling the message viewport

#### Scenario: Remove a pending attachment
- **WHEN** a pending attachment chip's remove control is activated before submission
- **THEN** only that attachment is removed from the next turn payload and the control has an accessible name

#### Scenario: Stop at five attachments
- **WHEN** five attachments are pending in the debug composer
- **THEN** the add control is disabled and a sixth attachment cannot be included

### Requirement: Debug workspace SHALL adapt to narrow viewports
The editor SHALL preserve usable configuration and debug interaction on narrow screens by switching from side-by-side panes to a vertically arranged or segmented layout. The narrow-screen page MAY scroll vertically, but it SHALL NOT overflow horizontally, and the debug viewport and composer SHALL retain their independent behavior. Attachment names, upload controls, and previews SHALL fit or wrap within the debug workspace without hiding message actions.

#### Scenario: Render desktop split view
- **WHEN** the viewport meets the desktop breakpoint
- **THEN** configuration and debug panes are displayed side by side inside a fixed-height editor viewport with independent overflow behavior

#### Scenario: Render narrow view
- **WHEN** the viewport is narrower than the desktop breakpoint
- **THEN** the panes are arranged vertically or exposed through an equivalent accessible switcher without clipping the composer, and the page can scroll vertically to reach both workspaces

#### Scenario: Preserve debug scrolling on narrow view
- **WHEN** a narrow-screen debug message list exceeds the debug panel's available height
- **THEN** the message list scrolls inside the debug panel while the composer remains reachable and the page itself does not become horizontally scrollable

#### Scenario: Keep long attachment names contained
- **WHEN** an attachment has a long filename or an image preview is wider than the narrow viewport
- **THEN** the filename wraps or truncates accessibly and the preview remains within the message column without horizontal overflow

### Requirement: Agent editor SHALL constrain content to the available viewport width
The Agent editor SHALL set shrinkable width constraints on its outer container, grid/flex children, configuration form, debug panel, and message content. Long names, prompts, Markdown, tool arguments, MCP data, and other untrusted-length content SHALL wrap or scroll within the responsible local container rather than increasing the editor or application width.

#### Scenario: Render long configuration values
- **WHEN** a prompt, resource name, or field value is longer than the available editor column width
- **THEN** the value wraps or scrolls within its field/card and no horizontal overflow is introduced at the page or application-shell level

#### Scenario: Render long debug payloads
- **WHEN** a debug message, tool argument, or tool result contains an unbroken long string or formatted JSON
- **THEN** the content remains accessible through wrapping or local horizontal scrolling inside the message detail and the editor width remains bounded by the viewport

#### Scenario: Resize the application viewport
- **WHEN** the browser is resized across desktop and narrow breakpoints
- **THEN** the editor recalculates its available width and height without persistent horizontal overflow or content hidden behind the global header

### Requirement: Debug conversation SHALL expose current Session workspace files
The debug conversation SHALL list Agent-created ordinary files from the current authorized DebugSession workspace and SHALL allow owners to preview supported plain-text files (`text/plain`, `text/markdown`, `text/csv`) and supported raster images (`image/png`, `image/jpeg`, `image/webp`) or download other files. The file list SHALL refresh when a DebugSession is established and after each run reaches a terminal state. Debug files SHALL NOT be persisted to SQL or restored through published Session management. User-uploaded message attachments and `/skills/` files SHALL NOT appear in this list.

#### Scenario: Show files created during a debug run
- **WHEN** an Agent creates or modifies ordinary workspace files and the debug run reaches a terminal state
- **THEN** the debug workspace view refreshes and lists those files with relative path and safe metadata

#### Scenario: Preview or download a debug workspace file
- **WHEN** the owner selects a supported text or raster image file in the current debug Session
- **THEN** the UI reads it through the authenticated workspace content endpoint and renders supported content inertly, while other file types are downloaded

#### Scenario: Isolate files after starting a new debug Session
- **WHEN** the owner resets the debug conversation and a new DebugSession is established
- **THEN** the workspace view lists only files for the new server-issued DebugSession

#### Scenario: Do not restore debug files from published history
- **WHEN** the owner opens published Session management after a debug run
- **THEN** the published history does not list the debug workspace files
