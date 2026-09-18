## Context

`stack.md` 原写 ID 为 `{prefix}.{random_chars}`；信封时间为 UTC ISO，领域时间为毫秒整数。这些约定散落在调用方，容易各自 `import uuid` / `datetime`。`core/` 按能力分目录；通用工具集中放一个 `common/`，一类一个文件。

## Goals / Non-Goals

**Goals:**

- 调用方从 `boagent.core.common` 取 ID 和当前时间；业务代码不 `import uuid` / `datetime`。
- 一类工具一个 `.py`，本轮只有 `ids.py` 和 `clock.py`。
- 信封 `timestamp` 改走 `now_iso()`，格式不变。

**Non-Goals:**

- 不建 `utils/`，不把业务规则、HTTP、DB 放进 `common/`。
- 不实现 request_id 中间件；中间件落地时再调 `new_id('req')`。
- 不提供 `is_id` / `parse_id` / `require_id`。
- 不使用 `uuid.uuid1()` / `uuid3` / `uuid5`（非安全随机或可预测）。
- 不引入 nanoid 等第三方库。
- 不在 `__init__.py` 做星号再导出。

## Decisions

### 1. 一个 `core/common/`，按文件分类

目录是「通用工具」这一层横切能力；文件是类别：`ids.py`、`clock.py`。新增类别就加文件，并在 `common.md` 登记。调用：`from boagent.core.common.ids import new_id`。

备选：`core/ids/` + `core/clock/` 两个目录。弃用：都是无状态小函数，单独占目录过碎。

备选：一个 `utils.py` 全塞进去。弃用：类别会混在一起，难约束边界。

### 2. `ids.py` 只提供 `new_id`，随机段用标准库 UUID4

签名：`new_id(prefix: str | None = None, *, hyphenated: bool = True, length: int | None = None) -> str`。

熵一律来自 `uuid.uuid4()`（`os.urandom`），禁止 `uuid1` / `uuid3` / `uuid5`。输出长什么样由 `length` 决定：

| `length` | 行为 |
|----------|------|
| `None` | 完整 UUID4 字符串。`hyphenated=True` → 36 位带杠；`False` → 32 位 hex。有前缀则 `{prefix}.{uuid}` |
| 正整数 | **含前缀和点的总长度**，随机段为连续小写 hex（可拼接多个 `uuid4().hex`）。`hyphenated` 忽略。`new_id(length=12)` / `new_id(length=24)` 合法 |

前缀空串或含 `.` → `ValueError`。`length` 扣掉前缀和点后随机段长度 &lt; 1 → `ValueError`。

短码不再是完整 UUID 文本，只是用 UUID 库当安全随机源。hex 每位 4 bit：

| 随机段长度 | 熵 | 说明 |
|------------|----|------|
| 12 | 48 bit | 可碰撞，表必须唯一约束；适合短码，不适合无约束的超大表 |
| 24 | 96 bit | 一般主键够用 |
| 32（完整 hex UUID） | 122 bit 有效 | `length is None` 且 `hyphenated=False` |

有前缀时随机段更短：`new_id('agt', length=12)` 只有 8 位 hex（32 bit），更要靠唯一约束。

备选：短于 32 就报错。弃用：12/24 位是明确需求。

备选：短码改 base62 提高单位熵。弃用：hex 与 `uuid.hex` 一致、无 modulo 偏差，先保持简单。

备选：再提供校验/解析。弃用：本轮只要生成入口。

### 3. `clock.py` 一组函数，全是 UTC，返回 str / int

调用方不拿到 `datetime` 对象，也就不必 `import datetime`。

| 函数 | 返回 | 用途 |
|------|------|------|
| `current_date()` | `'YYYY-MM-DD'` | 当天日期 |
| `current_time()` | `'HH:MM:SS.sss'` | 当天时刻（毫秒） |
| `now_iso()` | UTC ISO-8601（毫秒） | 信封、日志 |
| `now_ms()` | Unix 毫秒 `int` | 表字段 `created_at` / `updated_at` |
| `now_ns()` | Unix 纳秒 `int` | 需要更高精度的间隔/排序 |

无状态，写成函数，不包 `Clock` 类。一律 UTC，避免和信封混用本地时区。测试需要假时间时再议，本次不注入时钟对象。

备选：返回 `date` / `time` / `datetime`。弃用：调用方仍要导入标准库类型。

### 4. 只改信封时间的实现来源

`responses.py` 的 `_timestamp()` 改为调用 `now_iso()`。不改信封字段语义。middleware / 业务表尚未实现，不提前接线。

## Risks / Trade-offs

- [`common/` 变成杂物袋] → `common.md` 写清准入：只有全站约定的无状态工具；一类一个文件；禁止业务与 I/O。
- [短码碰撞] → 12 位 hex 只有 48 bit，主键必须有 DB 唯一约束。完整 UUID 仍是 `length is None`。
- [调用方继续直连 uuid / datetime] → 代码规范与 `common.md` 禁止；评审时拦。

## Migration Plan

新项目。落地后生成 ID 一律 `new_id`。`stack.md` 改为：默认完整 UUID4，可用 `length` 生成含前缀的定长 hex。信封时间实现替换，响应 JSON 形状不变。

## Open Questions

- 无。
