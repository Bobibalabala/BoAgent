## MODIFIED Requirements

### Requirement: Agent turn APIs SHALL stream execution events over SSE
The system SHALL provide authenticated `POST /api/v1/agents/{agent_id}/turn/debug` and `POST /api/v1/agents/{agent_id}/turn/stream` endpoints. Both endpoints SHALL run the common LangGraph/LangChain execution pipeline and return `text/event-stream`. Debug SHALL execute only the draft spec regardless of `enabled`/published status; stream SHALL execute only the published spec and require enabled Agent plus a published version. Requests SHALL accept legacy text-only `message` or an ordered `blocks` array, but not both. Blocks SHALL be text/file/image; attachment blocks contain only `file_id`. At most five attachment blocks SHALL be accepted. The server SHALL authorize every file against owner, Agent, and formal or Redis debug Session before runtime execution.

#### Scenario: Start a debug turn for a disabled draft
- **WHEN** an authorized caller posts valid ordered blocks to debug for a disabled Agent without a published version
- **THEN** the response is an SSE stream driven by the draft spec and common execution pipeline

#### Scenario: Start a normal streaming turn from published spec
- **WHEN** an authorized caller posts valid ordered blocks for an enabled Agent with a published version
- **THEN** the response is an SSE stream driven only by the published spec

#### Scenario: Reject disabled Agent stream
- **WHEN** an authorized caller starts stream for a disabled Agent
- **THEN** the system rejects the request before opening the execution event stream

#### Scenario: Reject stream without published version
- **WHEN** an authorized caller starts stream without a published version
- **THEN** the system rejects the request before opening the execution event stream

#### Scenario: Reject mixed legacy and block request forms
- **WHEN** a caller submits both `message` and `blocks`
- **THEN** request validation rejects the ambiguous input before session/turn creation

#### Scenario: Reject more than five attachments
- **WHEN** a request contains more than five file/image blocks
- **THEN** the system rejects the request before session/turn creation or model invocation

#### Scenario: Reject an unauthorized Agent or attachment
- **WHEN** a caller cannot access the Agent, Session, or any referenced attachment
- **THEN** the system rejects the request without disclosing private resource existence and does not invoke the runtime

#### Scenario: Normalize unsupported image input
- **WHEN** the configured LangChain integration or downstream model rejects image content
- **THEN** execution reports a stable safe error without leaking provider diagnostics or credentials

### Requirement: Published turn execution SHALL establish Session and Turn identities
A published request MAY contain `session_id`/`turn_id`; the server SHALL create missing IDs and persist the Turn under the owner-scoped formal Session. Events SHALL include the server-issued Session and Turn identities. Each formal Turn SHALL store attachment metadata in its dedicated JSON `attachments` field; `query.blocks` SHALL preserve user block order and file IDs without file contents. Debug SHALL use an independent Redis session ID and Redis turn history; it SHALL NOT write formal Session/Turn rows or any debug SQL tables.

#### Scenario: Generate missing published identities
- **WHEN** a published turn omits `session_id` and `turn_id`
- **THEN** the service creates the formal Session/Turn and returns both IDs in events

#### Scenario: Preserve supplied published identities
- **WHEN** a request supplies an owned session and valid turn ID
- **THEN** events use those IDs and the request validates ownership, Agent association, idempotency, and availability

#### Scenario: Start a first debug turn
- **WHEN** an authorized debug request omits `session_id`
- **THEN** the server creates an owner/Agent-scoped Redis debug session and emits its ID without creating formal SQL Session/Turn rows

#### Scenario: Continue a debug session
- **WHEN** an owner submits a debug turn with their unexpired server-issued debug session ID
- **THEN** the server appends the turn to Redis history and emits the same debug session ID

### Requirement: Context management SHALL organize messages before Agent invocation
Execution SHALL build an ordered platform HumanMessage sequence before AgentRuntime invocation. Prompt configuration, completed history, attachments, and current user blocks SHALL be context inputs, not Agent construction options. Published and debug context SHALL load only the most recent N completed prior turns, where N comes from the corresponding immutable published or draft Agent config and defaults to 10 with maximum 50. Text files SHALL be supplied as bounded text; images SHALL use LangChain standard multimodal image blocks. Provider-specific conversion SHALL remain in the configured LangChain ChatModel integration. Existing text-only messages SHALL retain their current behavior.

#### Scenario: Build context with configured prompts
- **WHEN** a spec contains system or developer prompt content
- **THEN** context places configured prompts before the ordered current HumanMessage

#### Scenario: Omit empty prompt messages
- **WHEN** configured prompt values are blank or null
- **THEN** context omits them and still appends current input blocks

#### Scenario: Preserve interleaved input order
- **WHEN** request blocks contain text, file/image, and later text blocks
- **THEN** query persistence and LangChain HumanMessage preserve exactly that order

#### Scenario: Limit published history attachments
- **WHEN** published history exceeds configured N
- **THEN** runtime loads only attachment metadata/content from the latest N completed turns and the current turn

#### Scenario: Limit Redis debug history
- **WHEN** debug history exceeds draft config N
- **THEN** runtime loads only the latest N completed Redis turns and their referenced files

#### Scenario: Keep prompt outside Agent construction
- **WHEN** execution assembles an Agent and later builds a turn context
- **THEN** prompt content is passed through runtime messages, not Agent Creator options
