from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
import os
import time

START_TIME = time.time()

from src.config.database import get_db
from src.api import models
from src.api.access import access
from src.api.controllers.rag_controller import get_bm25_store
from src.api.utils.response import success_response

router = APIRouter()

@router.get("/stats/overview")
def get_stats_overview():
    return success_response(get_bm25_store().overview())


@router.get("/documents")
def documents():
    return success_response(get_bm25_store().catalog())


@router.get("/stats/performance")
def get_stats_performance(db: Session = Depends(get_db)):
    if access().workspace:
        return success_response([])
    metrics = db.query(models.PerformanceMetric).all()
    return success_response([
        {"id": m.id, "metric_name": m.strategy_name, "metric_value": m.recall_at_5, "recorded_at": m.created_at.isoformat()} 
        for m in metrics
    ])

@router.get("/queries/recent")
def get_recent_queries(db: Session = Depends(get_db), limit: int = Query(5, ge=1, le=50)):
    model = models.WorkspaceQuery if access().workspace else models.QueryHistory
    queries = models.query_history(db).order_by(model.id.desc()).limit(limit).all()
    return success_response([
        {
            "id": q.id, 
            "query_text": q.query_text, 
            "strategy_type": q.strategy_type, 
            "latency_ms": q.latency_ms, 
            "created_at": q.created_at.isoformat()
        } 
        for q in queries
    ])

@router.get("/activity")
def get_activity_feed(db: Session = Depends(get_db), limit: int = Query(10, ge=1, le=50)):
    if access().workspace:
        return success_response([])
    activities = db.query(models.ActivityFeed).order_by(models.ActivityFeed.created_at.desc()).limit(limit).all()
    return success_response([
        {
            "id": a.id,
            "activity_type": a.event_type,
            "description": a.description,
            "created_at": a.created_at.isoformat()
        }
        for a in activities
    ])

@router.get("/health/services")
def get_health_services(db: Session = Depends(get_db)):
    services = [] if access().workspace else db.query(models.SystemHealth).all()
    
    if access().workspace:
        from sqlalchemy import text
        db.execute(text("SELECT 1"))
        return success_response({"environment": "Workspace", "services": [{"service_name": "SQL", "status": "healthy"}]})
    # Calculate uptime
    uptime_seconds = int(time.time() - START_TIME)
    hours = uptime_seconds // 3600
    minutes = (uptime_seconds % 3600) // 60
    if hours > 0:
        uptime_str = f"{hours}h {minutes}m"
    else:
        uptime_str = f"{minutes}m"
        
    # Get environment (automatically detects Render cloud environment or explicit APP_ENV)
    raw_env = (os.getenv("APP_ENV") or os.getenv("APP") or ("production" if os.getenv("RENDER") else "local")).lower()
    if raw_env in ["prod", "production"]:
        env_display = "Production"
    elif raw_env in ["staging", "stage"]:
        env_display = "Staging"
    else:
        env_display = "Local Dev"
        
    return success_response({
        "services": [
            {
                "id": s.id,
                "service_name": s.service_name,
                "status": s.status,
                "version_or_info": s.version_or_info,
                "last_check": s.updated_at.isoformat() if s.updated_at else None
            }
            for s in services
        ],
        "uptime": uptime_str,
        "environment": env_display
    })

@router.get("/system/diagnostics")
def get_system_diagnostics(db: Session = Depends(get_db)):
    from src.config.settings import settings
    import sys
    import platform

    services = [] if access().workspace else db.query(models.SystemHealth).all()
    stats = get_bm25_store().overview()
    
    # Calculate uptime
    uptime_seconds = int(time.time() - START_TIME)
    hours = uptime_seconds // 3600
    minutes = (uptime_seconds % 3600) // 60
    uptime_str = f"{hours}h {minutes}m" if hours > 0 else f"{minutes}m"
    
    raw_env = (os.getenv("APP_ENV") or os.getenv("APP") or ("production" if os.getenv("RENDER") else "local")).lower()
    if raw_env in ["prod", "production"]:
        env_display = "Production"
    elif raw_env in ["staging", "stage"]:
        env_display = "Staging"
    else:
        env_display = "Local Dev"
        
    from src.config.database import ACTIVE_DB_TYPE
    db_type = ACTIVE_DB_TYPE
    
    return success_response({
        "status": "operational" if all(s.status == "healthy" for s in services) else "degraded",
        "uptime": uptime_str,
        "environment": env_display,
        "server": {
            "name": settings.APP_NAME,
            "api_prefix": settings.API_V1_STR,
            "python_version": platform.python_version(),
            "os": platform.system(),
            "database_type": db_type,
            "pid": os.getpid()
        },
        "stats": stats,
        "services": [
            {
                "id": s.id,
                "service_name": s.service_name,
                "status": s.status,
                "version_or_info": s.version_or_info,
                "last_check": s.updated_at.isoformat() if s.updated_at else None
            }
            for s in services
        ],
        "configuration": {
            "llm_provider": settings.LLM_PROVIDER,
            "llm_model": settings.LLM_MODEL_NAME,
            "embedding_model": settings.EMBEDDING_MODEL_NAME if settings.OPENAI_API_KEY else settings.LOCAL_EMBEDDING_MODEL,
            "cross_encoder_model": settings.CROSS_ENCODER_MODEL,
            "vector_db": "Qdrant Cloud" if settings.QDRANT_URL else "Qdrant (In-Memory)",
            "collection_name": access().collection,
            "chunk_size": settings.CHUNK_SIZE,
            "chunk_overlap": settings.CHUNK_OVERLAP,
            "top_k_vector": settings.TOP_K_VECTOR,
            "top_k_bm25": settings.TOP_K_BM25,
            "final_top_k_after_rerank": settings.FINAL_TOP_K_AFTER_RERANK
        }
    })

