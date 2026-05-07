from pydantic import BaseModel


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
