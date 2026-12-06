"""Tests automatisés pour les catégories personnalisées et les statistiques."""

from datetime import date, timedelta

from fastapi.testclient import TestClient

from tests.conftest import register_user_and_get_headers


def test_categories_crud_and_ownership(client: TestClient) -> None:
    headers_a, _ = register_user_and_get_headers(client, email="cata@example.com")
    headers_b, _ = register_user_and_get_headers(client, email="catb@example.com")

    created = client.post(
        "/api/v1/categories",
        headers=headers_a,
        json={"name": "Clients", "color": "#22c55e"},
    )
    assert created.status_code == 201
    cat = created.json()
    assert cat["color"] == "#22C55E"
    assert cat["is_default"] is False

    # Doublon interdit (insensible à la casse)
    dup = client.post(
        "/api/v1/categories",
        headers=headers_a,
        json={"name": "clients", "color": "#6366F1"},
    )
    assert dup.status_code == 409

    # Couleur invalide
    bad_color = client.post(
        "/api/v1/categories",
        headers=headers_a,
        json={"name": "Autre", "color": "blue"},
    )
    assert bad_color.status_code == 422

    # Isolation utilisateur B
    assert client.put(f"/api/v1/categories/{cat['id']}", headers=headers_b, json={"name": "Hack"}).status_code == 404
    assert client.delete(f"/api/v1/categories/{cat['id']}", headers=headers_b).status_code == 404

    # Lier une tâche puis supprimer la catégorie : la tâche reste intacte sans catégorie
    task = client.post(
        "/api/v1/tasks",
        headers=headers_a,
        json={"title": "Appel client", "category_id": cat["id"]},
    ).json()
    assert client.delete(f"/api/v1/categories/{cat['id']}", headers=headers_a).status_code == 204
    task_after = client.get(f"/api/v1/tasks/{task['id']}", headers=headers_a).json()
    assert task_after["category_id"] is None


def test_dashboard_stats_metrics(client: TestClient) -> None:
    headers, _ = register_user_and_get_headers(client, email="stats@example.com")
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    client.post(
        "/api/v1/tasks",
        headers=headers,
        json={"title": "Tâche terminée", "status": "done", "priority": "low"},
    )
    client.post(
        "/api/v1/tasks",
        headers=headers,
        json={"title": "Tâche en retard", "status": "todo", "priority": "high", "due_date": yesterday},
    )
    client.post(
        "/api/v1/tasks",
        headers=headers,
        json={"title": "Tâche en cours", "status": "in_progress", "priority": "medium", "due_date": tomorrow},
    )

    stats = client.get("/api/v1/stats/dashboard", headers=headers).json()
    assert stats["total_tasks"] == 3
    assert stats["completed_tasks"] == 1
    assert stats["in_progress_tasks"] == 2
    assert stats["overdue_tasks"] == 1
    assert stats["completion_percentage"] == 33.3
    assert len(stats["priority_tasks"]) == 2
    assert stats["priority_tasks"][0]["title"] == "Tâche en retard"
    assert len(stats["recent_tasks"]) == 3
