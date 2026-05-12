# web-ui

This WebUI is a FastAPI-based frontend gateway for the SE Team's end-to-end testing flow. It serves the HTML UI, provides login/session handling, stores local user accounts in SQLite, and proxies requests to backend services such as DUT manager, app backend, and Results Manager.

## How to run

### 1. Run locally with Uvicorn

Install dependencies:

```bash
cd /home/hungpham/sync_jenkins/web-ui
python3 -m venv .venv
source .venv/bin/activate
pip install -r docker/requirements.txt
```

Start the server:

```bash
cd /home/hungpham/sync_jenkins/web-ui
source .venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 80 --reload
```

Open:

```bash
http://localhost
```

### 2. Run with Docker Compose

Build and start:

```bash
cd /home/hungpham/sync_jenkins/web-ui/docker
docker-compose build
docker-compose up -d
```

View logs:

```bash
cd /home/hungpham/sync_jenkins/web-ui/docker
docker-compose logs -f
```

Stop:

```bash
cd /home/hungpham/sync_jenkins/web-ui/docker
docker-compose down
```

Notes:

- `docker/docker-compose.yml` uses `network_mode: host`
- because of that, the app listens directly on host port `80`
- no separate `ports:` mapping is used in Compose

### 3. Run with helper script

There is a wrapper script that builds and starts the container for you:

```bash
cd /home/hungpham/sync_jenkins/web-ui/docker
sudo ./run.sh
```

This script:

- checks Docker availability
- removes the old container if it exists
- runs `docker compose build`
- runs `docker compose up -d`
- prints the detected host URL on port `80`

## Main APIs

The app hides the OpenAPI schema (`include_in_schema=False`), so the practical API list is from `main.py`.

### Authentication APIs

- `POST /auth/register`
	Creates a local user.
	Request body:

```json
{
	"username": "myuser",
	"password": "mypassword",
	"confirm_password": "mypassword",
	"jira_token": "optional-token"
}
```

- `POST /auth/login`
	Authenticates the user and sets the `session_token` cookie.
	Request body:

```json
{
	"username": "myuser",
	"password": "mypassword"
}
```

- `POST /auth/logout`
	Deletes the current session and clears the cookie.

- `GET /auth/me`
	Returns the current logged-in user information.

- `POST /auth/update-jira-token`
	Updates the Jira token stored for the current user.
	Request body:

```json
{
	"jira_token": "new-token"
}
```

### WebUI workflow APIs

- `POST /selected-testcases`
	Compatibility route that saves selected test cases and starts a Pollux run.

- `POST /interrupted-test-run`
	Compatibility route that cancels a previously started Pollux run.

- `POST /pollux/run`
	Preferred route for starting a Pollux run.

- `POST /pollux/cancel`
	Preferred route for cancelling a Pollux run.

- `GET /devices`
	Reads board and host information from the DUT service.

- `GET /api/boards/{board_id}`
	Reads detailed status for a specific board from the DUT service.

### Results Manager proxy APIs

- `GET /api/v1/result-manager/test-runs`
	Lists test runs from Results Manager.

- `GET /api/v1/result-manager/get-live-result`
	Streams live result updates as Server-Sent Events.

- `GET /api/v1/result-manager/artifact/download/{file_id}`
	Downloads a test artifact from Results Manager.

### CodeBeamer and backend proxy APIs

- `GET /cc/test-sets`
	Gets test sets from the backend service.

- `GET /cc/test-sets/items-in-test-set-id`
	Gets items inside a specific test set.

- `GET /cb/trackers/list-children`
	Gets child items from a CodeBeamer tracker.

- `GET /cb/items/children-items-in-item`
	Gets child items of a CodeBeamer item.

- `GET /web-support/testcases-load-all-status`
	Loads test cases and their automation status from the backend service.

## HTML pages

- `GET /login`
	Login page.
- `GET /register`
	Account registration page.
- `GET /account`
	Account settings page for the logged-in user.
- `GET /`
	Main dashboard page.
- `GET /history-detail`
	Test run history detail page.
- `GET /ai-models-testing`
	AI model testing page.

All main pages require authentication except `/login` and `/register`.

## Key files

- `main.py`
	Main FastAPI application. Defines page routes, auth routes, and proxy endpoints.

- `auth.py`
	Password hashing, user authentication, session token creation, logout, and Jira token update logic.

- `database.py`
	SQLAlchemy setup and local SQLite models for `users` and `session_tokens`.

- `auth.db`
	Local SQLite database file storing users, hashed passwords, Jira tokens, and session records. This file should remain local only.

- `login.html`
	Login UI.

- `register.html`
	Registration UI.

- `account.html`
	Account page for viewing and updating the Jira token.

- `index.html`
	Main dashboard UI after login.

- `history-detail.html`
	Detail page for test history.

- `ai-models-testing.html`
	UI page for AI model testing workflows.

- `css/`
	Static stylesheet assets.

- `js/`
	Frontend JavaScript used by the dashboard pages.

- `docker/Dockerfile`
	Container image definition. Starts Uvicorn on port `80`.

- `docker/docker-compose.yml`
	Container runtime definition with environment variables and host networking.

- `docker/run.sh`
	Helper script to build and run the container.

- `docker/requirements.txt`
	Python dependencies used for local and container runtime.

## Important environment variables

- `HTTP_TIMEOUT`
	Timeout for outbound HTTP calls.
- `DUT_BASE_URL`
	Base URL of DUT manager service.
- `DUT_BOARDS_PATH`
	Path used to fetch board information.
- `DUT_HOSTS_PATH`
	Path used to fetch host information.
- `APP_BACKEND_URL`
	Base URL of the backend app used for CodeBeamer and Pollux support APIs.
- `RESULTS_MANAGER_URL`
	Base URL of Results Manager.
- `OUTPUT_DIR`
	Directory where selected test run payloads are written.

## Typical usage order

1. Start the server with Uvicorn or Docker.
2. Open `/register` and create an account if needed.
3. Login at `/login`.
4. Use the dashboard at `/`.
5. Verify the auth flow manually through `/register`, `/login`, `/account`, and the protected dashboard routes.
