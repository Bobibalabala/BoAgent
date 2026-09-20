# Implementation Tasks

## Phase 1: Core Implementation

- [x] Implement DatabaseManager class in `backend/boagent/core/db/session.py` (singleton pattern, startup/shutdown, auto-detect DB type, connection pool config)
- [x] Implement UnitOfWork class in `backend/boagent/core/db/unit_of_work.py` (context manager, auto commit/rollback, ensure session close)
- [x] Implement BaseRepository class in `backend/boagent/core/db/repository.py` (generic type, standard CRUD methods, no commit calls)
- [x] Update `backend/boagent/core/db/__init__.py` to export DatabaseManager, UnitOfWork, BaseRepository

## Phase 2: Integration

- [x] Integrate DatabaseManager in `backend/boagent/main.py` (add startup/shutdown hooks)

## Phase 3: Documentation

- [x] Add database operation rules section to `.cursor/rules/backend.mdc` (BaseRepository usage, allowed/prohibited operations, multi-table strategies, CQRS pattern)
- [x] Add database operation prompts to `CLAUDE.md` (reference to backend.mdc and db.md, synchronization requirement)

## Phase 4: Validation

- [x] Run import checks with `python3 scripts/check_imports.py` (verify no import errors)
- [x] Verify consistency across db.md, backend.mdc, and CLAUDE.md (compare规范 content)

---

## Detailed Task Notes

### Task: Implement DatabaseManager class
**File**: `backend/boagent/core/db/session.py`

**Requirements**:
- Singleton pattern with `_instance` class variable and `get_instance()` class method
- `__init__(self, database_url: str | None = None)` stores URL but doesn't create engine yet
- `startup(self)` method:
  - Read from settings if database_url not provided
  - Detect database type from URL prefix (sqlite/mysql/postgresql)
  - SQLite: `poolclass=None`, `connect_args={"check_same_thread": False}`
  - MySQL/PostgreSQL: `pool_size=5`, `max_overflow=10`, `pool_timeout=30`, `pool_recycle=3600`, `pool_pre_ping=True`
  - Create sessionmaker with `expire_on_commit=False`
- `shutdown(self)` disposes engine
- `get_engine(self)` raises RuntimeError if not started
- `create_session(self)` raises RuntimeError if not started

### Task: Implement UnitOfWork class
**File**: `backend/boagent/core/db/unit_of_work.py`

**Requirements**:
- Import DatabaseManager from session.py
- `session: Session | None` instance variable
- `__enter__(self)` creates session via DatabaseManager.get_instance().create_session()
- `__exit__(self, exc_type, exc_val, exc_tb)` commits if no exception, rollbacks if exception, always closes
- `commit(self)` and `rollback(self)` for manual control

### Task: Implement BaseRepository class
**File**: `backend/boagent/core/db/repository.py`

**Requirements**:
- Generic[T] class with session and model in constructor
- Methods: get_by_id, save (with flush), delete, delete_by_id, exists, list_by_ids, list_all, count
- NO method should call session.commit() or session.rollback()
- Use select() for queries, session.get() for by-id lookups

### Task: Update __init__.py
**File**: `backend/boagent/core/db/__init__.py`

**Requirements**:
- Import and export DatabaseManager, UnitOfWork, BaseRepository
- Define __all__ list

### Task: Integrate in main.py
**File**: `backend/boagent/main.py`

**Requirements**:
- Import DatabaseManager
- In startup event: call DatabaseManager.get_instance().startup() and log
- In shutdown event: call DatabaseManager.get_instance().shutdown() and log

### Task: Add rules to backend.mdc
**File**: `.cursor/rules/backend.mdc`

