from fastapi import FastAPI
from api import endpoints
from db.mongodb import db_client
from config.config import settings

app = FastAPI(title=settings.PROJECT_NAME, version="1.0.0")

app.include_router(endpoints.router, prefix=settings.API_V1_STR)

@app.on_event("startup")
async def startup_db_client():
    """Open the MongoDB connection when the FastAPI app starts."""
    db_client.connect()

@app.on_event("shutdown")
async def shutdown_db_client():
    """Close the MongoDB connection when the FastAPI app shuts down."""
    db_client.close()

@app.get("/")
async def root():
    """Return a simple root message for manual service checks."""
    return {"message": "Welcome to Results Manager (MongoDB Backed)"}
