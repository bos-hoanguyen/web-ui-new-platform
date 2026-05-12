# Feature Update - Theme, Login Database, Reduced Chart Motion

## Implemented

- Added light mode and dark mode support using CSS theme variables.
- Added persistent theme preference in `localStorage`.
- Added chart motion preference with `reduced` as the default for custom chart layout.
- Added backend SQLite database initialization at startup.
- Added database-backed user login and session token storage.
- Added persistent Docker volume `sqa-dashboard-data` for the backend SQLite database.
- Added login route guard for dashboard pages.
- Added improved login UI with seeded demo credential guidance.

## Default demo login

```text
Username: hoanguyen
Password: demo
```

The backend also accepts the seeded email or display name as the username value.

## Docker port

The web port is fixed for this UI:

```text
http://localhost:5150
```

## Database path

Local backend default:

```text
backend/data/sqa_dashboard.db
```

Docker backend path:

```text
/app/data/sqa_dashboard.db
```

Docker Compose persists the database through the named volume:

```text
sqa-dashboard-data
```
