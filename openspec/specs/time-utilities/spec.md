# time-utilities Specification

## Purpose
TBD

## Requirements

### Requirement: Get current UTC datetime object
系统必须提供获取当前 UTC datetime 对象的函数。

#### Scenario: 返回 UTC datetime
- **WHEN** 调用 `now()`
- **THEN** 返回 `datetime` 对象，时区为 UTC

#### Scenario: 时区正确性
- **WHEN** 调用 `now()` 并检查 `tzinfo`
- **THEN** `tzinfo` 为 `timezone.utc`

### Requirement: Get current Unix timestamp in seconds
系统必须提供获取当前 Unix 秒时间戳的函数，符合 JWT RFC 7519 标准。

#### Scenario: 返回秒级时间戳
- **WHEN** 调用 `now_s()`
- **THEN** 返回整数类型的 Unix 秒时间戳

#### Scenario: 精度为秒
- **WHEN** 在同一秒内多次调用 `now_s()`
- **THEN** 返回相同的整数值

#### Scenario: 与 datetime 一致
- **WHEN** 调用 `now()` 和 `now_s()`
- **THEN** `int(now().timestamp())` 等于 `now_s()`
