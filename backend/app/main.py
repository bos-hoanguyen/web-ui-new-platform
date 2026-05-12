from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import get_settings
from .routers import auth, codebeamer, codebeamer_proxy, dashboard, test_runs, devices, execution, results, jira

settings = get_settings()

app = FastAPI(title=settings.app_name, version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(codebeamer.router)
app.include_router(codebeamer_proxy.router)
app.include_router(test_runs.router)
app.include_router(devices.router)
app.include_router(execution.router)
app.include_router(results.router)
app.include_router(jira.router)


@app.get("/api/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name, "environment": settings.environment}
