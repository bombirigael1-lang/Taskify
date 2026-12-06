"""Export des schémas Pydantic."""

from app.schemas.category import CategoryCreate, CategoryRead, CategoryUpdate
from app.schemas.task import DashboardStatsRead, TaskCreate, TaskPatch, TaskPut, TaskRead
from app.schemas.user import TokenResponse, UserLogin, UserRead, UserRegister, UserUpdate

__all__ = [
    "CategoryCreate",
    "CategoryRead",
    "CategoryUpdate",
    "DashboardStatsRead",
    "TaskCreate",
    "TaskPatch",
    "TaskPut",
    "TaskRead",
    "TokenResponse",
    "UserLogin",
    "UserRead",
    "UserRegister",
    "UserUpdate",
]
