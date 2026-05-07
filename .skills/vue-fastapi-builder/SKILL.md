# Vue FastAPI Builder

Use this skill to ship a minimal but complete Vue + FastAPI product slice.

## Rules

- Prefer one small, documented API contract over multiple speculative endpoints.
- Use mock-first backend responses when the schema is not fully specified.
- Keep frontend state simple: loading, success, error.
- Add tests at three levels: backend contract, frontend rendering, validation smoke.

## Recommended Shape

- FastAPI endpoint returns a dashboard-style payload with summary metrics, projects, and activity.
- Vue consumes that payload through a dedicated API client module.
- Validation suite asserts that primary navigation, headline metrics, and project data render without console errors.