import sys
import os

# Ensure project root is in sys.path when executed directly as python src/main.py
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging

from src.config.settings import settings
from sqlalchemy import text
from contextlib import asynccontextmanager
from src.config.database import engine, Base, SessionLocal
from src.ingestion import jobs
from src.migrations import upgrade
from src.api.access import access, workspace_guard
from src.api.controllers import rag_controller, stats_controller, metrics_controller
from src.api.utils.response import error_response

logger = logging.getLogger(__name__)

# Existing tables predate migrations. Alembic owns all new queue schema changes.
Base.metadata.create_all(bind=engine, tables=[
    table for table in Base.metadata.sorted_tables if table is not jobs.Job.__table__
])
upgrade(engine)


@asynccontextmanager
async def lifespan(app):
    worker = jobs.Worker(SessionLocal)
    app.state.worker = worker
    worker.thread.start()
    try:
        yield
    finally:
        worker.close()


app = FastAPI(
    lifespan=lifespan,
    title=settings.APP_NAME,
    version="1.0.0"
)

app.middleware("http")(workspace_guard)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return error_response(message="Internal server error", status_code=500)

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.error(f"HTTPException: {exc.detail}")
    return error_response(message=str(exc.detail), status_code=exc.status_code)

app.include_router(jobs.router, prefix=settings.API_V1_STR)
app.include_router(rag_controller.router, prefix=settings.API_V1_STR)
app.include_router(stats_controller.router, prefix=settings.API_V1_STR)
app.include_router(metrics_controller.router, prefix=settings.API_V1_STR)
app.include_router(metrics_controller.router)  # Root /metrics

@app.get(settings.API_V1_STR + "/session")
def session():
    from src.api.utils.response import success_response
    identity = access()
    return success_response({"workspace": identity.workspace or "local", "role": identity.role,
                             "authenticated": bool(identity.workspace)})


@app.get("/health")
def health_check():
    from src.api.utils.response import success_response
    return success_response({"status": "healthy"})

@app.get("/ready")
def readiness():
    """Check storage on demand. The cheap /health probe never touches storage."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        store = rag_controller.get_vector_store()
        store.client.get_collection(store.collection_name)
        if settings.production:
            rag_controller.get_generation()
    except Exception:
        logger.warning("Readiness check failed", exc_info=True)
        return error_response("Service unavailable", status_code=503)
    from src.api.utils.response import success_response
    return success_response({"status": "ready"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
