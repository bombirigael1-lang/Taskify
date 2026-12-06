"""Schémas Pydantic pour les tâches et les statistiques du tableau de bord."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.task import TaskPriority, TaskStatus


class TaskCategoryInfo(BaseModel):
    """Informations synthétiques sur la catégorie associée à une tâche."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str


class TaskBase(BaseModel):
    """Champs principaux d'une tâche."""

    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: date | None = None
    category_id: int | None = Field(default=None, gt=0)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Le titre de la tâche est obligatoire.")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class TaskCreate(TaskBase):
    """Données requises pour créer une tâche."""


class TaskPut(TaskBase):
    """Données pour le remplacement complet (PUT) d'une tâche."""


class TaskPatch(BaseModel):
    """Données pour la mise à jour partielle (PATCH) d'une tâche."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    due_date: date | None = None
    category_id: int | None = Field(default=None, gt=0)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Le titre de la tâche ne peut pas être vide.")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class TaskRead(BaseModel):
    """Représentation complète d'une tâche renvoyée par l'API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: date | None
    completed_at: datetime | None
    category_id: int | None
    category: TaskCategoryInfo | None
    is_overdue: bool = False
    created_at: datetime
    updated_at: datetime


class DashboardStatsRead(BaseModel):
    """Indicateurs et listes synthétiques du tableau de bord."""

    total_tasks: int
    completed_tasks: int
    in_progress_tasks: int
    todo_tasks: int
    doing_tasks: int
    overdue_tasks: int
    completion_percentage: float
    priority_tasks: list[TaskRead]
    recent_tasks: list[TaskRead]
