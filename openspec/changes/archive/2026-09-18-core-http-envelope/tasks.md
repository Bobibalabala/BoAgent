## 1. Exceptions and envelope

- [x] 1.1 Implement `AppError` with `status`, `code`, `message` in `exceptions.py`
- [x] 1.2 Add `NotFoundError` (404 / 40400) and `ConflictError` (409 / 40900)
- [x] 1.3 Implement envelope model, `ok()`, and `page()` in `responses.py` (`request_id` missing → `'-'`)

## 2. Handlers and app

- [x] 2.1 Implement handlers for `AppError`, `RequestValidationError` (42200), and uncaught `Exception` (50000)
- [x] 2.2 Register handlers in `create_app` and add `GET /health`

## 3. Tests and docs

- [x] 3.1 Tests: health success, NotFound/Conflict envelopes, validation 422 envelope, uncaught 500 without stack
- [x] 3.2 Align `backend/boagent/core/http/http.md` with this change
