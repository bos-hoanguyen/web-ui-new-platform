from fastapi import APIRouter, Depends, Request, Response

from app.core.config import settings
from app.core.dependencies import get_auth_service, require_auth
from app.repositories.database import User
from app.schemas.auth import LoginRequest, RegisterRequest, UpdateJiraTokenRequest
from app.services.auth_service import AuthService

router = APIRouter(tags=["auth"])


@router.post("/auth/register")
async def register(payload: RegisterRequest, auth_service: AuthService = Depends(get_auth_service)):
    username = payload.username.strip()
    if len(username) < 3:
        return {"ok": False, "message": "Username must be at least 3 characters"}
    if len(payload.password) < 6:
        return {"ok": False, "message": "Password must be at least 6 characters"}
    if payload.password != payload.confirm_password:
        return {"ok": False, "message": "Passwords do not match"}

    try:
        user = auth_service.register_user(username, payload.password, payload.jira_token)
    except ValueError as exc:
        return {"ok": False, "message": str(exc)}

    return {"ok": True, "username": user.username}


@router.post("/auth/login")
async def login(
    payload: LoginRequest,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
):
    user = auth_service.authenticate_user(payload.username, payload.password)
    if not user:
        return {"ok": False, "message": "Invalid username or password"}

    token = auth_service.create_session(user.id)
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        httponly=True,
        max_age=settings.session_expire_hours * 3600,
        samesite="lax",
    )
    return {"ok": True, "username": user.username}


@router.post("/auth/logout")
async def logout(
    request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
    current_user: User = Depends(require_auth),
):
    _ = current_user
    token = request.cookies.get(settings.session_cookie_name)
    auth_service.delete_session(token)
    response.delete_cookie(key=settings.session_cookie_name)
    return {"ok": True}


@router.get("/auth/me")
async def me(current_user: User = Depends(require_auth)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "jira_token": current_user.jira_token or "",
        "created_at": current_user.created_at.isoformat(),
    }


@router.post("/auth/update-jira-token")
async def update_jira_token(
    payload: UpdateJiraTokenRequest,
    auth_service: AuthService = Depends(get_auth_service),
    current_user: User = Depends(require_auth),
):
    if not auth_service.update_jira_token(current_user.id, payload.jira_token):
        return {"ok": False, "message": "Failed to update Jira token"}
    return {"ok": True}
