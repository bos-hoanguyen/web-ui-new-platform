# WRAP TEMPLATE:
# ---- >>> WRAP START: SECTION_NAME >>> ----
# ---- <<< WRAP END: SECTION_NAME <<< ----
"""WebUI server for static layout only."""

import json
import os
import re
import base64
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, HTTPException, Request, Response, Cookie, Depends, Form, File, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, root_validator
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

import auth
import database

BASE_DIR = Path(__file__).parent
HTTP_TIMEOUT = float(os.environ.get("HTTP_TIMEOUT", "120"))
TEST_SET_TRACKER_ID = int(os.environ.get("CB_TEST_SET_TRACKER_ID", "238839"))
FEATURE_TRACKER_ID = int(os.environ.get("CB_SQA_TRACKER_ID", "238730"))
DUT_BASE_URL = os.environ.get("DUT_BASE_URL", "http://192.128.10.230:8899").rstrip("/")
DUT_BOARDS_PATH = os.environ.get("DUT_BOARDS_PATH", "/api/boards")
DUT_HOSTS_PATH = os.environ.get("DUT_HOSTS_PATH", "/api/hosts")
RESULTS_MANAGER_URL = os.environ.get("RESULTS_MANAGER_URL", "http://192.128.10.230:11002").rstrip("/")
RESULTS_MANAGER_TEST_RUN_PATH = os.environ.get(
    "RESULTS_MANAGER_TEST_RUN_PATH",
    "/api/v1/result-manager/test-runs",
).strip()
RESULTS_MANAGER_LIVE_RESULT_PATH = os.environ.get(
    "RESULTS_MANAGER_LIVE_RESULT_PATH",
    "/api/v1/result-manager/get-live-result",
).strip()
RESULTS_MANAGER_ARTIFACT_DOWNLOAD_PATH = os.environ.get(
    "RESULTS_MANAGER_ARTIFACT_DOWNLOAD_PATH",
    "/api/v1/result-manager/artifact/download",
).strip()
APP_BACKEND_URL = os.environ.get("APP_BACKEND_URL", "http://172.16.11.6:8082").rstrip("/")
OUTPUT_DIR = Path(os.environ.get("OUTPUT_DIR", str(BASE_DIR / "output")))
POLLUX_RUN_PATH = os.environ.get("POLLUX_RUN_PATH", "/pollux/run").strip()
POLLUX_CANCEL_PATH = os.environ.get("POLLUX_CANCEL_PATH", "/pollux/cancel").strip()
POLLUX_DATE_PARAM = os.environ.get("POLLUX_DATE_PARAM", "date_id").strip() or "date_id"


def _build_jira_adf_description(text: str) -> dict:
    """Convert plain text into Atlassian Document Format for Jira Cloud API v3."""
    lines = [line for line in str(text or "").splitlines()]
    if not lines:
        return {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": ""}],
                }
            ],
        }

    content = []
    for line in lines:
        if line:
            content.append(
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": line}],
                }
            )
        else:
            content.append({"type": "paragraph", "content": []})

    return {
        "type": "doc",
        "version": 1,
        "content": content,
    }


