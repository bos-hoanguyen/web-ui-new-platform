import argparse
import json
import os
import time
from pathlib import Path

import requests
from requests.auth import HTTPBasicAuth
from typing import Any

SUMMARY_PREFIX = "[AUTO]"
DEFAULT_STATUS = "backlogged"
DEFAULT_AUTH_CONFIG_PATH = Path(__file__).resolve().parent / "jira_auth.json"


def _load_auth_config(config_path: str | None = None) -> dict[str, str]:
    """Load Jira auth settings from JSON, with env var fallback."""
    resolved_path = Path(config_path) if config_path else Path(
        os.environ.get("JIRA_AUTH_JSON", str(DEFAULT_AUTH_CONFIG_PATH))
    )
    data: dict[str, str] = {}
    if resolved_path.exists():
        with resolved_path.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)
        data = {
            "jira_url": str(raw.get("jira_url", "")).strip(),
            "email": str(raw.get("email", "")).strip(),
            "api_token": str(raw.get("api_token", "")).strip(),
        }

    jira_url = (data.get("jira_url") or os.environ.get("JIRA_URL", "https://bos-semi.atlassian.net")).rstrip("/")
    email = data.get("email") or os.environ.get("JIRA_EMAIL", "")
    api_token = data.get("api_token") or os.environ.get("JIRA_API_TOKEN", "")

    return {"jira_url": jira_url, "email": email, "api_token": api_token}


_auth_config = _load_auth_config()
_headers = {"Accept": "application/json", "Content-Type": "application/json"}


def _build_auth_context(
    email: str | None = None,
    api_token: str | None = None,
    jira_url: str | None = None,
) -> dict[str, Any]:
    """Resolve Jira auth from parameters first, then config/env fallback."""
    resolved_url = (jira_url or _auth_config.get("jira_url") or os.environ.get("JIRA_URL", "https://bos-semi.atlassian.net")).rstrip("/")
    resolved_email = email or _auth_config.get("email") or os.environ.get("JIRA_EMAIL", "")
    resolved_token = api_token or _auth_config.get("api_token") or os.environ.get("JIRA_API_TOKEN", "")

    if not resolved_email or not resolved_token:
        raise ValueError("Missing Jira credentials. Provide email and api_token.")

    return {
        "jira_url": resolved_url,
        "auth": HTTPBasicAuth(resolved_email, resolved_token),
    }


def _jr_request(auth_ctx: dict[str, Any], method: str, path: str, payload: dict | None = None) -> Any:
    """Execute a Jira REST request and return JSON response."""
    url = f"{auth_ctx['jira_url']}{path}"
    response = requests.request(
        method=method,
        url=url,
        headers=_headers,
        auth=auth_ctx["auth"],
        json=payload,
        timeout=30,
    )
    response.raise_for_status()
    if not response.text:
        return {}
    return response.json()


def _jr_build_description_payload(description: str) -> dict:
    """Build Jira ADF payload for issue description."""
    return {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": description}],
            }
        ],
    }


def _jr_get_projects(auth_ctx: dict[str, Any]) -> list[dict]:
    response = _jr_request(auth_ctx, "GET", "/rest/api/3/project")
    return response if isinstance(response, list) else []


def _jr_create_issue(auth_ctx: dict[str, Any], project_key: str, summary: str, description: str, issue_type: str = "Task") -> dict:
    payload = {
        "fields": {
            "project": {"key": project_key},
            "summary": f"{SUMMARY_PREFIX} {summary}",
            "description": _jr_build_description_payload(description),
            "issuetype": {"name": issue_type},
        }
    }
    return _jr_request(auth_ctx, "POST", "/rest/api/3/issue", payload=payload)


def _jr_get_transitions(auth_ctx: dict[str, Any], issue_key: str) -> list[dict]:
    response = _jr_request(auth_ctx, "GET", f"/rest/api/3/issue/{issue_key}/transitions")
    return response.get("transitions", [])


def _jr_get_project_statuses(auth_ctx: dict[str, Any], project_key: str) -> list[dict]:
    response = _jr_request(auth_ctx, "GET", f"/rest/api/3/project/{project_key}/statuses")
    return response if isinstance(response, list) else []


def _jr_do_transition(auth_ctx: dict[str, Any], issue_key: str, transition_id: str) -> None:
    _jr_request(
        auth_ctx,
        "POST",
        f"/rest/api/3/issue/{issue_key}/transitions",
        payload={"transition": {"id": transition_id}},
    )


def _find_project_key(auth_ctx: dict[str, Any], project_name: str) -> str | None:
    project_name_lc = project_name.strip().lower()
    for project in _jr_get_projects(auth_ctx):
        if project.get("key", "").lower() == project_name_lc:
            return project["key"]
        if project.get("name", "").lower() == project_name_lc:
            return project["key"]
    return None


