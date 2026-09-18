# core/common

全站通用工具。一类一个 `.py`。调用方从具体文件导入，例如 `from boagent.core.common.ids import new_id`。`__init__.py` 不做再导出。

本目录。不是业务、不是 HTTP、不是 I/O。新类别加文件，并在本表登记。

## 边界

| 在这里 | 不在这里 |
|--------|----------|
| ID 生成、UTC 时钟 | 业务前缀枚举、表结构 |
| 无状态、有全站约定的小函数 | HTTP 信封、JWT、加解密 |
| 隐藏 `uuid` / `datetime` 的用法 | 调用方自己 `import uuid` / `datetime` 再拼 |

不要把 JSON、哈希、路径拼接往这里堆。那些要么有自己的 core 目录，要么只在用到的模块里写。

## ids.py

项目里生成 ID 只走 `new_id`。熵来自标准库 `uuid.uuid4()`（`os.urandom`），不用 `uuid1` / `uuid3` / `uuid5`。

```python
new_id(
    prefix: str | None = None,
    *,
    hyphenated: bool = True,
    length: int | None = None,
) -> str
```

| 参数 | 默认 | 行为 |
|------|------|------|
| `prefix` | `None` | 无前缀。非空则为 `{prefix}.` + 随机段。空串或含 `.` 抛 `ValueError` |
| `hyphenated` | `True` | 仅 `length is None` 时有效：带杠 UUID / 32 位 hex |
| `length` | `None` | 含前缀和点的总长度。指定后随机段为拼接的 `uuid4().hex`，忽略 `hyphenated` |

`length is None`：完整 UUID4。`length=12` / `24` 等短码可以，随机段至少 1 位。短码熵更少（12 hex = 48 bit），表上必须唯一约束。

## clock.py

一律 UTC，返回 `str` 或 `int`，调用方不要为了「现在几点」再 `import datetime`。

| 函数 | 返回 | 用途 |
|------|------|------|
| `current_date()` | `'YYYY-MM-DD'` | 当天日期 |
| `current_time()` | `'HH:MM:SS.sss'` | 当天时刻（毫秒） |
| `now_iso()` | UTC ISO-8601（毫秒） | 信封、日志 |
| `now_ms()` | Unix 毫秒 `int` | 表字段 `created_at` / `updated_at` |
| `now_ns()` | Unix 纳秒 `int` | 更高精度 |

信封时间由 `http/responses.py` 调用 `now_iso()`。
