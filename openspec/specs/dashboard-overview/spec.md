# dashboard-overview Specification

## Purpose
TBD - created by archiving change dashboard-real-stats. Update Purpose after archive.
## Requirements
### Requirement: Agent dashboard statistics endpoint
The system SHALL expose an authenticated read-only endpoint `GET /api/v1/agents/stats` that returns aggregated Agent statistics for the caller's visible scope, so the dashboard never derives statistics from a single page of the list endpoint.

The scope MUST match the existing list endpoint: a non-admin user sees only Agents with `owner_id` equal to their own user id, and an admin sees every non-deleted Agent.

The response envelope `data` MUST contain `agent_total`, `agent_running`, `agent_enabled`, `enabled_percent`, `turn_total`, `status_counts`, and `recent_agents`.

#### Scenario: Statistics are returned for the caller scope
- **WHEN** an authenticated user calls `GET /api/v1/agents/stats`
- **THEN** the system responds `200` with an envelope whose `data` contains every required field, and every count only includes Agents visible to that user

#### Scenario: Statistics route is not shadowed by the detail route
- **WHEN** a request is made to `GET /api/v1/agents/stats`
- **THEN** the response is the statistics payload with HTTP `200`, not a `404` Agent-not-found error

#### Scenario: Unauthenticated request is rejected
- **WHEN** a request without a valid bearer token calls `GET /api/v1/agents/stats`
- **THEN** the system rejects it with an authentication error and returns no statistics

#### Scenario: Empty account
- **WHEN** the caller owns no Agent
- **THEN** the response returns `agent_total = 0`, `agent_running = 0`, `agent_enabled = 0`, `enabled_percent = 0`, `turn_total = 0`, an empty `recent_agents` list, and every `status_counts` key present with value `0`

### Requirement: Running agent definition follows runtime eligibility
`agent_running` SHALL count Agents that are eligible to serve published turns, defined as not soft-deleted, `status != 'archived'`, `enabled = 1`, and `published_version IS NOT NULL`. The edit-time `status` value MUST NOT be used to decide whether an Agent is running.

#### Scenario: Edited-published agent still counts as running
- **WHEN** an Agent has been published, `enabled = 1`, and `status = 'draft'` because it was re-edited
- **THEN** it is included in `agent_running`

#### Scenario: Draft-only agent does not count as running
- **WHEN** an Agent has `published_version = null`
- **THEN** it is excluded from `agent_running`

#### Scenario: Disabled agent does not count as running
- **WHEN** an Agent has `published_version` set but `enabled = 0`
- **THEN** it is excluded from both `agent_running` and `agent_enabled`

### Requirement: Aggregate counts are computed on the full scope
Counts SHALL be computed over the full visible scope, not over a single page of results. `enabled_percent` SHALL be `round(agent_enabled / agent_total * 100)` and MUST be `0` when `agent_total` is `0`. `status_counts` SHALL always contain the keys `draft`, `published`, and `archived`.

#### Scenario: Counts exceed the list page size
- **WHEN** the caller owns more Agents than the list endpoint's page size, and more than one page of them is published and enabled
- **THEN** `agent_total` and `agent_running` reflect the full totals rather than the page size

#### Scenario: Percentage rounding
- **WHEN** 8 of 12 visible Agents are enabled
- **THEN** `enabled_percent` is `67`

#### Scenario: Archived agents are excluded
- **WHEN** an Agent has `status = 'archived'`
- **THEN** it is excluded from `agent_total`, `agent_running`, `agent_enabled`, and `enabled_percent`, and it is still represented in the `status_counts.archived` key when not deleted

### Requirement: Recent agents are ordered by recency with per-agent turn counts
`recent_agents` SHALL contain at most 5 visible, non-archived, non-deleted Agents ordered by `updated_at` descending with `agent_id` ascending as a stable tiebreaker. Each entry MUST include `agent_id`, `name`, `description`, `status`, `enabled`, `published_version`, `updated_at`, and `turn_count`.

`turn_count` MUST be that Agent's total persisted Turn count and MUST be `0` for an Agent with no Turns.

#### Scenario: Most recently updated agents are returned first
- **WHEN** the caller has Agents with different `updated_at` values
- **THEN** `recent_agents` lists them from newest to oldest and contains no more than 5 entries

#### Scenario: Per-agent turn counts
- **WHEN** two returned Agents have 42 and 0 persisted Turns respectively
- **THEN** their entries report `turn_count` as `42` and `0`

#### Scenario: Archived agents are not recent
- **WHEN** an archived Agent has the newest `updated_at`
- **THEN** it does not appear in `recent_agents`

### Requirement: Turn aggregation is owned by the sessions module
The agents module SHALL obtain Turn counts through `boagent.modules.shared.PublicSessionsCapability` rather than querying Turn tables directly. The sessions capability SHALL provide a total count for the caller-supplied Agent scope and a per-Agent breakdown in a single grouped query.

#### Scenario: Cross-module access goes through the shared port
- **WHEN** the statistics use case needs Turn counts
- **THEN** the agents application layer calls `PublicSessionsCapability` and does not import any sessions infrastructure, repository, or ORM type

#### Scenario: Per-agent breakdown uses one grouped query
- **WHEN** the statistics use case requests `turn_count` for several Agents
- **THEN** the sessions capability issues one grouped count query instead of one query per Agent

#### Scenario: Empty scope short-circuits
- **WHEN** the caller has no visible Agents
- **THEN** no Turn aggregation query is executed and `turn_total` is `0`

### Requirement: Dashboard page renders only real statistics
The dashboard page at `/` SHALL render every statistic value from the statistics endpoint and MUST NOT render placeholder, sample, or hard-coded numbers. It SHALL display an Agent total card, an enabled-Agent card, a total-turn card, and a running-Agent card that visualizes `agent_running / agent_total` in a progress ring. It SHALL display a "recent agents" section listing `recent_agents` with each Agent's real `turn_count`.

#### Scenario: Values come from the endpoint
- **WHEN** the dashboard finishes loading
- **THEN** the displayed totals equal the endpoint's `agent_total`, `agent_enabled`, `turn_total`, and `agent_running`, and each recent Agent card shows that Agent's `turn_count`

#### Scenario: No placeholder data remains
- **WHEN** the dashboard source is inspected
- **THEN** it contains no hard-coded series constant, no fabricated model percentages, and no fixed call count

#### Scenario: Empty state
- **WHEN** the endpoint reports `agent_total = 0`
- **THEN** the statistic cards render zero values and the recent section shows an empty-state prompt with a create action

### Requirement: Dashboard loading, error, and retry states
The dashboard SHALL show a loading state before statistics arrive, SHALL show an accessible error message with a retry action when the request fails, and SHALL render the real values after a successful retry.

#### Scenario: Loading state
- **WHEN** the statistics request is in flight
- **THEN** the statistic cards indicate loading instead of displaying a premature zero

#### Scenario: Error state with retry
- **WHEN** the statistics request fails
- **THEN** the page shows an alert with a retry control, and activating retry re-requests the statistics

#### Scenario: Values update after retry
- **WHEN** a retry succeeds and returns a different `agent_total` than any previous attempt
- **THEN** the displayed value updates to the new total