def _transition_to_status(auth_ctx: dict[str, Any], issue_key: str, target_status: str) -> None:
    transitions = _jr_get_transitions(auth_ctx, issue_key)
    target_normalized = target_status.strip().lower()

    transition_id = next(
        (
            item["id"]
            for item in transitions
            if item.get("name", "").strip().lower() == target_normalized
            or item.get("to", {}).get("name", "").strip().lower() == target_normalized
        ),
        None,
    )
    if not transition_id:
        available = [f"{item.get('name', '?')} -> {item.get('to', {}).get('name', '?')}" for item in transitions]
        raise ValueError(f"Status '{target_status}' not reachable. Available transitions: {available}")

    _jr_do_transition(auth_ctx, issue_key, transition_id)


def jira_get_available_projects(
    *,
    email: str | None = None,
    api_token: str | None = None,
    jira_url: str | None = None,
) -> list[dict]:
    """Get all available Jira projects.

    Returns a list of dicts with keys: key, name.
    """
    auth_ctx = _build_auth_context(email=email, api_token=api_token, jira_url=jira_url)
    projects = _jr_get_projects(auth_ctx)
    result = [{"key": project.get("key", ""), "name": project.get("name", "")} for project in projects]
    return result


def jira_file_bug(
    project_name: str,
    status: str = DEFAULT_STATUS,
    description: str | None = None,
    summary: str | None = None,
    issue_type: str | None = None,
    *,
    email: str | None = None,
    api_token: str | None = None,
    jira_url: str | None = None,
) -> str:
    """Create a bug in the given project and move it to target status.

    Args:
        project_name: Project key or project name.
        status: Target status after creation. Default is "backlogged".
        description: Optional issue description provided by caller.
        summary: Optional summary/title for the issue.
        issue_type: Optional issue type name. If omitted, defaults to "Task".

    Returns:
        Created issue key.
    """
    auth_ctx = _build_auth_context(email=email, api_token=api_token, jira_url=jira_url)
    project_key = _find_project_key(auth_ctx, project_name)
    if not project_key:
        raise ValueError(f"Project '{project_name}' not found.")

    selected_issue_type = (issue_type or "Task").strip()

    issue_summary = summary or f"Auto bug {int(time.time())}"
    issue_description = description or "Created by jira_file_bug automation"
    response = _jr_create_issue(
        auth_ctx=auth_ctx,
        project_key=project_key,
        summary=issue_summary,
        description=issue_description,
        issue_type=selected_issue_type,
    )
    issue_key = response.get("key")
    if not issue_key:
        raise RuntimeError(f"Failed to create issue. Response: {response}")

    _transition_to_status(auth_ctx, issue_key, status)
    return issue_key


def jira_get_available_transitions(
    project_name: str,
    issue_type_name: str | None = None,
    *,
    email: str | None = None,
    api_token: str | None = None,
    jira_url: str | None = None,
) -> list[dict]:
    """Get available workflow statuses for a project (optionally filtered by issue type)."""
    auth_ctx = _build_auth_context(email=email, api_token=api_token, jira_url=jira_url)
    project_key = _find_project_key(auth_ctx, project_name)
    if not project_key:
        raise ValueError(f"Project '{project_name}' not found.")

    status_by_issue_type = _jr_get_project_statuses(auth_ctx, project_key)
    result: list[dict] = []
    for block in status_by_issue_type:
        issue_type = block.get("name", "")
        if issue_type_name and issue_type.lower() != issue_type_name.lower():
            continue
        statuses = [
            {
                "id": status.get("id", ""),
                "name": status.get("name", ""),
                "description": status.get("description", ""),
            }
            for status in block.get("statuses", [])
        ]
        result.append(
            {
                "issue_type": issue_type,
                "issue_type_id": block.get("id", ""),
                "statuses": statuses,
            }
        )
    return result


def _print_projects(projects: list[dict]) -> None:
    for project in projects:
        print(f"{project.get('key', '')} - {project.get('name', '')}")


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Jira helper CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("get-projects", help="List available Jira projects")

    file_bug = subparsers.add_parser("file-bug", help="Create bug and transition status")
    file_bug.add_argument("project_name", help="Project key or project name")
    file_bug.add_argument("--status", default=DEFAULT_STATUS, help="Target status after creation")
    file_bug.add_argument("--description", default=None, help="Bug description text")
    file_bug.add_argument("--summary", default=None, help="Bug summary/title")

    return parser


def main() -> None:
    parser = _build_arg_parser()
    args = parser.parse_args()

    if args.command == "get-projects":
        projects = jira_get_available_projects()
        _print_projects(projects)
        return

    if args.command == "file-bug":
        issue_key = jira_file_bug(
            project_name=args.project_name,
            status=args.status,
            description=args.description,
            summary=args.summary,
        )
        print(f"Created issue: {issue_key}")
        return

    parser.error("Unknown command")


if __name__ == "__main__":
    main()
