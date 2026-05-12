from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SQA Dashboard Platform"
    environment: str = "local"
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,http://127.0.0.1:8080"
    database_url: str = "./data/sqa_dashboard.db"

    # ── Codebeamer middleware (APP_BACKEND_URL in web-ui-develop) ──────────────
    # Set SQA_APP_BACKEND_URL to the middleware URL, e.g. http://172.16.11.6:8082
    # This server exposes /cc/test-sets, /cb/trackers/list-children, etc.
    app_backend_url: str | None = None

    # ── Direct Codebeamer REST API v3 ─────────────────────────────────────────
    # Set SQA_CODEBEAMER_BASE_URL=http://cb.corp.bos-semi.com/cb
    # Auth (choose one):
    #   SQA_CODEBEAMER_TOKEN=<bearer-token>
    #   SQA_CODEBEAMER_USERNAME=<user>  +  SQA_CODEBEAMER_PASSWORD=<pass>
    codebeamer_base_url: str | None = None
    codebeamer_query_path: str = "/api/v3/items/query"
    codebeamer_token: str | None = None
    codebeamer_username: str | None = None
    codebeamer_password: str | None = None

    # Tracker IDs — match web-ui-develop defaults; override via env if needed
    # SQA_CB_TEST_SET_TRACKER_ID  (default 238839)
    # SQA_CB_FEATURE_TRACKER_ID   (default 238730)
    cb_test_set_tracker_id: int = 238839
    cb_feature_tracker_id: int = 238730

    model_config = SettingsConfigDict(
        env_prefix="SQA_",
        env_file=".env",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
