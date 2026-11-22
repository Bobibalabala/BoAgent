## ADDED Requirements

### Requirement: Session management SHALL display stable Session and Turn identifiers
The Session management UI SHALL display each listed Session's `session_id` in a dedicated Session ID column. When a Session is opened, each rendered conversation turn SHALL display its `turn_id` together with the existing turn index and time metadata. The UI SHALL use the identifiers returned by the Session list and detail APIs without deriving or replacing them with display labels.

#### Scenario: Display session ID in the session list
- **WHEN** an authenticated owner opens Session management and the Session list returns an item with `session_id`
- **THEN** the list renders a dedicated Session ID column containing that item's `session_id`

#### Scenario: Display turn ID in session detail
- **WHEN** an owner opens a Session whose detail contains a Turn with `turn_id`
- **THEN** the corresponding conversation turn metadata renders that exact `turn_id` alongside the turn index and start time

#### Scenario: Keep identifiers readable for long values
- **WHEN** a Session or Turn identifier is longer than the available layout width
- **THEN** the UI keeps the table/detail layout usable while retaining the identifier as the rendered value rather than replacing it with a generated short ID
