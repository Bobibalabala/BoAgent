## MODIFIED Requirements

### Requirement: Turn execution SHALL establish session and run identities
A turn request MAY contain a `session_id`. The system SHALL preserve a supplied session identifier or generate one before execution when absent, SHALL generate a distinct `run_id` for every turn, and SHALL include both values in every emitted turn event. In this capability, `session_id` SHALL be an association key only and SHALL NOT imply persisted history. Clients integrating the debug turn SHALL treat the server as the sole authority for generating a missing session identifier: a client MAY omit `session_id` on its first request, MUST store a returned value, and MUST reuse that value on subsequent requests without generating one locally.

#### Scenario: Generate a missing session identifier
- **WHEN** a turn request omits `session_id`
- **THEN** the server generates the identifier and the first and all subsequent events contain the newly generated `session_id` and the turn's `run_id`

#### Scenario: Preserve a supplied session identifier
- **WHEN** a turn request includes a valid `session_id`
- **THEN** every event contains that same identifier and a newly generated `run_id`

#### Scenario: Debug client stores server session
- **WHEN** a debug client sends its first request without `session_id` and receives a valid event envelope
- **THEN** it stores the envelope's server-issued `session_id` and includes exactly that value in its next request

#### Scenario: Debug client does not generate session
- **WHEN** a debug client has no stored `session_id`
- **THEN** it does not create a UUID, timestamp, or other locally generated session identifier

#### Scenario: Do not load session history yet
- **WHEN** two requests use the same `session_id` before conversation persistence is implemented
- **THEN** each turn uses only its explicitly built current context and does not infer prior messages from the identifier
