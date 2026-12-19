from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models.domain import User
from app.schemas.api import DashboardMetricsResponse
from app.services.metrics import compute_dashboard_metrics

router = APIRouter(tags=["System & Metrics"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    db_ok = False
    dialect_name = db.bind.dialect.name if db.bind else "unknown"
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "database_connected": db_ok,
        "database_dialect": dialect_name,
        "service": "ResQCorridor FastAPI Backend",
        "prototype_notice": "Dispatcher-assisted prototype; not connected to live 108/112 emergency systems.",
    }


@router.get("/metrics", response_model=DashboardMetricsResponse)
def get_dashboard_metrics(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    return compute_dashboard_metrics(db)
