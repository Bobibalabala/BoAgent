## 1. Common helpers

- [x] 1.1 Add `backend/boagent/core/common/` with `ids.py` (`new_id` via `uuid.uuid4()`, optional prefix, `hyphenated`, `length`) and `clock.py` (`current_date`, `current_time`, `now_iso`, `now_ms`, `now_ns`)
- [x] 1.2 Switch envelope `timestamp` in `responses.py` to `now_iso()`

## 2. Tests and docs

- [x] 2.1 Tests: `new_id` default / prefix / no hyphen / `length=12` / `length=24` / too-small `length` / invalid prefix; date/time/iso/ms/ns shapes; `/health` timestamp still ISO
- [x] 2.2 Write `backend/boagent/core/common/common.md`; add `common/` to `docs/architecture.md`; update ID convention in `docs/stack.md`
