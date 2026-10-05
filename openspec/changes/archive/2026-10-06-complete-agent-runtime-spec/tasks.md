## 1. Runtime spec payload

- [x] 1.1 Extend the canonical Agent spec payload so `agent_info` includes the persisted `agent_type`, rejecting blank values instead of inferring a default.
- [x] 1.2 Extend the canonical model payload with `base_url` and an `api_key` field containing the existing encrypted `api_key_ciphertext` value, preserving `null` when no model or key exists.
- [x] 1.3 Ensure spec generation copies ciphertext without decrypting or re-encrypting it, and keeps credentials out of logs and exception messages.

## 2. Persistence and lifecycle integration

- [x] 2.1 Update all Agent spec write paths (create, update, duplicate, startup rebuild) to use the complete canonical payload while preserving atomic replacement and existing lifecycle behavior.
- [x] 2.2 Verify temporary-file and failure paths never write decrypted API Keys and continue to leave no partial target JSON.

## 3. Tests

- [x] 3.1 Update existing spec storage fixtures and assertions for `agent_info.agent_type`, `model.base_url`, and encrypted `model.api_key`.
- [x] 3.2 Add coverage for missing model, missing API Key, and blank/invalid Agent type behavior.
- [x] 3.3 Add coverage proving the stored ciphertext is copied byte-for-byte and plaintext is absent from serialized output and diagnostics.
- [x] 3.4 Run the backend import check and all non-integration backend tests, fixing regressions related to the changed spec contract.

## 4. Documentation and contract synchronization

- [x] 4.1 Update `docs/modules/agents/api.md` with the new spec fields and explicit encrypted API Key handling rules.
- [x] 4.2 Synchronize the archived/current runtime spec documentation and change artifacts so the canonical payload and security constraints are consistent.
