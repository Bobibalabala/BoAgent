# skill-protocol-safety Specification

## Purpose
TBD - created by archiving change prevent-skill-protocol-leakage. Update Purpose after archive.
## Requirements
### Requirement: Enforce the application Skill access protocol
The execution context SHALL state that bound Skills are accessed only through the current Agent's workspace file tools and the catalogued `/skills/<skill_id>/SKILL.md` path. It MUST prohibit `skills://` URIs, `skills__list`, `tools.skills__list`, guessed Skill IDs, and other unregistered external Skill protocols.

#### Scenario: Prompt names the supported Skill protocol
- **WHEN** an Agent is assembled with one or more bound Skills
- **THEN** its context instructs the Agent to use the existing workspace file tool and the exact `/skills/<skill_id>/SKILL.md` entry path

#### Scenario: Prompt rejects external Skill protocols
- **WHEN** an Agent is assembled with one or more bound Skills
- **THEN** its context explicitly says not to generate or call `skills://` URIs, `skills__list`, `tools.skills__list`, or unregistered Skill tools

#### Scenario: Agent does not guess an unavailable Skill
- **WHEN** a relevant Skill ID or entry path is absent from the catalog
- **THEN** the Agent is instructed to treat that Skill as unavailable instead of guessing another URI or calling an external Skill discovery protocol

### Requirement: Prevent internal Skill resource errors from reaching users
The execution SSE boundary SHALL recognize a Skill resource failure when assistant output contains a resource-not-found signal together with a Skill-specific URI or external Skill tool marker. It SHALL log the original diagnostic with turn/session/message context, omit the internal URI, tool name, and raw error from client-visible assistant content, and emit a stable user-facing Skill-unavailable message when no normal content remains.

#### Scenario: Replace a standalone Skill resource error
- **WHEN** a streamed assistant message contains only a `Resource not found` error for a `skills://` URI
- **THEN** SSE output excludes the URI and raw error and contains a stable user-facing Skill-unavailable message

#### Scenario: Clean a mixed error and answer
- **WHEN** a streamed assistant message contains a Skill resource error followed or preceded by a normal answer
- **THEN** SSE output preserves the normal answer, replaces the internal error with the stable user-facing Skill-unavailable message, and never exposes the raw URI or external tool name

#### Scenario: Log sanitized-output incidents
- **WHEN** the SSE boundary suppresses a Skill resource error
- **THEN** the backend records a structured error log containing the session, turn, message, and internal error classification without changing the HTTP/SSE event schema

#### Scenario: Preserve ordinary user text
- **WHEN** assistant content mentions `Skill`, `resource`, or a `skills://` string without a resource-not-found signal and Skill tool marker
- **THEN** the content is forwarded unchanged

### Requirement: Preserve SSE event compatibility during Skill error handling
The execution SSE endpoint SHALL continue emitting the existing `message.delta`, `message.completed`, and terminal event envelope shapes while applying Skill error normalization before those events are sent.

#### Scenario: Existing client consumes sanitized events
- **WHEN** a Skill resource error is normalized during a streaming turn
- **THEN** the endpoint emits valid existing event envelopes and the client does not need a protocol version change
