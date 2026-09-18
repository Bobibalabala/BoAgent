## Why

ID 格式和「现在几点」是全站约定，调用方不该各自 `import uuid` / `datetime` 再拼一遍。模块马上要写主键和 `created_at`，需要一个集中入口，否则每种表各写一套。

## What Changes

- 在 `backend/boagent/core/common/` 放通用工具：一类一个 `.py`，本轮落地 `ids.py`、`clock.py`。
- ID：只提供 `new_id(prefix=None, *, hyphenated=True, length=None)`。熵来自 `uuid.uuid4()`。`length` 为含前缀的总长度，**允许 12、24 等短码**（拼 `uuid4().hex`，不够再取下一个 UUID）。不传 `length` 时才输出完整 UUID 字符串。`hyphenated` 仅在此时生效。
- 时间（UTC）：`current_date()`、`current_time()`、`now_iso()`、`now_ms()`、`now_ns()`。调用方不直连 `datetime`。
- `http/responses.py` 的信封时间改为调用 `now_iso()`。
- 更新 `docs/architecture.md`、`docs/stack.md` 与 `core/common/common.md`。
- **不做** `is_id` / `parse_id` / `require_id`、request_id 中间件、业务模块、`utils/`。

## Capabilities

### New Capabilities

- `common-helpers`: `core/common` 通用工具目录；ID 生成与时钟函数。

### Modified Capabilities

- （无）信封时间仍是 UTC ISO，只换实现来源。

## Impact

- 代码：新建 `backend/boagent/core/common/`；`backend/boagent/core/http/responses.py` 改用 `now_iso()`。
- 文档：`docs/architecture.md`、`docs/stack.md`、`backend/boagent/core/common/common.md`。
- 测试：`backend/tests/core/common/`。
- 后续模块主键、`request_id` 都调用 `new_id`，不再在业务里 `import uuid`。
