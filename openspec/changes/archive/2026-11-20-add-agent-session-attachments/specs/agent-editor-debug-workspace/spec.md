## MODIFIED Requirements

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
- **THEN** the workspace displays the reasoning content separately before the final AI answer, keeps it collapsed by default, and provides an accessible directional disclosure control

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
