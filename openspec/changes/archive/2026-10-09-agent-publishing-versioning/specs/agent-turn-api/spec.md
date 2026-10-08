## MODIFIED Requirements

### Requirement: Agent turn APIs SHALL stream execution events over SSE
The system SHALL provide authenticated `POST /api/v1/agents/{agent_id}/turn/debug` and `POST /api/v1/agents/{agent_id}/turn/stream` endpoints. Both endpoints SHALL use the common execution pipeline and return `text/event-stream`; debug mode MAY include additional redacted diagnostic events while stream mode SHALL expose only public execution events. Debug SHALL execute only the draft spec and SHALL NOT be rejected because of the Agent's `enabled` value or absent `published_version`. Stream SHALL execute only `published/spec.json`, SHALL require `enabled = true` and non-null `published_version`, and SHALL NOT require `status = published` or accept a draft version selector.

#### Scenario: Start a debug turn for a disabled draft
- **WHEN** an authorized caller posts a valid message to debug for an Agent whose `enabled` is false or whose `published_version` is null
- **THEN** the response is an SSE stream driven by the draft spec and common execution pipeline

#### Scenario: Start a normal streaming turn from published spec
- **WHEN** an authorized caller posts a valid message to stream for an Agent with `enabled = true` and non-null `published_version`, including when status is `draft`
- **THEN** the response is an SSE stream driven only by `published/spec.json`

#### Scenario: Reject disabled Agent stream
- **WHEN** an authorized caller starts stream for an Agent whose `enabled` is false
- **THEN** the system rejects the request before opening the execution event stream

#### Scenario: Reject stream without published version
- **WHEN** an authorized caller starts stream for an Agent whose `published_version` is null
- **THEN** the system rejects the request before opening the execution event stream

#### Scenario: Reject draft version selector on stream
- **WHEN** a caller requests stream with a version selector for a draft spec
- **THEN** the system rejects the selector or request and never executes `draft/spec.json`

#### Scenario: Reject an unauthorized Agent turn
- **WHEN** a caller cannot manage or execute the requested Agent
- **THEN** the system rejects the request before opening an execution event stream

## ADDED Requirements

### Requirement: Agent stream eligibility must be independent from lifecycle status
The system SHALL decide normal stream eligibility using only Agent visibility, `enabled`, and `published_version` presence; `status = draft` SHALL remain eligible when a previously published version exists and the Agent is enabled.

#### Scenario: Draft with active published version can stream
- **WHEN** an Agent has unsaved draft changes, `status = draft`, `enabled = true`, and a non-null `published_version`
- **THEN** normal stream executes the last published spec and not the changed draft spec
