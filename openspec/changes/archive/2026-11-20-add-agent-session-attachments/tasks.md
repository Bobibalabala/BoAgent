## 1. Formal Turn Attachment Metadata and Redis Staging

- [x] 1.1 Keep the single nullable JSON `attachments` field on `boagent_turns`; remove attachment asset/reference SQL models and all related migrations/imports/docs.
- [x] 1.2 Persist per-turn metadata snapshots with file ID, display name, validated MIME, size, S3 object key, and original block index; do not store bytes or extracted full text in SQL.
- [x] 1.3 Resolve new uploads from Redis pending metadata and reused files from same-session Turn JSON; validate owner, Agent, Session, object key and scope.
- [x] 1.4 Build session detail attachment response from Turn JSON while omitting object keys; support authorized preview after Redis pending metadata expires.
- [x] 1.5 Add tests for Turn attachment JSON, reused object without duplicate S3 upload, cross-owner/session rejection, ordered block metadata, and history-window reads.
- [x] 1.6 Define shared Redis session/turn/message JSON schema for formal and Debug sessions; store attachments on their originating user message/turn, not as session-only pending history.
- [x] 1.7 Stage published turns to Redis before SQL UoW commit; mark the Redis mirror persisted only after successful commit, and log commit failures without writing a failed database state.
- [x] 1.8 Keep published Session history APIs backed by committed SQL turns; never expose Redis-only staged turns as persisted history.

## 2. Redis Debug and S3 Lifecycle

- [x] 2.1 Store debug session, turn history, query/answer and attachment snapshots as JSON in Redis with owner/Agent scoping and refreshed session TTL; store no debug state in SQL.
- [x] 2.2 Store Debug attachments under `debug-sessions/{session_id}/attachments/{file_id}` and published attachments under `sessions/{session_id}/attachments/{file_id}`.
- [x] 2.3 Do not set S3 object expiry or register an application cleanup index; published Session soft-delete and Debug reset/TTL must not delete S3 objects.
- [x] 2.4 Remove the cleanup worker and lifespan task; retain Redis TTL only for pending metadata and conversation state.
- [x] 2.5 Test attachment uploads, published Session deletion and Debug reset without S3 deletion or expiry-index writes.

## 3. Ordered Multimodal Execution

- [x] 3.1 Preserve plain-string HumanMessage compatibility and add ordered text/image LangChain blocks.
- [x] 3.2 Accept validated ordered `blocks` requests (with legacy text-only compatibility), authorize file IDs and preserve block indexes through query, Turn attachments JSON/Redis and runtime context.
- [x] 3.3 Load current and recent-window file contents only; apply UTF-8 text and image size/pixel limits and never fetch arbitrary URLs.
- [x] 3.4 Convert images via LangChain standard image_url/data URL blocks; normalize downstream unsupported-image errors safely.
- [x] 3.5 Test schema validation, text-only regression, interleaved text/file/image order, model block serialization, limits and safe failures.

## 4. Frontend

- [x] 4.1 Define upload/content APIs and metadata types for formal and Redis debug sessions.
- [x] 4.2 Implement shared composer states for upload progress/error/retry/removal, five-item limit and attachment-only send.
- [x] 4.3 Render formal turn attachments from Session detail JSON and Redis debug history; load image previews through authenticated content requests.
- [x] 4.4 Test upload/session ID reuse, removal, sixth-file rejection, attachment-only turns, debug reset and history restore.
- [ ] 4.5 Verify desktop/narrow layouts, long filenames, upload and preview failure states.

## 5. Documentation and Verification

- [x] 5.1 Synchronize proposal specs, backend table/API docs, Redis schema docs and frontend API behavior with unified Redis messages and distinct Debug S3 lifecycle.
- [x] 5.2 Run backend import checks and all non-integration tests using `backend/.venv/bin/python`.
- [x] 5.3 Run full frontend tests and production build.
- [ ] 5.4 Validate Alembic upgrade/downgrade chain, private S3 access, owner isolation, no application-driven S3 deletion, and no client-controlled keys or permanent URLs.
