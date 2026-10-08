## 1. Database and persistence

- [x] 1.1 Add nullable `published_version` to `AgentORM` and create `AgentPublishedORM` with `version_id`, `agent_id`, integer `version`, JSON `snapshot`, `published_by`, and `published_at`.
- [x] 1.2 Add Alembic migration for the pointer, published table, `(agent_id, version)` unique constraint, and lookup indexes.
- [x] 1.3 Add async published-version repository operations for insert, lookup by Agent/version ID, max version, and descending list; keep transaction ownership in the service/UoW.
- [x] 1.4 Ensure Agent duplication starts with null `published_version`, and editing does not clear the active pointer.

## 2. Publish and rollback application flows

- [x] 2.1 Define and validate the Route A snapshot schema from Agent editable fields, excluding credentials and unsupported runtime resource bindings.
- [x] 2.2 Implement spec generation from a snapshot by resolving model details through `model_id`, preserving the existing draft spec payload shape and atomic file replacement.
- [x] 2.3 Implement publish orchestration: validate Agent/model, allocate the next per-Agent integer version, persist immutable record, materialize published spec, then update `published_version` and status.
- [x] 2.4 Handle materialization failure without changing the active pointer or published spec, while retaining the inserted version record and returning a stable publication error.
- [x] 2.5 Implement rollback-to-draft from a version belonging to the Agent; update editable fields and draft spec while preserving the current published pointer and file.
- [x] 2.6 Add version list/detail application operations with ownership checks and secret-free responses.

## 3. API and execution behavior

- [x] 3.1 Add request/response schemas and authenticated publish, version list/detail, and `POST /{agent_id}/rollback` routes.
- [x] 3.2 Update stream route to require `enabled = true` and non-null `published_version`, always load published spec, and not require `status = published`.
- [x] 3.3 Update debug route to load draft spec and bypass enabled/published-version checks; reject draft selection on normal stream.
- [x] 3.4 Update Agent response schemas and frontend API client types/services for published version metadata and rollback request.

## 4. Web UI and documentation

- [x] 4.1 Add publish action and display current published version/dirty draft state in Agent editor and Agent list as appropriate.
- [x] 4.2 Add version history display and rollback-to-draft confirmation/result feedback without implying rollback changes the live version.
- [x] 4.3 Update `docs/modules/agents/tables.md` and `docs/modules/agents/api.md` for schema, publish, versions, rollback, and debug/stream eligibility semantics.

## 5. Tests and verification

- [x] 5.1 Add repository/service tests for version numbering, snapshot immutability, failed materialization, pointer preservation, rollback ownership, and re-publish after rollback.
- [x] 5.2 Add API tests for authorization, validation errors, version list/detail, and rollback payload behavior.
- [x] 5.3 Add execution route tests proving debug ignores enabled, stream requires enabled and published pointer, draft status remains streamable, and stream never loads draft spec.
- [x] 5.4 Add frontend tests for publishing state, version history, and rollback-to-draft UX.
- [x] 5.5 Run backend import checks and non-integration tests; run frontend checks/tests and OpenSpec validation.
