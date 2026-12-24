import math
import time

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from src.api import models
from src.api.access import access
from src.config.database import get_db
from src.config.settings import settings

router = APIRouter()
START_TIME = time.monotonic()


@router.get("/metrics")
def get_prometheus_metrics(db: Session = Depends(get_db)):
    """Only publish observed values. Missing observations have no series."""
    env = "production" if settings.production else "local"
    history = models.query_history(db)
    lines = [
        "mnemora_api_status 1",
        f'mnemora_service_info{{version="1.0.0",environment="{env}"}} 1',
        f"mnemora_uptime_seconds {int(time.monotonic() - START_TIME)}",
        f"mnemora_queries_total {history.count()}",
    ]
    stat = None if access().workspace else db.query(models.SystemStat).first()
    if stat:
        lines.extend([
            f"mnemora_indexed_documents_total {stat.documents_indexed or 0}",
            f"mnemora_indexed_chunks_total {stat.chunks_stored or 0}",
        ])
    query = models.WorkspaceQuery if access().workspace else models.QueryHistory
    recent = (history.with_entities(query.latency_ms).filter(query.latency_ms.isnot(None))
              .order_by(query.id.desc()).limit(1000))
    values = sorted(ms for (ms,) in recent if math.isfinite(ms) and ms >= 0)
    if values:
        lines.extend([
            "# HELP mnemora_query_latency_ms Latency across up to 1000 recent queries.",
            "# TYPE mnemora_query_latency_ms gauge",
            f'mnemora_query_latency_ms{{stat="avg"}} {sum(values) / len(values)}',
            f'mnemora_query_latency_ms{{stat="p95"}} {values[math.ceil(.95 * len(values)) - 1]}',
        ])
    return PlainTextResponse("\n".join(lines) + "\n", media_type="text/plain; version=0.0.4")
