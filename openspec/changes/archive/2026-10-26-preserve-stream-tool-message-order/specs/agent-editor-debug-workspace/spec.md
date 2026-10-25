## MODIFIED Requirements

### Requirement: Debug messages SHALL aggregate normalized runtime events
The workspace SHALL present tool-call records as the UI for tool invocations, not as additional tool-result messages. Incremental assistant text SHALL be aggregated by `message_id`, where each model run has its own ID, preserving distinct assistant segments across tool execution. When the model emits tool-call deltas, the workspace SHALL render those calls as tool-call records in event order with a loading state while the corresponding tool executes; the model decision run SHALL NOT be rendered as an empty assistant answer. Tool argument, completion, and result events SHALL update the same tool-call record by `tool_call_id` without changing its original position. A tool result SHALL end the matching call's loading state and display completed or failed status. Empty `message.started` and empty `message.completed` events MUST NOT create visible assistant messages. The workspace MUST preserve received event order and MUST NOT synthesize assistant text that was not present in the stream.

#### Scenario: Render human input
- **WHEN** a debug request is accepted
- **THEN** the workspace displays the submitted text as one human message

#### Scenario: Aggregate assistant text within a stream segment
- **WHEN** multiple `message.delta` events identify the same assistant message and no tool-call event has intervened
- **THEN** the workspace appends their content in delivery order to one text segment and renders it as safe Markdown

#### Scenario: Preserve assistant and tool event order
- **WHEN** the stream delivers assistant text, a tool call, later assistant text, and another tool call in that order
- **THEN** the workspace presents those segments and calls in the same order and does not group all calls before or after the assistant text

#### Scenario: Render tool decision as a loading call
- **WHEN** the model emits tool-call deltas and the corresponding tool has not returned a result
- **THEN** the workspace renders the call as a tool-call record with a loading state and does not render the model's tool-decision message as a separate assistant answer

#### Scenario: Render tool results in stream order
- **WHEN** tool results arrive for calls that were emitted in one batch
- **THEN** each existing call record is updated in place, only the matching result ends its loading state, and record positions remain unchanged

#### Scenario: Complete only the matching tool call
- **WHEN** tool call delta, completion, or result events are received
- **THEN** the workspace correlates them by `tool_call_id`, updates the existing record in place, and ends loading only for the call whose result arrived

#### Scenario: Display reasoning before assistant text
- **WHEN** a message delta contains an allowed `reasoning_delta`
- **THEN** the workspace displays reasoning separately before that assistant message's text, keeps it collapsed by default, and provides an accessible directional disclosure control

#### Scenario: Do not render empty model runs
- **WHEN** a model run starts and completes without assistant text because it emitted a tool call
- **THEN** the workspace shows the tool-call record but no empty assistant bubble or `stop` finish-reason label

#### Scenario: Avoid duplicate final content
- **WHEN** `message.completed` follows already-rendered deltas for the same assistant message
- **THEN** the workspace updates completion metadata without duplicating or reordering streamed text

#### Scenario: Display usage
- **WHEN** a usage event is received
- **THEN** the workspace updates token usage for the active run without presenting credentials or raw provider diagnostics

#### Scenario: Display terminal state
- **WHEN** a turn terminal event is received
- **THEN** the workspace marks the active run terminal, preserves received messages, and makes a subsequent message possible
