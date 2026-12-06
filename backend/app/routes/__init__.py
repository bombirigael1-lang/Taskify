"""Export des routeurs API v1."""

from app.routes.auth import router as auth_router
from app.routes.categories import router as categories_router
from app.routes.stats import router as stats_router
from app.routes.tasks import router as tasks_router

__all__ = [
    "auth_router",
    "categories_router",
    "stats_router",
    "tasks_router",
]
