"""Service métier de gestion des catégories."""

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.task import Task
from app.schemas.category import CategoryCreate, CategoryRead, CategoryUpdate


def list_categories(db: Session, user_id: int) -> list[CategoryRead]:
    """Retourne les catégories de l'utilisateur avec le nombre de tâches associées."""
    stmt = (
        select(Category, func.count(Task.id).label("task_count"))
        .outerjoin(Task, (Task.category_id == Category.id) & (Task.user_id == user_id))
        .where(Category.user_id == user_id)
        .group_by(Category.id)
        .order_by(Category.is_default.desc(), Category.name.asc())
    )
    rows = db.execute(stmt).all()
    return [
        CategoryRead(
            id=cat.id,
            name=cat.name,
            color=cat.color,
            is_default=cat.is_default,
            task_count=count,
            created_at=cat.created_at,
        )
        for cat, count in rows
    ]


def get_owned_category(db: Session, user_id: int, category_id: int) -> Category:
    """Récupère une catégorie appartenant à l'utilisateur ou lève 404."""
    category = db.scalar(
        select(Category).where(Category.id == category_id, Category.user_id == user_id)
    )
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Catégorie introuvable.",
        )
    return category


def create_category(db: Session, user_id: int, payload: CategoryCreate) -> CategoryRead:
    """Crée une nouvelle catégorie pour l'utilisateur courant."""
    existing = db.scalar(
        select(Category).where(
            Category.user_id == user_id,
            func.lower(Category.name) == payload.name.lower(),
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Une catégorie portant ce nom existe déjà.",
        )

    category = Category(
        name=payload.name,
        color=payload.color,
        is_default=False,
        user_id=user_id,
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return CategoryRead(
        id=category.id,
        name=category.name,
        color=category.color,
        is_default=category.is_default,
        task_count=0,
        created_at=category.created_at,
    )


def update_category(
    db: Session, user_id: int, category_id: int, payload: CategoryUpdate
) -> CategoryRead:
    """Modifie une catégorie appartenant à l'utilisateur."""
    category = get_owned_category(db, user_id, category_id)

    if payload.name is not None and payload.name.lower() != category.name.lower():
        conflict = db.scalar(
            select(Category).where(
                Category.user_id == user_id,
                func.lower(Category.name) == payload.name.lower(),
                Category.id != category_id,
            )
        )
        if conflict is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Une catégorie portant ce nom existe déjà.",
            )
        category.name = payload.name

    if payload.color is not None:
        category.color = payload.color

    db.commit()
    db.refresh(category)
    count = db.scalar(
        select(func.count(Task.id)).where(Task.category_id == category.id, Task.user_id == user_id)
    ) or 0
    return CategoryRead(
        id=category.id,
        name=category.name,
        color=category.color,
        is_default=category.is_default,
        task_count=count,
        created_at=category.created_at,
    )


def delete_category(db: Session, user_id: int, category_id: int) -> None:
    """Supprime une catégorie de l'utilisateur (les tâches restent conservées sans catégorie)."""
    category = get_owned_category(db, user_id, category_id)
    db.delete(category)
    db.commit()
