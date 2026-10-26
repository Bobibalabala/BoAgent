## MODIFIED Requirements

### Requirement: Debug messages SHALL aggregate normalized runtime events
The workspace SHALL present tool-call records as the UI for tool invocations. Assistant text SHALL be aggregated by model `message_id` and rendered in the order events arrive. A tool-call delta with an explicit originating `tool_call_id` SHALL create one loading card. Tool start, completion, and result events SHALL update only the card with the exact same `tool_call_id`; the card's key and position SHALL remain stable. The workspace MUST NOT merge or complete calls by tool name, event order, `run_id`, or by selecting a uniquely pending card. Events without an explicit originating `tool_call_id` MUST NOT create a synthetic invocation card or alter another call. Tool result content and completed/failed status SHALL be displayed in the originating call's card. Empty assistant lifecycle events MUST NOT create visible assistant rows. The workspace SHALL preserve event order and MUST NOT synthesize assistant text.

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