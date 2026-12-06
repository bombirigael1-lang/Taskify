"""Routes REST pour la gestion des tâches."""

from typing import Literal

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.task import TaskPriority, TaskStatus
from app.models.user import User
from app.schemas.task import TaskCreate, TaskPatch, TaskPut, TaskRead
from app.services.task_service import (
    create_task,
    delete_task,
    get_owned_task,
    list_tasks,
    patch_task,
    replace_task,
    serialize_task,
)

router = APIRouter(prefix="/tasks", tags=["Tâches"])


@router.get("", response_model=list[TaskRead], status_code=status.HTTP_200_OK)
def get_tasks(
    search: str | None = Query(default=None, max_length=200),
    category_id: int | None = Query(default=None, gt=0),
    priority: TaskPriority | None = Query(default=None),
    task_status: TaskStatus | None = Query(default=None, alias="status"),
    sort: Literal["created_desc", "created_asc", "due_asc", "due_desc"] = Query(
        default="created_desc"
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TaskRead]:
    """Liste toutes les tâches appartenant à l'utilisateur connecté."""
    return list_tasks(
        db,
        current_user.id,
        search=search,
        category_id=category_id,
        priority=priority,
        task_status=task_status,
        sort=sort,
    )


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def post_task(
    payload: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskRead:
    """Crée une nouvelle tâche pour l'utilisateur connecté."""
    return create_task(db, current_user.id, payload)


@router.get("/{task_id}", response_model=TaskRead, status_code=status.HTTP_200_OK)
def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskRead:
    """Retourne le détail d'une tâche appartenant à l'utilisateur connecté."""
    task = get_owned_task(db, current_user.id, task_id)
    return serialize_task(task)


@router.put("/{task_id}", response_model=TaskRead, status_code=status.HTTP_200_OK)
def put_task(
    task_id: int,
    payload: TaskPut,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskRead:
    """Remplace l'ensemble des champs d'une tâche existante."""
    return replace_task(db, current_user.id, task_id, payload)


@router.patch("/{task_id}", response_model=TaskRead, status_code=status.HTTP_200_OK)
def patch_task_route(
    task_id: int,
    payload: TaskPatch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskRead:
    """Met à jour partiellement une tâche existante (ex. statut terminé ou réouverture)."""
    return patch_task(db, current_user.id, task_id, payload)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task_route(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Supprime une tâche appartenant à l'utilisateur connecté."""
    delete_task(db, current_user.id, task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
