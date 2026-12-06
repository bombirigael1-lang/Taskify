"""Service de calcul des statistiques et activités du tableau de bord."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User
from app.schemas.task import DashboardStatsRead
from app.services.task_service import is_task_overdue, serialize_task

_PRIORITY_RANK = {
    TaskPriority.HIGH.value: 0,
    TaskPriority.MEDIUM.value: 1,
    TaskPriority.LOW.value: 2,
}


def get_dashboard_stats(db: Session, user: User) -> DashboardStatsRead:
    """Calcule les indicateurs de productivité de l'utilisateur courant."""
    tasks = db.scalars(
        select(Task)
        .options(joinedload(Task.category))
        .where(Task.user_id == user.id)
    ).all()

    today = date.today()
    total_tasks = len(tasks)
    completed_tasks = sum(1 for t in tasks if t.status == TaskStatus.DONE.value)
    todo_tasks = sum(1 for t in tasks if t.status == TaskStatus.TODO.value)
    doing_tasks = sum(1 for t in tasks if t.status == TaskStatus.IN_PROGRESS.value)
    in_progress_tasks = total_tasks - completed_tasks
    overdue_tasks = sum(1 for t in tasks if is_task_overdue(t, today))

    completion_percentage = round((completed_tasks / total_tasks) * 100, 1) if total_tasks > 0 else 0.0

    active_tasks = [t for t in tasks if t.status != TaskStatus.DONE.value]
    active_tasks.sort(
        key=lambda t: (
            _PRIORITY_RANK.get(t.priority, 2),
            t.due_date or date.max,
            -t.id,
        )
    )
    priority_tasks = [serialize_task(t, today) for t in active_tasks[:5]]

    recent_pool = tasks if user.show_completed_in_dashboard else active_tasks
    recent_sorted = sorted(recent_pool, key=lambda t: (t.updated_at, t.id), reverse=True)
    recent_tasks = [serialize_task(t, today) for t in recent_sorted[:5]]

    return DashboardStatsRead(
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        in_progress_tasks=in_progress_tasks,
        todo_tasks=todo_tasks,
        doing_tasks=doing_tasks,
        overdue_tasks=overdue_tasks,
        completion_percentage=completion_percentage,
        priority_tasks=priority_tasks,
        recent_tasks=recent_tasks,
    )
