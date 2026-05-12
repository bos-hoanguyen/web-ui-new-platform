"""Jira API routes."""

import requests
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from api.jira.jira import jira_file_bug, jira_get_available_projects, jira_get_available_transitions, DEFAULT_STATUS
from api.utils import call


jira_router = APIRouter(prefix="/jira", tags=["Jira"])


def _handle_jira_exception(exc: Exception) -> None:
	"""Translate Jira/client exceptions into HTTP errors for API consumers."""
	if isinstance(exc, ValueError):
		raise HTTPException(status_code=400, detail=str(exc)) from exc

	if isinstance(exc, requests.HTTPError):
		status_code = 502
		detail = str(exc)
		if exc.response is not None:
			status_code = exc.response.status_code or 502
			body = exc.response.text.strip()
			detail = body or detail
		raise HTTPException(status_code=status_code, detail=detail) from exc

	raise HTTPException(status_code=500, detail=str(exc)) from exc


class JiraAuthPayload(BaseModel):
	email: str = Field(..., description="Jira account email")
	api_token: str = Field(..., description="Jira API token")
	jira_url: str = Field("https://bos-semi.atlassian.net", description="Jira base URL")


class JiraFileBugPayload(JiraAuthPayload):
	project_name: str = Field(..., description="Project key or name")
	summary: str | None = Field(None, description="Bug summary/title")
	description: str | None = Field(None, description="Bug description")
	issue_type: str | None = Field(None, description="Optional issue type, e.g. Bug, Task")
	status: str = Field(DEFAULT_STATUS, description="Target status after creation")


class JiraTransitionsPayload(JiraAuthPayload):
	project_name: str = Field(..., description="Project key or name")
	issue_type_name: str | None = Field(None, description="Optional issue type filter, e.g. Bug")


@jira_router.post("/get-projects")
async def jira_get_projects_endpoint(payload: JiraAuthPayload):
	try:
		projects = await call(
			jira_get_available_projects,
			email=payload.email,
			api_token=payload.api_token,
			jira_url=payload.jira_url,
		)
		return {"count": len(projects), "projects": projects}
	except Exception as exc:
		_handle_jira_exception(exc)


@jira_router.post("/file-bug")
async def jira_file_bug_endpoint(payload: JiraFileBugPayload):
	try:
		issue_key = await call(
			jira_file_bug,
			project_name=payload.project_name,
			status=payload.status,
			description=payload.description,
			summary=payload.summary,
			issue_type=payload.issue_type,
			email=payload.email,
			api_token=payload.api_token,
			jira_url=payload.jira_url,
		)
		return {"issue_key": issue_key}
	except Exception as exc:
		_handle_jira_exception(exc)


@jira_router.post("/get-transitions")
async def jira_get_transitions_endpoint(payload: JiraTransitionsPayload):
	try:
		transitions = await call(
			jira_get_available_transitions,
			project_name=payload.project_name,
			issue_type_name=payload.issue_type_name,
			email=payload.email,
			api_token=payload.api_token,
			jira_url=payload.jira_url,
		)
		return {"project_name": payload.project_name, "count": len(transitions), "transitions": transitions}
	except Exception as exc:
		_handle_jira_exception(exc)

