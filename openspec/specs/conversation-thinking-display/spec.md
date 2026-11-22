# conversation-thinking-display Specification

## Purpose
Define how permitted reasoning is displayed in published conversations and debug streams without persisting it.

## Requirements
### Requirement: Published conversations SHALL display permitted reasoning
Published conversations SHALL aggregate permitted `reasoning_delta` values from SSE `message.delta` events and display reasoning as a separate message segment before the corresponding assistant answer. Reasoning SHALL be expanded by default when it first appears and SHALL update in real time. Users SHALL be able to collapse or expand it with an accessible control exposing `aria-expanded` and `aria-controls`. After a user collapses reasoning, later stream increments SHALL NOT automatically expand it. Reasoning SHALL use the same safe Markdown rendering boundary as assistant content.

#### Scenario: Published stream contains only reasoning
- **WHEN** a published Agent stream emits a `message.delta` with a non-empty permitted `reasoning_delta` and no `content_delta`
- **THEN** the backend forwards the event and the frontend displays a default-expanded reasoning message without creating an empty assistant bubble

#### Scenario: Published stream contains reasoning and answer
- **WHEN** a published stream emits reasoning increments and answer text for the same assistant message
- **THEN** the frontend aggregates reasoning separately before the assistant answer and does not concatenate them into one content field

#### Scenario: User collapses published reasoning during output
- **WHEN** the user collapses reasoning while its stream is still producing increments
- **THEN** the reasoning remains collapsed as subsequent increments arrive, until the user expands it again

#### Scenario: Published stream contains no reasoning
- **WHEN** a published Agent stream emits only ordinary answer text
- **THEN** the conversation displays only the assistant answer and no empty reasoning container

### Requirement: Debug and published conversations SHALL use a consistent reasoning policy
Debug and published conversations SHALL display only permitted reasoning summaries produced by the platform message conversion layer. Both SHALL expand reasoning by default on first appearance, update it in real time, provide accessible collapse/expand controls, and place reasoning before the corresponding assistant output. After a user collapses reasoning, subsequent stream increments SHALL NOT automatically expand it. The frontend SHALL NOT infer reasoning from ordinary answer text, unrecognized provider-specific fields, or raw tags.

#### Scenario: Debug reasoning is expanded by default
- **WHEN** a debug stream receives a permitted reasoning increment
- **THEN** the debug workspace displays an expanded reasoning control while preserving message ordering and stream aggregation

#### Scenario: Both paths enforce the same visibility boundary
- **WHEN** a provider returns reasoning not recognized as permitted by the platform message conversion layer
- **THEN** neither debug nor published conversations display that content

#### Scenario: Reasoning interleaves with tool calls
- **WHEN** an Agent stream interleaves reasoning, tool calls, and assistant text
- **THEN** debug and published conversations preserve their event-relative ordering and do not merge reasoning into tool arguments, tool results, or assistant text

### Requirement: Conversation output SHALL follow the latest content near the bottom
Published and debug message viewports SHALL automatically scroll to the latest content as assistant text, reasoning, or tool message content grows while the user is at or within a bottom threshold. After the user scrolls upward beyond that threshold, the viewport SHALL pause automatic following and continue collecting output without changing the user's reading position. Automatic following SHALL resume when the user returns within the bottom threshold.

#### Scenario: Reasoning grows while viewport is near the bottom
- **WHEN** the user is within the message area's bottom threshold and new reasoning content arrives
- **THEN** the message area scrolls to keep the latest reasoning visible

#### Scenario: Pause following while reading history
- **WHEN** the user scrolls upward beyond the bottom threshold while reasoning or answer increments continue
- **THEN** the message area preserves the user's current scroll position

#### Scenario: Resume following at the bottom
- **WHEN** the user scrolls back within the bottom threshold
- **THEN** subsequent reasoning, answer, and tool message increments automatically scroll to the latest content

### Requirement: Reasoning SHALL remain transient to the current stream
The system SHALL aggregate reasoning only in frontend in-memory state for the current SSE stream. Formal Session/Turn queries, answers, history detail APIs, and subsequent runtime context SHALL NOT persist, restore, or reinject reasoning.

#### Scenario: Complete a published turn
- **WHEN** a published turn completes with reasoning and an assistant answer
- **THEN** the persisted answer contains only existing answer text blocks and tool-call data, with no reasoning field or text

#### Scenario: Restore published history
- **WHEN** a user refreshes or reopens a published Session containing a turn that displayed reasoning
- **THEN** history restoration displays only persisted user messages, assistant answers, and existing tool information, without reconstructing reasoning messages

#### Scenario: Debug reasoning is not written to published history
- **WHEN** a debug turn produces reasoning
- **THEN** reasoning exists only in the current debug workspace runtime state and does not create or modify formal Session/Turn history
