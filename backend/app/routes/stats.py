"""Routes REST pour les statistiques du tableau de bord."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.task import DashboardStatsRead
from app.services.stats_service import get_dashboard_stats

router = APIRouter(prefix="/stats", tags=["Statistiques"])


@router.get("/dashboard", response_model=DashboardStatsRead, status_code=status.HTTP_200_OK)
def read_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardStatsRead:
    """Retourne les métriques et tâches clés du tableau de bord."""
    return get_dashboard_stats(db, current_user)
