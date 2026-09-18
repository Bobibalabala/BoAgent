# common-helpers Specification

## Purpose
TBD - created by archiving change core-common. Update Purpose after archive.
## Requirements
### Requirement: Common helpers live under core/common

Generic, project-wide helpers SHALL live in `backend/boagent/core/common/`. Each category SHALL be its own Python module (one `.py` file). Callers SHALL import from that module (for example `boagent.core.common.ids`). The package SHALL NOT re-export helpers from `__init__.py`. Business rules, HTTP, and I/O SHALL NOT be added to `common/`.

#### Scenario: Callers import a category module

- **WHEN** code needs a new entity ID
- **THEN** it imports `new_id` from `boagent.core.common.ids` and does not import `uuid`

### Requirement: ID generation via new_id

The system SHALL provide `new_id(prefix: str | None = None, *, hyphenated: bool = True, length: int | None = None) -> str` as the only ID helper. Project code SHALL generate IDs through this function and SHALL NOT call `uuid` at call sites. Entropy SHALL come from the standard library `uuid.uuid4()` (CSPRNG via `os.urandom`). It SHALL NOT use `uuid.uuid1()`, `uuid3`, or `uuid5`.

- When `prefix` is `None`, there is no prefix. When `prefix` is a non-empty string without `.`, the result SHALL start with `{prefix}.`. Empty `prefix` or a prefix containing `.` SHALL raise `ValueError`.
- When `length` is `None`, the random part SHALL be a full UUID4 string: hyphenated 8-4-4-4-12 if `hyphenated` is `True`, otherwise 32 lowercase hex characters.
- When `length` is a positive int, it SHALL be the total character count including prefix and `.` when present. The random part SHALL be lowercase hex taken from concatenated `uuid.uuid4().hex` values. `hyphenated` SHALL be ignored. `length=12` and `length=24` SHALL be valid when the remaining random part has at least one character.
- When `length` minus prefix overhead is less than 1, the function SHALL raise `ValueError`.

#### Scenario: Default ID has no prefix and has hyphens

- **WHEN** `new_id()` is called
- **THEN** the result is a hyphenated UUID4 string with no prefix

#### Scenario: Prefix is prepended with a dot

- **WHEN** `new_id('agt')` is called
- **THEN** the result starts with `agt.` followed by a hyphenated UUID4

#### Scenario: Hyphens can be omitted

- **WHEN** `new_id(hyphenated=False)` is called
- **THEN** the result is 32 lowercase hexadecimal characters and contains no `-`

#### Scenario: Invalid prefix

- **WHEN** `new_id('')` or `new_id('a.b')` is called
- **THEN** the call raises `ValueError`

#### Scenario: 12-character compact id

- **WHEN** `new_id(length=12)` is called
- **THEN** the result has length 12 and is lowercase hexadecimal

#### Scenario: 24-character compact id with prefix

- **WHEN** `new_id('agt', length=24)` is called
- **THEN** the result has length 24, starts with `agt.`, and the remainder is lowercase hexadecimal

#### Scenario: Length too small for prefix

- **WHEN** `new_id('agt', length=4)` is called
- **THEN** the call raises `ValueError`

### Requirement: Shared clock functions

The system SHALL provide UTC clock helpers that return `str` or `int` (not `datetime` objects). Callers that need “now” SHALL use these functions instead of constructing `datetime` themselves.

- `current_date()` SHALL return the UTC calendar date as `YYYY-MM-DD`.
- `current_time()` SHALL return the UTC time of day as `HH:MM:SS` with millisecond precision.
- `now_iso()` SHALL return a UTC ISO-8601 datetime string with millisecond precision.
- `now_ms()` SHALL return the Unix epoch as an integer number of milliseconds.
- `now_ns()` SHALL return the Unix epoch as an integer number of nanoseconds.

#### Scenario: Current date

- **WHEN** `current_date()` is called
- **THEN** the result matches `YYYY-MM-DD`

#### Scenario: Current time of day

- **WHEN** `current_time()` is called
- **THEN** the result matches `HH:MM:SS` with millisecond precision

#### Scenario: Envelope-style timestamp

- **WHEN** `now_iso()` is called
- **THEN** the result can be parsed as ISO-8601 and represents UTC

#### Scenario: Millisecond epoch

- **WHEN** `now_ms()` is called
- **THEN** the result is an `int` millisecond epoch

#### Scenario: Nanosecond epoch

- **WHEN** `now_ns()` is called
- **THEN** the result is an `int` nanosecond epoch

### Requirement: Envelope timestamp uses now_iso

HTTP envelope `timestamp` SHALL be produced by `now_iso()`.

#### Scenario: Health check timestamp source

- **WHEN** a client `GET /health`
- **THEN** the response `timestamp` is a UTC ISO-8601 datetime string

