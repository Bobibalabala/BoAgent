## ADDED Requirements

### Requirement: Users SHALL browse their sessions in a dedicated management page
The system SHALL provide an authenticated, standalone workspace navigation entry and page for a user to browse only their own persisted published-Agent sessions. The page SHALL show all Agents by default, return 20 sessions per page by default, order sessions by most recently updated first, and support bounded pagination. The list SHALL show the Agent name, session title, session activity time, and a useful turn count or equivalent conversation summary.

#### Scenario: Open the default session list
- **WHEN** an authenticated user opens the session management page without filters
- **THEN** the system displays at most the user's 20 most recently updated sessions across all Agents and provides pagination when more results exist

#### Scenario: Do not expose another user's sessions
- **WHEN** a user requests a session list containing sessions owned by other users
- **THEN** the response contains only sessions owned by the authenticated user

#### Scenario: Display Agent identity
- **WHEN** a session appears in the list
- **THEN** the list item includes the associated Agent's display name without exposing unrelated Agent records

### Requirement: Session list SHALL support Agent and creation-time filters
The session management page SHALL allow filtering by an Agent and by an inclusive session creation-time range. The filters SHALL be combinable, preserve owner scoping, and reset pagination to the first page when changed or applied. The API SHALL accept optional `agent_id`, `created_from`, and `created_to` filters and reject an invalid range where `created_from` is later than `created_to`.

#### Scenario: Filter by Agent
- **WHEN** a user selects an Agent filter and applies it
- **THEN** the list contains only that user's sessions for the selected Agent

#### Scenario: Filter by creation-time range
- **WHEN** a user supplies a valid start and end time
- **THEN** the list contains only that user's sessions whose `created_at` is within the inclusive range

#### Scenario: Combine filters
- **WHEN** a user applies an Agent filter and a creation-time range together
- **THEN** the list satisfies all supplied filters and remains paginated

#### Scenario: Reject reversed date range
- **WHEN** `created_from` is later than `created_to`
- **THEN** the API rejects the request with a stable client error and the page presents a validation message

### Requirement: Users SHALL inspect complete session history in-page as read-only
The page SHALL allow a user to select one of their listed sessions and view all its Turns in the same page, ordered by ascending `turn_index`. The detail SHALL display structured query and answer content, tool-call details when present, and failed or cancelled status and safe error information. If detail is paginated by the API, the page SHALL load every page required to display the complete history. The page SHALL NOT provide controls to delete a session or submit/continue a turn.

#### Scenario: Select a session
- **WHEN** a user selects a session from the list
- **THEN** the same page displays that session's full ordered conversation history without navigating to the chat page

#### Scenario: Display tool invocation details
- **WHEN** a Turn answer contains tool-call data
- **THEN** the read-only detail displays its tool name, arguments, result, status, and duration in a readable form

#### Scenario: Display unsuccessful Turns
- **WHEN** a session contains failed, cancelled, or running Turns
- **THEN** the detail displays each Turn in its chronological position with its status and any safe available error or partial result

#### Scenario: Do not continue or delete from history
- **WHEN** a user views a session in the management page
- **THEN** no send, continue, stop, or delete action is available from that page

#### Scenario: Load a long session completely
- **WHEN** a session has more Turns than one detail API page can return
- **THEN** the page retrieves all detail pages and displays every Turn in order before indicating that history loading is complete
