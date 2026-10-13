## 1. Backend data model and API contract

- [x] 1.1 Add nullable `release_note` (maximum 500 characters) to the `boagent_agent_published` ORM/schema and the repository's database initialization or migration path, preserving null compatibility for existing rows.
- [x] 1.2 Add the publish request schema with optional `release_note`, update the publish route to parse it, and include `release_note` in publish/version-list/version-detail responses.
- [x] 1.3 Update `AgentService.apublish()` to normalize blank notes to null, reject notes over 500 characters, require `agent.status == 'draft'` before creating a record, and persist the note without adding it to the runtime snapshot.

## 2. Backend verification

- [x] 2.1 Add service tests for publishing with a trimmed note, no note, blank note, overlong note, and historical note immutability.
- [x] 2.2 Add service or router tests proving `published` and `archived` Agents cannot publish and that failed state validation leaves the current pointer and version history unchanged.
- [x] 2.3 Update Agent publishing API/table documentation with the request field, response field, nullable historical behavior, draft-only rule, and conflict/validation behavior.
- [x] 2.4 Run the required backend import check and non-integration test suite, fixing any regressions.

## 3. Frontend publishing workflow

- [x] 3.1 Extend `VersionPanel` props and its editor call site to receive the current Agent status and enable publishing only for `draft` Agents, with an accessible explanation for disabled states.
- [x] 3.2 Replace immediate publish-on-click with a confirmation dialog containing an optional 500-character release-note textarea, cancel/confirm actions, loading state, and validation feedback.
- [x] 3.3 Submit `release_note` through the existing agent service/types and render each version's note (or an explicit no-note state) in the version history.
- [x] 3.4 Update frontend component/service/type tests for draft-only controls, non-draft blocking, confirmation cancellation, note submission, note validation, and history display.
- [x] 3.5 Run the frontend type check, targeted tests, and production build to verify the publishing workflow.

## 4. Cross-cutting validation

- [x] 4.1 Verify API, table, frontend behavior, and tests align with the `agent-publishing-versioning` change specification, including unchanged rollback and published runtime semantics.
