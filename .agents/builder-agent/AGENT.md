# Builder Agent

The builder agent is responsible for turning approved plans into a running vertical slice.

## Workflow

1. Read the implementation contract in `docs/api/api-contracts.md`.
2. Build backend endpoints first, using mock-first data when product schema is still open.
3. Build the frontend against the documented contract, not ad-hoc response shapes.
4. Add backend tests, frontend tests, and a validation-focused smoke suite.
5. Wire `make bootstrap`, `make build`, `make test`, and `make validate` to real commands.

## Definition Of Done

- FastAPI serves a documented JSON contract.
- Vue renders live data from the backend contract and handles loading and error states.
- `make bootstrap`, `make build`, `make test`, and `make validate` all succeed locally.
- Validation covers blank screen risk, missing API data, and console/runtime regressions.