def _extract_jira_error_detail(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return (response.text or "").strip() or f"Jira API request failed with HTTP {response.status_code}"

    messages: list[str] = []

    error_messages = payload.get("errorMessages")
    if isinstance(error_messages, list):
        messages.extend(str(item).strip() for item in error_messages if str(item).strip())

    errors = payload.get("errors")
    if isinstance(errors, dict):
        for field, message in errors.items():
            normalized_field = str(field).strip()
            normalized_message = str(message).strip()
            if normalized_field and normalized_message:
                messages.append(f"{normalized_field}: {normalized_message}")
            elif normalized_message:
                messages.append(normalized_message)

    if messages:
        return "; ".join(messages)

    return (response.text or "").strip() or f"Jira API request failed with HTTP {response.status_code}"
def _new_output_json_path() -> Path:
    date_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    return OUTPUT_DIR / f"{date_id}.json"


def _build_saved_test_run_content(payload: "SelectedTestCasesPayload", normalized_ids: list[str]) -> dict:
    return {
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "test_set_id": payload.test_set_id,
        "test_set_name": payload.test_set_name,
        "board": payload.board,
        "host": payload.host,
        "upload_to_codebeamer": payload.upload_to_codebeamer,
        "test_run_name": payload.test_run_name,
        "description": payload.description,
        "count": len(normalized_ids),
        "test_case_ids": normalized_ids,
    }


async def _post_pollux_run(date_id: str, content: dict):
    url = f"{APP_BACKEND_URL}{POLLUX_RUN_PATH}"
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            response = await client.post(url, params={POLLUX_DATE_PARAM: date_id}, json=content)
        response.raise_for_status()
        if not response.content:
            return None
        return response.json()
    except httpx.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise HTTPException(status_code=e.response.status_code, detail=detail)
    except httpx.HTTPError as e:
        raise HTTPException(status_code=503, detail=f"Cannot reach backend API: {e}")


async def _post_pollux_cancel(date_id: str):
    url = f"{APP_BACKEND_URL}{POLLUX_CANCEL_PATH}"
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            response = await client.post(url, params={POLLUX_DATE_PARAM: date_id})
        response.raise_for_status()
        if not response.content:
            return None
        return response.json()
    except httpx.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise HTTPException(status_code=e.response.status_code, detail=detail)
    except httpx.HTTPError as e:
        raise HTTPException(status_code=503, detail=f"Cannot reach backend API: {e}")


app = FastAPI(title="Test Manager WebUI", include_in_schema=False)


@app.on_event("startup")
def startup_event():
    """Initialize database on startup."""
    database.init_db()


@app.middleware("http")
async def disable_client_cache(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# ── Authentication dependency ───────────────────────────────────────────────
def get_current_user(
    session_token: Optional[str] = Cookie(None, alias=auth.SESSION_COOKIE_NAME),
    db: Session = Depends(database.get_db)
) -> Optional[database.User]:
    """Get current authenticated user from session cookie."""
    if not session_token:
        return None
    return auth.get_user_from_session(db, session_token)


def require_auth(
    current_user: Optional[database.User] = Depends(get_current_user)
) -> database.User:
    """Require authentication for a route."""
    if not current_user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return current_user


# ── Static files ─────────────────────────────────────────────────────────────
app.mount("/css", StaticFiles(directory=BASE_DIR / "css"), name="css")
app.mount("/js", StaticFiles(directory=BASE_DIR / "js"), name="js")


async def _proxy_json_get(url: str):
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            resp = await client.get(url)
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise HTTPException(status_code=e.response.status_code, detail=detail)
    except httpx.HTTPError as e:
        raise HTTPException(status_code=503, detail=f"Cannot reach backend API: {e}")

class SelectedTestCasesPayload(BaseModel):
    test_case_ids: list[str]
    board: str | None = None
    host: str | None = None
    test_set_id: int | str | None = None
    test_set_name: str | None = None
    upload_to_codebeamer: bool = False
    test_run_name: str | None = None
    description: str | None = None
    user: str | None = None

    @root_validator(pre=True)
    def validate_test_set_for_upload(cls, values):
        normalized = dict(values or {})

        test_set_name = normalized.get("test_set_name")
        if isinstance(test_set_name, str):
            test_set_name = test_set_name.strip()
            normalized["test_set_name"] = test_set_name or None

        upload_to_codebeamer = bool(normalized.get("upload_to_codebeamer", False))
        if upload_to_codebeamer:
            if normalized.get("test_set_id") is None or normalized.get("test_set_name") is None:
                raise ValueError("upload_to_codebeamer requires both test_set_id and test_set_name")

        return normalized


class InterruptedTestRunPayload(BaseModel):
    date_id: str | None = None


# ── Authentication Models ────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str
    confirm_password: str
    jira_token: str = ""


class UpdateJiraTokenRequest(BaseModel):
    jira_token: str


class FileBugRequest(BaseModel):
    email: str
    api_token: str
    jira_url: str
    project_name: str
    summary: str
    description: str
    issue_type: str
    status: str
    session_id: str | None = None
    case_id: str | None = None
    case_name: str | None = None


def _build_jira_case_key(case_id: str | None, case_name: str | None) -> str:
    normalized_case_id = str(case_id or "").strip()
    normalized_case_name = str(case_name or "").strip()
    return "::".join(part for part in [normalized_case_id, normalized_case_name] if part)


def _store_jira_ticket_link(
    db: Session,
    user_id: int,
    session_id: str | None,
    case_id: str | None,
    case_name: str | None,
    jira_email: str | None,
    issue_key: str | None,
    issue_url: str | None,
):
    normalized_user_id = int(user_id) if user_id else None
    normalized_session_id = str(session_id or "").strip()
    normalized_case_id = str(case_id or "").strip()
    normalized_case_name = str(case_name or "").strip()
    normalized_jira_email = str(jira_email or "").strip()
    normalized_issue_key = str(issue_key or "").strip()
    normalized_issue_url = str(issue_url or "").strip()
    case_key = _build_jira_case_key(normalized_case_id, normalized_case_name)

    if not normalized_user_id or not normalized_session_id or not case_key or not normalized_issue_key or not normalized_issue_url:
        return None

    record = db.query(database.JiraTicketLink).filter(
        database.JiraTicketLink.user_id == normalized_user_id,
        database.JiraTicketLink.session_id == normalized_session_id,
        database.JiraTicketLink.case_key == case_key,
        database.JiraTicketLink.issue_key == normalized_issue_key,
    ).first()

    if record:
        record.case_id = normalized_case_id or None
        record.case_name = normalized_case_name or None
        record.jira_email = normalized_jira_email or None
        record.issue_key = normalized_issue_key
        record.issue_url = normalized_issue_url
        record.updated_at = datetime.utcnow()
    else:
        record = database.JiraTicketLink(
            user_id=normalized_user_id,
            session_id=normalized_session_id,
            case_key=case_key,
            case_id=normalized_case_id or None,
            case_name=normalized_case_name or None,
            jira_email=normalized_jira_email or None,
            issue_key=normalized_issue_key,
            issue_url=normalized_issue_url,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        db.add(record)

    db.commit()
    db.refresh(record)
    return record


# ── Authentication Endpoints ─────────────────────────────────────────────────
@app.post("/auth/register", include_in_schema=False)
async def register(request: RegisterRequest, db: Session = Depends(database.get_db)):
    """Register a new user."""
    username = request.username.strip()

    # Validate input
    if len(username) < 3:
        raise HTTPException(status_code=400, detail="Username must be at least 3 characters")
    
    if len(request.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    
    if request.password != request.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")
    
    # Check if username already exists
    existing_user = db.query(database.User).filter(database.User.username == username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    # Create user
    try:
        user = auth.create_user(db, username, request.password, request.jira_token)
    except IntegrityError:
        raise HTTPException(status_code=400, detail="Username already exists")
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Failed to create user")
    
    return {"ok": True, "message": "User created successfully", "username": user.username}


@app.post("/auth/login", include_in_schema=False)
async def login(request: LoginRequest, response: Response, db: Session = Depends(database.get_db)):
    """Login and create session."""
    user = auth.authenticate_user(db, request.username, request.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    
    # Create session token
    session_token = auth.create_session(db, user.id)
    
    # Set cookie
    response.set_cookie(
        key=auth.SESSION_COOKIE_NAME,
        value=session_token,
        httponly=True,
        max_age=auth.SESSION_EXPIRE_HOURS * 3600,
        samesite="lax",
    )
    
    return {"ok": True, "message": "Login successful", "username": user.username}


@app.post("/auth/logout", include_in_schema=False)
async def logout(
    response: Response,
    session_token: Optional[str] = Cookie(None, alias=auth.SESSION_COOKIE_NAME),
    db: Session = Depends(database.get_db)
):
    """Logout and delete session."""
    if session_token:
        auth.delete_session(db, session_token)
    
    # Clear cookie
    response.delete_cookie(key=auth.SESSION_COOKIE_NAME)
    
    return {"ok": True, "message": "Logged out successfully"}


@app.get("/auth/me", include_in_schema=False)
async def get_me(current_user: database.User = Depends(require_auth)):
    """Get current user info."""
    return {
        "id": current_user.id,
        "username": current_user.username,
        "jira_token": current_user.jira_token or "",
        "created_at": current_user.created_at.isoformat(),
    }


@app.post("/auth/update-jira-token", include_in_schema=False)
async def update_jira_token(
    request: UpdateJiraTokenRequest,
    current_user: database.User = Depends(require_auth),
    db: Session = Depends(database.get_db)
):
    """Update user's Jira token."""
    success = auth.update_jira_token(db, current_user.id, request.jira_token)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to update Jira token")
    
    return {"ok": True, "message": "Jira token updated successfully"}


@app.post("/jira/file-bug", include_in_schema=False)
async def jira_file_bug(
    request: Request,
    email: str | None = Form(default=None),
    api_token: str | None = Form(default=None),
    jira_url: str | None = Form(default=None),
    project_name: str | None = Form(default=None),
    summary: str | None = Form(default=None),
    description: str | None = Form(default=None),
    issue_type: str | None = Form(default=None),
    status: str | None = Form(default=None),
    session_id: str | None = Form(default=None),
    case_id: str | None = Form(default=None),
    case_name: str | None = Form(default=None),
    attachments: list[UploadFile] | None = File(default=None),
    current_user: database.User = Depends(require_auth),
    db: Session = Depends(database.get_db),
):
    """Create a bug in Jira using user-provided credentials and optional attachments."""
    content_type = str(request.headers.get("content-type") or "").lower()
    if content_type.startswith("application/json"):
        body = await request.json()
        payload = FileBugRequest(**body)
        email = payload.email
        api_token = payload.api_token
        jira_url = payload.jira_url
        project_name = payload.project_name
        summary = payload.summary
        description = payload.description
        issue_type = payload.issue_type
        status = payload.status
        session_id = payload.session_id
        case_id = payload.case_id
        case_name = payload.case_name

    email = str(email or "").strip()
    api_token = str(api_token or "").strip()
    project_name = str(project_name or "").strip()
    summary = str(summary or "").strip()
    description = str(description or "").strip()
    issue_type = str(issue_type or "Task").strip() or "Task"
    jira_url = str(jira_url or "").strip()

    if not email or not api_token or not project_name or not summary:
        raise HTTPException(status_code=400, detail="Missing required fields: email, api_token, project_name, summary")

    if "@" not in email:
        raise HTTPException(status_code=400, detail="Invalid email format")

    issue_payload = {
        "fields": {
            "project": {"key": project_name},
            "issuetype": {"name": issue_type},
            "summary": summary[:255],
        }
    }
    
    if description:
        issue_payload["fields"]["description"] = _build_jira_adf_description(description)

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    auth_raw = f"{email}:{api_token}".encode("utf-8")
    headers["Authorization"] = f"Basic {base64.b64encode(auth_raw).decode('utf-8')}"

    jira_myself_url = f"{jira_url}/rest/api/3/myself"
    jira_permissions_url = f"{jira_url}/rest/api/3/mypermissions"
    jira_create_url = f"{jira_url}/rest/api/3/issue"
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            auth_response = await client.get(jira_myself_url, headers=headers)
            if auth_response.status_code == 401:
                raise HTTPException(
                    status_code=401,
                    detail="Invalid Jira credentials. Confirm the email and API token belong to the same Atlassian account.",
                )
            auth_response.raise_for_status()

            auth_payload = auth_response.json() if auth_response.content else {}
            auth_email = str(auth_payload.get("emailAddress") or email).strip() or email
            auth_name = str(auth_payload.get("displayName") or auth_email).strip() or auth_email

            permission_response = await client.get(
                jira_permissions_url,
                headers=headers,
                params={
                    "projectKey": project_name,
                    "permissions": "CREATE_ISSUES",
                },
            )
            permission_response.raise_for_status()

            permission_payload = permission_response.json() if permission_response.content else {}
            create_permission = ((permission_payload.get("permissions") or {}).get("CREATE_ISSUES") or {})
            if not bool(create_permission.get("havePermission")):
                raise HTTPException(
                    status_code=403,
                    detail=(
                        f"Jira account '{auth_name}' ({auth_email}) does not have Create Issues permission "
                        f"for project '{project_name}'. Ask the Jira project admin to grant that permission "
                        "or use credentials for an account that already has it."
                    ),
                )

            response = await client.post(jira_create_url, headers=headers, json=issue_payload)
        response.raise_for_status()

        result = response.json() if response.content else {}
        issue_key = str(result.get("key") or "").strip()
        issue_url = f"{jira_url}/browse/{issue_key}" if issue_key else ""

        uploaded = 0
        failed = 0
        failed_files = []
        valid_attachments = [item for item in (attachments or []) if item and str(item.filename or "").strip()]
        if issue_key and valid_attachments:
            attach_headers = {
                "Accept": "application/json",
                "Authorization": headers["Authorization"],
                "X-Atlassian-Token": "no-check",
            }
            attach_url = f"{jira_url}/rest/api/3/issue/{issue_key}/attachments"

            async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
                for item in valid_attachments:
                    filename = str(item.filename or "attachment").strip() or "attachment"
                    try:
                        content = await item.read()
                        if not content:
                            failed += 1
                            failed_files.append(filename)
                            continue

                        response = await client.post(
                            attach_url,
                            headers=attach_headers,
                            files={"file": (filename, content, item.content_type or "application/octet-stream")},
                        )
                        response.raise_for_status()
                        uploaded += 1
                    except Exception:
                        failed += 1
                        failed_files.append(filename)

        ticket_persisted = True
        persistence_error = ""
        try:
            _store_jira_ticket_link(db, current_user.id, session_id, case_id, case_name, email, issue_key, issue_url)
        except SQLAlchemyError:
            db.rollback()
            ticket_persisted = False
            persistence_error = "Bug created in Jira, but WebUI could not save the Jira ticket link on backend."

        return {
            "ok": True,
            "issue_key": issue_key,
            "issue_url": issue_url,
            "attachments_uploaded": uploaded,
            "attachments_failed": failed,
            "failed_attachment_names": failed_files,
            "ticket_persisted": ticket_persisted,
            "persistence_error": persistence_error,
        }
    except httpx.HTTPStatusError as e:
        detail = _extract_jira_error_detail(e.response)
        raise HTTPException(status_code=e.response.status_code, detail=detail)
    except httpx.HTTPError as e:
        raise HTTPException(status_code=503, detail=f"Cannot reach Jira API: {e}")


@app.get("/jira/tickets", include_in_schema=False)
async def get_jira_ticket_links(
    session_id: str,
    response: Response,
    current_user: database.User = Depends(require_auth),
    db: Session = Depends(database.get_db),
):
    """Return persisted Jira ticket links for a history detail session (by user and session)."""
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"

    normalized_session_id = str(session_id or "").strip()
    if not normalized_session_id:
        raise HTTPException(status_code=400, detail="Missing required session_id")

    # Query by user_id and session_id to ensure JIRA links are accessible regardless of session changes
    rows = db.query(database.JiraTicketLink).filter(
        database.JiraTicketLink.user_id == current_user.id,
        database.JiraTicketLink.session_id == normalized_session_id,
    ).order_by(database.JiraTicketLink.created_at.asc(), database.JiraTicketLink.id.asc()).all()

    tickets: dict[str, dict] = {}
    for row in rows:
        case_key = row.case_key or ""
        if not case_key:
            continue

        if case_key not in tickets:
            tickets[case_key] = {
                "case_id": row.case_id or "",
                "case_name": row.case_name or "",
                "links": [],
            }

        tickets[case_key]["links"].append(
            {
                "issue_key": row.issue_key or "",
                "issue_url": row.issue_url or "",
                "created_at": row.created_at.isoformat() if row.created_at else None,
                "updated_at": row.updated_at.isoformat() if row.updated_at else None,
            }
        )

    return {
        "ok": True,
        "session_id": normalized_session_id,
        "tickets": tickets,
    }


async def _run_pollux_with_selected_test_cases(payload: SelectedTestCasesPayload):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_json = _new_output_json_path()
    date_id = output_json.stem

    normalized_ids = [str(item).strip() for item in payload.test_case_ids if str(item).strip()]
    content = _build_saved_test_run_content(payload, normalized_ids)
    output_json.write_text(json.dumps(content, ensure_ascii=False, indent=2))
    saved_content = json.loads(output_json.read_text())
    pollux_response = await _post_pollux_run(date_id, saved_content)

    response = {
        "ok": True,
        "count": len(normalized_ids),
        "date_id": date_id,
        "json_file": str(output_json.relative_to(BASE_DIR)),
    }
    if pollux_response is not None:
        response["pollux_response"] = pollux_response
    return response


async def _cancel_pollux_run(payload: InterruptedTestRunPayload):
    date_id = str(payload.date_id or "").strip()
    if not date_id:
        raise HTTPException(status_code=400, detail="Missing required date_id for Pollux cancel")

    pollux_cancel_response = await _post_pollux_cancel(date_id)

    response = {
        "ok": True,
        "date_id": date_id,
    }
    if pollux_cancel_response is not None:
        response["pollux_cancel_response"] = pollux_cancel_response
    return response


def _find_saved_run_date_id(test_run_name: str, board: str | None = None, host: str | None = None) -> str:
    normalized_name = str(test_run_name or "").strip()
    normalized_board = str(board or "").strip()
    normalized_host = str(host or "").strip()
    if not normalized_name or not OUTPUT_DIR.exists():
        return ""

    candidates = sorted(OUTPUT_DIR.glob("*.json"), key=lambda path: path.stat().st_mtime, reverse=True)
    for file_path in candidates:
        try:
            payload = json.loads(file_path.read_text())
        except Exception:
            continue

        payload_name = str(payload.get("test_run_name") or "").strip()
        if payload_name != normalized_name:
            continue

        payload_board = str(payload.get("board") or "").strip()
        payload_host = str(payload.get("host") or "").strip()
        if normalized_board and payload_board and payload_board != normalized_board:
            continue
        if normalized_host and payload_host and payload_host != normalized_host:
            continue

        return file_path.stem

    return ""


# ── Protected API Endpoints ──────────────────────────────────────────────────
@app.post("/selected-testcases", include_in_schema=False)
async def save_selected_test_cases(
    payload: SelectedTestCasesPayload,
    current_user: database.User = Depends(require_auth)
):
    return await _run_pollux_with_selected_test_cases(payload)


@app.post("/interrupted-test-run", include_in_schema=False)
async def save_interrupted_test_run(
    payload: InterruptedTestRunPayload,
    current_user: database.User = Depends(require_auth)
):
    return await _cancel_pollux_run(payload)


@app.post("/pollux/run", include_in_schema=False)
async def pollux_run(
    payload: SelectedTestCasesPayload,
    current_user: database.User = Depends(require_auth)
):
    return await _run_pollux_with_selected_test_cases(payload)


@app.post("/pollux/cancel", include_in_schema=False)
async def pollux_cancel(
    payload: InterruptedTestRunPayload,
    current_user: database.User = Depends(require_auth)
):
    return await _cancel_pollux_run(payload)


@app.get("/pollux/date-id", include_in_schema=False)
async def pollux_date_id(
    test_run_name: str,
    board: str | None = None,
    host: str | None = None,
    current_user: database.User = Depends(require_auth),
):
    date_id = _find_saved_run_date_id(test_run_name, board, host)
    if not date_id:
        raise HTTPException(status_code=404, detail="Date ID not found for test run")
    return {
        "ok": True,
        "date_id": date_id,
    }


@app.get("/devices", include_in_schema=False)
async def get_devices(current_user: database.User = Depends(require_auth)):
    boards_url = f"{DUT_BASE_URL}{DUT_BOARDS_PATH}"
    hosts_url = f"{DUT_BASE_URL}{DUT_HOSTS_PATH}"
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            boards_resp = await client.get(boards_url)
            hosts_resp = await client.get(hosts_url)

        boards_resp.raise_for_status()
        hosts_resp.raise_for_status()

        boards_payload = boards_resp.json()
        hosts_payload = hosts_resp.json()

        def extract_list(payload, keys):
            if isinstance(payload, list):
                return payload
            if isinstance(payload, dict):
                for key in keys:
                    value = payload.get(key)
                    if isinstance(value, list):
                        return value
            return []

        def normalize_board(item):
            """Extract board id and is_used status from various response formats."""
            if isinstance(item, str):
                return {"id": item, "is_used": False}
            if isinstance(item, dict):
                board_id = item.get("id") or item.get("board_id") or ""
                dynamic = item.get("dynamic") or {}
                is_used = bool(dynamic.get("is_used", False))
                return {
                    "id": str(board_id),
                    "is_used": is_used,
                    "power_status": dynamic.get("power_status"),
                }
            return {"id": str(item), "is_used": False}

        raw_boards = extract_list(boards_payload, ("items", "data", "results", "boards"))
        boards = [normalize_board(b) for b in raw_boards]
        hosts = extract_list(hosts_payload, ("items", "data", "results", "hosts"))

        return {"boards": boards, "hosts": hosts}
    except httpx.HTTPError as e:
        raise HTTPException(status_code=503, detail=f"Cannot reach DUT API: {e}")


@app.get("/api/boards/{board_id}", include_in_schema=False)
async def get_board_detail(board_id: str):
    url = f"{DUT_BASE_URL}{DUT_BOARDS_PATH.rstrip('/')}/{board_id}"
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            resp = await client.get(url)
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPError as e:
        raise HTTPException(status_code=503, detail=f"Cannot reach DUT API: {e}")


@app.get("/api/v1/result-manager/test-runs", include_in_schema=False)
async def rm_list_test_runs(current_user: database.User = Depends(require_auth)):
    return await _proxy_json_get(f"{RESULTS_MANAGER_URL}{RESULTS_MANAGER_TEST_RUN_PATH}")


@app.get("/api/v1/result-manager/get-live-result", include_in_schema=False)
async def rm_stream_live_result(current_user: database.User = Depends(require_auth)):
    url = f"{RESULTS_MANAGER_URL}{RESULTS_MANAGER_LIVE_RESULT_PATH}"

    async def event_stream():
        try:
            async with httpx.AsyncClient(timeout=None) as client:
                async with client.stream("GET", url, headers={"Accept": "text/event-stream"}) as resp:
                    resp.raise_for_status()
                    async for chunk in resp.aiter_raw():
                        yield chunk
        except httpx.HTTPStatusError as e:
            detail = e.response.text or str(e)
            yield f"event: error\ndata: {detail}\n\n".encode("utf-8")
        except httpx.HTTPError as e:
            yield f"event: error\ndata: Cannot reach Results Manager: {e}\n\n".encode("utf-8")

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/v1/result-manager/artifact/download/{file_id}", include_in_schema=False)
async def rm_artifact_download(file_id: str, current_user: database.User = Depends(require_auth)):
    url = f"{RESULTS_MANAGER_URL}{RESULTS_MANAGER_ARTIFACT_DOWNLOAD_PATH}/{file_id}"

    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            resp = await client.get(url, headers={"Accept": "application/json"})
        resp.raise_for_status()

        content_type = resp.headers.get("content-type") or "application/json"
        headers = {}
        content_disposition = resp.headers.get("content-disposition")
        if content_disposition:
            headers["Content-Disposition"] = content_disposition

        return Response(content=resp.content, media_type=content_type, headers=headers)
    except httpx.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise HTTPException(status_code=e.response.status_code, detail=detail)
    except httpx.HTTPError as e:
        raise HTTPException(status_code=503, detail=f"Cannot reach Results Manager: {e}")


@app.get("/cc/test-sets", include_in_schema=False)
async def cb_test_sets(
    tracker_id: int = TEST_SET_TRACKER_ID,
    current_user: database.User = Depends(require_auth)
):
    return await _proxy_json_get(
        f"{APP_BACKEND_URL}/cc/test-sets?test_set_id={tracker_id}&page_size=500"
    )


@app.get("/cc/test-sets/items-in-test-set-id", include_in_schema=False)
async def cb_test_set_items(test_set_id: int, current_user: database.User = Depends(require_auth)):
    return await _proxy_json_get(
        f"{APP_BACKEND_URL}/cc/test-sets/items-in-test-set-id?test_set_id={test_set_id}"
    )


@app.get("/cb/trackers/list-children", include_in_schema=False)
async def cb_test_features(
    tracker_id: int = FEATURE_TRACKER_ID,
    page: int = 1,
    page_size: int = 25,
    current_user: database.User = Depends(require_auth)
):
    return await _proxy_json_get(
        f"{APP_BACKEND_URL}/cb/trackers/list-children?tracker_id={tracker_id}&page={page}&page_size={page_size}"
    )


@app.get("/cb/items/children-items-in-item", include_in_schema=False)
async def cb_feature_children(
    item_id: int,
    page: int = 1,
    page_size: int = 100,
    current_user: database.User = Depends(require_auth)
):
    return await _proxy_json_get(
        f"{APP_BACKEND_URL}/cb/items/children-items-in-item?item_id={item_id}&page={page}&page_size={page_size}"
    )


@app.get("/web-support/testcases-load-all-status", include_in_schema=False)
async def web_support_testcases_load_all_status(
    automation_status: str | None = None,
    current_user: database.User = Depends(require_auth)
):
    url = f"{APP_BACKEND_URL}/web-support/testcases-load-all-status"
    if automation_status:
        url += f"?automation_status={automation_status}"
    return await _proxy_json_get(url)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def index(current_user: Optional[database.User] = Depends(get_current_user)):
    """Main dashboard - requires authentication."""
    if not current_user:
        return RedirectResponse(url="/login", status_code=302)
    return HTMLResponse(content=(BASE_DIR / "index.html").read_text())


@app.get("/history-detail", response_class=HTMLResponse, include_in_schema=False)
def history_detail(current_user: Optional[database.User] = Depends(get_current_user)):
    """History detail page - requires authentication."""
    if not current_user:
        return RedirectResponse(url="/login", status_code=302)
    return HTMLResponse(content=(BASE_DIR / "history-detail.html").read_text())


@app.get("/ai-models-testing", response_class=HTMLResponse, include_in_schema=False)
@app.get("/ai-models-testing.html", response_class=HTMLResponse, include_in_schema=False)
def ai_models_testing(current_user: Optional[database.User] = Depends(get_current_user)):
    """AI models testing page - requires authentication."""
    if not current_user:
        return RedirectResponse(url="/login", status_code=302)
    return HTMLResponse(content=(BASE_DIR / "ai-models-testing.html").read_text())


@app.get("/login", response_class=HTMLResponse, include_in_schema=False)
def login_page(current_user: Optional[database.User] = Depends(get_current_user)):
    """Login page - redirect to dashboard if already authenticated."""
    if current_user:
        return RedirectResponse(url="/", status_code=302)
    return HTMLResponse(content=(BASE_DIR / "login.html").read_text())


@app.get("/register", response_class=HTMLResponse, include_in_schema=False)
def register_page(current_user: Optional[database.User] = Depends(get_current_user)):
    """Register page - redirect to dashboard if already authenticated."""
    if current_user:
        return RedirectResponse(url="/", status_code=302)
    return HTMLResponse(content=(BASE_DIR / "register.html").read_text())


@app.get("/account", response_class=HTMLResponse, include_in_schema=False)
def account_page(current_user: Optional[database.User] = Depends(get_current_user)):
    """Account settings page - requires authentication."""
    if not current_user:
        return RedirectResponse(url="/login", status_code=302)
    return HTMLResponse(content=(BASE_DIR / "account.html").read_text())


@app.get("/{path:path}", response_class=HTMLResponse, include_in_schema=False)
def spa_fallback(path: str, current_user: Optional[database.User] = Depends(get_current_user)):
    """Fallback for SPA routing - requires authentication."""
    if not current_user:
        return RedirectResponse(url="/login", status_code=302)
    return HTMLResponse(content=(BASE_DIR / "index.html").read_text())
