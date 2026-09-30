## 1. Finalize Account Policy and Module Documentation

- [x] 1.1 Resolve initial account status, default role, administrator bootstrap, registration auto-login, and role-authorization scope; update design/spec accordingly
- [x] 1.2 Finalize `docs/modules/users/tables.md` and `docs/modules/users/api.md` to match selected status and route policies
- [x] 1.3 Add users module design notes; create `PublicUsersCapability` and export through `modules/shared.py` only if an actual cross-module caller requires it

## 2. Establish ORM and HTTP Prerequisites

- [x] 2.1 Add a shared SQLAlchemy Declarative Base/metadata entry point without placing business tables in core
- [x] 2.2 Add minimal Alembic configuration and environment wiring that imports shared metadata and users models without introducing a core-to-modules dependency
- [x] 2.3 Add core `UnauthorizedError` (40100) and `ForbiddenError` (40300), and synchronize `core/http/http.md`
- [x] 2.4 Wire request-level UoW lifecycle and expose its session to module presentation dependencies; test commit/rollback/close paths

## 3. Persist User Accounts

- [x] 3.1 Add users infrastructure ORM with user_id, normalized identifiers, password hash, nickname, role, status, timestamps, and soft deletion
- [x] 3.2 Add async repository lookups for user_id, username, email, duplicates, and enabled non-deleted account resolution
- [x] 3.3 Add Alembic migration for users table, primary key, unique username/email constraints, and only query-justified indexes
- [x] 3.4 Test repository constraints, nullable email, normalized uniqueness, timestamps, and retained identifiers after soft deletion

## 4. Implement Registration and Login Use Cases

- [x] 4.1 Add users presentation schemas/dependencies and application service for register, username login, and current-user lookup
- [x] 4.2 Normalize username/email; default nickname; hash password; assign role=user/status=1 server-side; translate unique races to stable conflict errors
- [x] 4.3 Reuse core password/JWT functions and return only public user fields; registration must not issue a token
- [x] 4.4 Add tests for registration defaults, successful/failed login, duplicate identifiers, disabled and soft-deleted accounts

## 5. Integrate HTTP Authentication and Authorization

- [x] 5.1 Implement `core/http/deps.py` to parse Bearer JWT and map missing/invalid/expired tokens to unified 401
- [x] 5.2 Add public register/login and authenticated `/me` routes using project response envelopes
- [x] 5.3 Add a reusable users presentation role guard that loads current server-side role; do not add role management API or put role in JWT
- [x] 5.4 Register users router in `main.py`, preserving public health/register/login routes
- [x] 5.5 Test HTTP success, validation/conflict/auth failures, status/soft delete behavior, role guard behavior, and absence of credential leakage

## 6. Verify and Synchronize

- [x] 6.1 Verify Alembic metadata detection and migration upgrade/downgrade with SQLite
- [x] 6.2 Run backend import and project code checks
- [x] 6.3 Run all relevant user-auth tests and align module docs with verified API/schema/index behavior
- [x] 6.4 Run strict OpenSpec validation and verify implementation against this change
