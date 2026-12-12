from fastapi import APIRouter, Response, status

from app.core.database import ping_database

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check(response: Response) -> dict[str, str]:
    """Verify API readiness and MongoDB connectivity."""
    db_ok = await ping_database()
    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "degraded", "database": "disconnected"}
    return {"status": "ok", "database": "connected"}
