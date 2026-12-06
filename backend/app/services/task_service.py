"""Service métier de gestion des tâches avec isolation stricte par propriétaire."""

from datetime import date, datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import asc, desc, nullslast, select
from sqlalchemy.orm import Session, joinedload

from app.models.category import Category
from app.models.task import Task, TaskPriority, TaskStatus
from app.schemas.task import TaskCreate, TaskPatch, TaskPut, TaskRead


def is_task_overdue(task: Task, today: date | None = None) -> bool:
    """Indique si une tâche non terminée a dépassé sa date limite."""
    if task.due_date is None or task.status == TaskStatus.DONE.value:
        return False
    ref_date = today or date.today()
    return task.due_date < ref_date


def serialize_task(task: Task, today: date | None = None) -> TaskRead:
    """Convertit un objet ORM Task en schéma TaskRead avec indicateur de retard."""
    return TaskRead(
        id=task.id,
        title=task.title,
        description=task.description,
        status=TaskStatus(task.status),
        priority=TaskPriority(task.priority),
        due_date=task.due_date,
        completed_at=task.completed_at,
        category_id=task.category_id,
        category=task.category,
        is_overdue=is_task_overdue(task, today),
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


def _validate_category_ownership(db: Session, user_id: int, category_id: int | None) -> None:
    """Vérifie que la catégorie sélectionnée appartient bien à l'utilisateur."""
    if category_id is None:
        return
    category = db.scalar(
        select(Category.id).where(Category.id == category_id, Category.user_id == user_id)
    )
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La catégorie sélectionnée est introuvable.",
        )


def _apply_status_timestamp(task: Task, new_status: str) -> None:
    """Met à jour completed_at selon le passage ou la réouverture de la tâche."""
    if new_status == TaskStatus.DONE.value and task.completed_at is None:
        task.completed_at = datetime.now(timezone.utc)
    elif new_status != TaskStatus.DONE.value:
        task.completed_at = None


def list_tasks(
    db: Session,
    user_id: int,
    *,
    search: str | None = None,
    category_id: int | None = None,
    priority: TaskPriority | None = None,
    task_status: TaskStatus | None = None,
    sort: str = "created_desc",
) -> list[TaskRead]:
    """Liste les tâches de l'utilisateur avec recherche, filtres et tri."""
    stmt = (
        select(Task)
        .options(joinedload(Task.category))
        .where(Task.user_id == user_id)
    )

    if search:
        cleaned_search = search.strip()
        if cleaned_search:
            stmt = stmt.where(Task.title.ilike(f"%{cleaned_search}%"))

    if category_id is not None:
        stmt = stmt.where(Task.category_id == category_id)
    if priority is not None:
        stmt = stmt.where(Task.priority == priority.value)
    if task_status is not None:
        stmt = stmt.where(Task.status == task_status.value)

    sort_map = {
        "created_desc": desc(Task.created_at),
        "created_asc": asc(Task.created_at),
        "due_asc": nullslast(asc(Task.due_date)),
        "due_desc": nullslast(desc(Task.due_date)),
    }
    order_clause = sort_map.get(sort, desc(Task.created_at))
    stmt = stmt.order_by(order_clause, desc(Task.id))

    tasks = db.scalars(stmt).all()
    today = date.today()
    return [serialize_task(task, today) for task in tasks]


def get_owned_task(db: Session, user_id: int, task_id: int) -> Task:
    """Récupère une tâche appartenant à l'utilisateur ou lève 404."""
    task = db.scalar(
        select(Task)
        .options(joinedload(Task.category))
        .where(Task.id == task_id, Task.user_id == user_id)
    )
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tâche introuvable.",
        )
    return task


def create_task(db: Session, user_id: int, payload: TaskCreate) -> TaskRead:
    """Crée une nouvelle tâche associée à l'utilisateur connecté."""
    _validate_category_ownership(db, user_id, payload.category_id)

    task = Task(
        title=payload.title,
        description=payload.description,
        status=payload.status.value,
        priority=payload.priority.value,
        due_date=payload.due_date,
        category_id=payload.category_id,
        user_id=user_id,
    )
    _apply_status_timestamp(task, task.status)

    db.add(task)
    db.commit()
    return serialize_task(get_owned_task(db, user_id, task.id))


def replace_task(db: Session, user_id: int, task_id: int, payload: TaskPut) -> TaskRead:
    """Remplace les attributs d'une tâche existante (PUT)."""
    task = get_owned_task(db, user_id, task_id)
    _validate_category_ownership(db, user_id, payload.category_id)

    task.title = payload.title
    task.description = payload.description
    task.status = payload.status.value
    task.priority = payload.priority.value
    task.due_date = payload.due_date
    task.category_id = payload.category_id
    _apply_status_timestamp(task, task.status)

    db.commit()
    return serialize_task(get_owned_task(db, user_id, task.id))


def patch_task(db: Session, user_id: int, task_id: int, payload: TaskPatch) -> TaskRead:
    """Met à jour partiellement une tâche existante (PATCH)."""
    task = get_owned_task(db, user_id, task_id)
    updates = payload.model_dump(exclude_unset=True)

    if "category_id" in updates:
        _validate_category_ownership(db, user_id, updates["category_id"])
        task.category_id = updates["category_id"]
    if "title" in updates and updates["title"] is not None:
        task.title = updates["title"]
    if "description" in updates:
        task.description = updates["description"]
    if "priority" in updates and updates["priority"] is not None:
        task.priority = updates["priority"].value
    if "due_date" in updates:
        task.due_date = updates["due_date"]
    if "status" in updates and updates["status"] is not None:
        task.status = updates["status"].value
        _apply_status_timestamp(task, task.status)

    db.commit()
    return serialize_task(get_owned_task(db, user_id, task.id))


def delete_task(db: Session, user_id: int, task_id: int) -> None:
    """Supprime une tâche appartenant à l'utilisateur connecté."""
    task = get_owned_task(db, user_id, task_id)
    db.delete(task)
    db.commit()
