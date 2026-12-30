from datetime import datetime, timezone
from fastapi import APIRouter
from app.config import settings
from database.connection import db
from models.schemas import HealthResponse

router = APIRouter(prefix="/health", tags=["Health"])

@router.get("", response_model=HealthResponse)
def get_health_status():
    """
    Public health check endpoint. Pings the libSQL/Turso database
    and returns serverless operational status.
    """
    db_alive = db.ping()
    now_iso = datetime.now(timezone.utc).isoformat()
    
    return HealthResponse(
        status="healthy" if db_alive else "degraded",
        timestamp=now_iso,
        environment=settings.ENVIRONMENT,
        database_connected=db_alive,
        version=settings.VERSION
    )