**Requirements**:
- Add "## 数据库操作" section with subsections:
  - BaseRepository 使用 (how to inherit, example)
  - 允许的操作 (list of allowed operations)
  - 禁止的操作 (raw SQL, cross-table JOIN in repos, commit calls, etc.)
  - 多表操作策略 (Service composing repos, with example)
  - 仓储职责边界 (what repos do/don't do)
  - CQRS 模式 (write through repos, read can JOIN)
- Keep consistent with db.md content

### Task: Add prompts to CLAUDE.md
**File**: `CLAUDE.md`

**Requirements**:
- Add paragraph about database operation rules (reference backend.mdc and db.md)
- Add synchronization requirement in 文档 section: "数据库操作规范只维护 `db.md`。`backend.mdc` 与 `CLAUDE.md` 的对应章节需要同步。改一处必须改三处。"
- Entering context creates Session
- Exiting without exception commits transaction
- Exiting with exception rolls back transaction
- Session is always closed regardless of success/failure
- Multiple repositories can share same UnitOfWork session

---

### Task 1.3: Implement BaseRepository class
**File**: `backend/boagent/core/db/repository.py`

**Requirements**:
- Import `Generic`, `TypeVar`, `Type`, `Sequence` from typing
- Import `Session` from sqlalchemy.orm
- Import `select`, `func`, `delete` from sqlalchemy
- Define `T = TypeVar('T')`
- Create `BaseRepository(Generic[T])` class
- Add `__init__(self, session: Session, model: Type[T])` constructor
- Implement methods (all should NOT call commit/rollback):
  - `get_by_id(self, id: str) -> T | None` - use `session.get()`
  - `save(self, entity: T) -> T` - use `session.add()` + `session.flush()`, return entity
  - `delete(self, entity: T) -> None` - use `session.delete()`
  - `delete_by_id(self, id: str) -> bool` - get entity then delete, return success
  - `exists(self, id: str) -> bool` - check if get_by_id returns result
  - `list_by_ids(self, ids: Sequence[str]) -> list[T]` - use select with `where(id.in_(ids))`
  - `list_all(self, limit: int | None = None) -> list[T]` - use select with optional limit
  - `count(self) -> int` - use `select(func.count()).select_from(model)`
- Add comprehensive docstrings for all methods
- Add proper type hints

**Validation**:
- `get_by_id()` returns entity if exists, None otherwise
- `save()` flushes and entity.id is available after save
- `delete()` marks entity for deletion
- `delete_by_id()` returns True if deleted, False if not found
- `exists()` returns correct boolean
- `list_by_ids()` returns matching entities
- `list_all()` respects limit parameter
- `count()` returns total count
- No method calls `session.commit()` or `session.rollback()`

---

### Task 1.4: Update __init__.py exports
**File**: `backend/boagent/core/db/__init__.py`

**Requirements**:
- Import `DatabaseManager` from `.session`
- Import `UnitOfWork` from `.unit_of_work`
- Import `BaseRepository` from `.repository`
- Define `__all__` list with exported names
- Add module docstring explaining what's exported

**Validation**:
- Can import `DatabaseManager` from `boagent.core.db`
- Can import `UnitOfWork` from `boagent.core.db`
- Can import `BaseRepository` from `boagent.core.db`

---

## Phase 2: Integration

### Task 2.1: Integrate DatabaseManager in main.py
**File**: `backend/boagent/main.py`

**Requirements**:
- Import `DatabaseManager` from `boagent.core.db`
- Add `startup()` function or update existing startup event:
  - Call `DatabaseManager.get_instance().startup()`
  - Log successful initialization
- Add `shutdown()` function or update existing shutdown event:
  - Call `DatabaseManager.get_instance().shutdown()`
  - Log successful shutdown
- Register with FastAPI app events

**Validation**:
- Application starts without errors
- Database connection pool is initialized on startup
- Connections are released on shutdown
- Logs show database lifecycle events

---

## Phase 3: Documentation

### Task 3.1: Add database operation rules to backend.mdc
**File**: `.cursor/rules/backend.mdc`

**Requirements**:
- Add new section "## 数据库操作" after existing sections
- Add subsections:
  - "### BaseRepository 使用" - how to inherit and add custom methods, with example
  - "### 允许的操作" - list of allowed operations (get_by_id, save, delete, select queries, etc.)
  - "### 禁止的操作" - list with explanations (raw SQL text(), cross-table JOIN in repos, calling commit, calling other repos, business logic in repos)
  - "### 多表操作策略" - Service composing multiple repos, with code example
  - "### 仓储职责边界" - what repos are responsible for and what they must NOT do
  - "### CQRS 模式" - write through repos, read can JOIN directly, with QueryService example
- Include concrete code examples for each subsection
- Keep content consistent with `db.md`

**Validation**:
- Section appears in backend.mdc after other sections
- All subsections are present and complete
- Code examples are syntactically correct
- Content matches规范 in db.md

---

### Task 3.2: Add database operation prompts to CLAUDE.md
**File**: `CLAUDE.md`

**Requirements**:
- In "代码规范" or "文档" section, add paragraph about database operations
- Content should include:
  - Statement that database operations must follow documented rules
  - Reference to `.cursor/rules/backend.mdc` database operation section
  - Reference to `backend/boagent/core/db/db.md` for design details
- In "文档" section, add synchronization requirement:
  - "数据库操作规范只维护 `db.md`。`backend.mdc` 与 `CLAUDE.md` 的对应章节需要同步。改一处必须改三处。"

**Validation**:
- Database operation guidance appears in CLAUDE.md
- References to backend.mdc and db.md are correct
- Synchronization requirement is明确 stated
- Wording is clear and actionable

---

## Phase 4: Validation

### Task 4.1: Run import checks
**Command**: `python3 scripts/check_imports.py`

**Requirements**:
- All imports in core/db resolve correctly
- No circular import issues
- Exit code 0 (pass)

**Validation**:
- Script completes without errors
- No ❌ error messages
- Configuration validation warnings (if any) can be ignored

---

### Task 4.2: Verify规范 consistency
**Manual verification**

**Requirements**:
- Compare allowed/prohibited operations across:
  - `backend/boagent/core/db/db.md` - "数据库操作规范" section
  - `.cursor/rules/backend.mdc` - "数据库操作" section
  - `CLAUDE.md` - database operation guidance
- Ensure multi-table operation strategy is consistent
- Ensure CQRS guidance is consistent

**Validation**:
- All three documents state same allowed operations
- All three documents state same prohibited operations
- Multi-table strategy descriptions match
- No conflicting guidance found

---

## Dependencies

```
Phase 1 (Core Implementation)
  ├─ Task 1.1 (DatabaseManager)
  ├─ Task 1.2 (UnitOfWork) → depends on 1.1
  ├─ Task 1.3 (BaseRepository)
  └─ Task 1.4 (__init__.py) → depends on 1.1, 1.2, 1.3

Phase 2 (Integration)
  └─ Task 2.1 (main.py) → depends on Phase 1

Phase 3 (Documentation)
  ├─ Task 3.1 (backend.mdc)
  └─ Task 3.2 (CLAUDE.md)

Phase 4 (Validation)
  ├─ Task 4.1 (import checks) → depends on Phase 1, Phase 2
  └─ Task 4.2 (consistency) → depends on Phase 3
```

## Estimated Effort

- Phase 1: ~2-3 hours (core implementation)
- Phase 2: ~30 minutes (integration)
- Phase 3: ~1-2 hours (documentation)
- Phase 4: ~30 minutes (validation)

**Total**: ~4-6 hours
