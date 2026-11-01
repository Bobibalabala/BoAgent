## 1. Skill Materialization Service

- [x] 1.1 Add configuration for a persistent local Skill root and define safe `<root>/<skill_id>/<relative_path>` layout helpers.
- [x] 1.2 Implement per-Skill staging download from the database manifest using the Skills-owned storage client; validate manifest paths, file count/size, and regular-file containment before replacement.
- [x] 1.3 Implement atomic directory replacement, staging cleanup on failure, and safe deletion of one Skill's local directory.
- [x] 1.4 Add full synchronization that enumerates eligible Skill records and manifests, materializes each Skill, and removes stale local directories only after all materializations succeed.
- [x] 1.5 Expose startup synchronization and per-Skill materialize/delete operations through the Skills module capability boundary and `modules.shared`.

## 2. Application Startup and Skill Management Integration

- [x] 2.1 Invoke full Skill synchronization during FastAPI lifespan after database and storage dependencies are ready and before the application begins serving; propagate failure to abort startup.
- [x] 2.2 Trigger full per-Skill rematerialization after successful Skill creation and file create/update/delete operations.
- [x] 2.3 Remove local materialization after successful Skill deletion, with failures surfaced and logged without affecting unrelated directories.
- [x] 2.4 Add tests for full startup sync, stale cleanup, atomic failure preservation, and Skill management lifecycle updates/deletion.

## 3. Agent Workspace Read-Only Skill Access

- [x] 3.1 Extend workspace runtime construction to accept only the current Agent's authorized materialized Skill directories, keeping the central Skill root inaccessible.
- [x] 3.2 Implement `/skills/<skill_id>/...` listing, glob/search, and read behavior against real local files with normalized-path and resolved-root containment checks.
- [x] 3.3 Reject write/edit operations in the Skill namespace while preserving existing Session workspace read/write behavior; apply the same policy to React tools and Planning middleware.
- [x] 3.4 Pass Skill binding IDs from the selected runtime spec through execution assembly to workspace construction; reject missing or invalid local materializations with stable errors.
- [x] 3.5 Add tests for bound Skill discovery/read, unbound Skill denial, traversal/symlink denial, Skill write/edit denial, and ordinary workspace writes.
- [x] 3.6 Add concise Agent instructions describing `/skills/` discovery and reading `SKILL.md` before using a relevant Skill.

## 5. Decouple Skills from Session Workspace and Add Metadata Catalog

- [x] 5.1 Make `SKILL.md` frontmatter the authoritative source for Skill `name` and `description`; synchronize indexed metadata on create and `SKILL.md` update.
- [x] 5.2 Add Skill metadata capability and generate spec entries containing `skill_id`, `name`, `description`, and `/skills/<skill_id>/SKILL.md`.
- [x] 5.3 Refactor workspace construction so bound Skill roots are available regardless of `workspace_enabled`, while the same existing file tools expose ordinary read/write workspace only when enabled.
- [x] 5.4 Add an empty/rejecting default backend for Skill-only Agents and preserve Skill path read-only and containment protections.
- [x] 5.5 Update draft and published context prompts with the compact Skill catalog and progressive-loading instructions without injecting Skill contents.
- [x] 5.6 Add tests for Skill-only access, combined Skill/workspace access, metadata synchronization, spec catalog entries, and explicit instructions paths.

## 6. Verification

- [x] 6.1 Update module/runtime documentation for independent Skill access, metadata indexing, and one-tool-set behavior.
- [x] 6.2 Run import checking, focused tests, and the full non-integration test suite.
- [x] 6.3 Verify OpenSpec status and diff formatting.
