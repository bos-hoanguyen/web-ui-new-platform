from fastapi import Cookie, Depends, HTTPException

from app.adapters.codebeamer_adapter import CodebeamerAdapter
from app.adapters.dut_adapter import DutAdapter
from app.adapters.result_manager_adapter import ResultManagerAdapter
from app.adapters.test_manager_adapter import TestManagerAdapter
from app.core.config import settings
from app.repositories.auth_repository import AuthRepository
from app.repositories.database import User, get_db
from app.services.auth_service import AuthService
from app.services.dashboard_service import DashboardService


def get_auth_service(db=Depends(get_db)) -> AuthService:
    return AuthService(AuthRepository(db))


def get_current_user(
    session_token: str | None = Cookie(default=None, alias=settings.session_cookie_name),
    auth_service: AuthService = Depends(get_auth_service),
) -> User | None:
    return auth_service.user_from_session(session_token)


def require_auth(current_user: User | None = Depends(get_current_user)) -> User:
    if not current_user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return current_user


def get_dashboard_service() -> DashboardService:
    return DashboardService(
        dut_adapter=DutAdapter(),
        result_manager_adapter=ResultManagerAdapter(),
        codebeamer_adapter=CodebeamerAdapter(),
        test_manager_adapter=TestManagerAdapter(),
    )


def get_codebeamer_adapter() -> CodebeamerAdapter:
    return CodebeamerAdapter()


def get_dut_adapter() -> DutAdapter:
    return DutAdapter()


def get_result_manager_adapter() -> ResultManagerAdapter:
    return ResultManagerAdapter()


def get_test_manager_adapter() -> TestManagerAdapter:
    return TestManagerAdapter()
