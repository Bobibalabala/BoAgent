## 1. Database and backend model

- [x] 1.1 Add the non-null `enabled` column to `AgentORM` with the existing model-directory boolean convention and default enabled behavior.
- [x] 1.2 Create an Alembic migration that adds `enabled`, initializes existing Agent rows to enabled, updates the visible index if needed, and supports downgrade.
- [x] 1.3 Update Agent table documentation with the new column, default, index considerations, and independent state semantics.

## 2. Backend application and API

- [x] 2.1 Set `enabled = true` when creating an Agent and when duplicating an Agent, regardless of the source state.
- [x] 2.2 Add `AgentService.aset_enabled` with ownership/admin authorization, not-found handling, timestamp updates, and explicit target state.
- [x] 2.3 Set `enabled = false` during soft deletion while preserving enable state for ordinary updates and archive operations.
- [x] 2.4 Add authenticated enable and disable routes and include `enabled` in Agent request/response conversion as appropriate.
- [x] 2.5 Update Agent API documentation with the field and action endpoint contracts.

## 3. Backend tests

- [x] 3.1 Extend Agent service fixtures and tests to cover default enabled creation, duplication of disabled Agents, toggling, authorization, and soft-delete disabling.
- [x] 3.2 Add router tests for enable and disable success responses and unauthorized ownership behavior.
- [x] 3.3 Update repository/ORM fixtures and run the Agent backend test suite plus the required import check.

## 4. Frontend API and UI

- [x] 4.1 Add `enabled` to Agent TypeScript types and implement `agentService.setEnabled` using the enable/disable action endpoints.
- [x] 4.2 Add an accessible Switch to Agent card and table views, showing enabled state without conflating it with the lifecycle badge.
- [x] 4.3 Handle pending and failed toggle requests without allowing duplicate actions, restore the previous value on failure, and refresh server state on success.
- [x] 4.4 Keep disabled Agents visible in the management list and preserve existing edit, duplicate, archive, and delete behavior.

## 5. Frontend tests and verification

- [x] 5.1 Update Agent service and list fixtures/tests for the enabled field and endpoint selection.
- [x] 5.2 Add UI tests for rendering the switch, successful enable/disable actions, and rollback/error feedback.
- [x] 5.3 Run the frontend test suite and build/type checks, then verify OpenSpec requirements against the completed implementation.
