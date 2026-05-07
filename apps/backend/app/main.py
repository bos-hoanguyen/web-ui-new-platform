from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.repositories.database import init_db
from app.routers.auth import router as auth_router
from app.routers.dashboard import router as dashboard_router
from app.routers.legacy_integrations import router as legacy_integrations_router

app = FastAPI(title="Web UI New Platform", version="0.1.0")


@app.on_event("startup")
def startup_event() -> None:
    init_db()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(legacy_integrations_router)


@app.get("/")
async def root() -> dict[str, str]:
    return {"status": "ok", "service": "backend"}


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
