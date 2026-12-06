"""Tests automatisés pour les tâches, filtres, tris et contrôle d'accès."""

from datetime import date, timedelta

from fastapi.testclient import TestClient

from tests.conftest import register_user_and_get_headers


def test_tasks_require_authentication(client: TestClient) -> None:
    assert client.get("/api/v1/tasks").status_code == 401
    assert client.post("/api/v1/tasks", json={"title": "Test"}).status_code == 401


def test_task_crud_complete_and_reopen(client: TestClient) -> None:
    headers, _ = register_user_and_get_headers(client)
    categories = client.get("/api/v1/categories", headers=headers).json()
    work_cat_id = next(c["id"] for c in categories if c["name"] == "Travail")

    yesterday = (date.today() - timedelta(days=1)).isoformat()
    create_resp = client.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "title": "Finaliser le rapport trimestriel",
            "description": "Inclure les métriques Q4",
            "priority": "high",
            "due_date": yesterday,
            "category_id": work_cat_id,
        },
    )
    assert create_resp.status_code == 201
    task = create_resp.json()
    task_id = task["id"]
    assert task["status"] == "todo"
    assert task["priority"] == "high"
    assert task["is_overdue"] is True
    assert task["category"]["name"] == "Travail"
    assert task["completed_at"] is None

    # Lecture unitaire
    get_resp = client.get(f"/api/v1/tasks/{task_id}", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["title"] == "Finaliser le rapport trimestriel"

    # Marquer comme terminée (PATCH)
    done_resp = client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=headers,
        json={"status": "done"},
    )
    assert done_resp.status_code == 200
    assert done_resp.json()["status"] == "done"
    assert done_resp.json()["completed_at"] is not None
    assert done_resp.json()["is_overdue"] is False

    # Réouvrir la tâche (PATCH)
    reopen_resp = client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=headers,
        json={"status": "in_progress"},
    )
    assert reopen_resp.status_code == 200
    assert reopen_resp.json()["status"] == "in_progress"
    assert reopen_resp.json()["completed_at"] is None

    # Remplacement complet (PUT)
    next_week = (date.today() + timedelta(days=7)).isoformat()
    put_resp = client.put(
        f"/api/v1/tasks/{task_id}",
        headers=headers,
        json={
            "title": "Rapport trimestriel validé",
            "description": None,
            "status": "todo",
            "priority": "low",
            "due_date": next_week,
            "category_id": None,
        },
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["title"] == "Rapport trimestriel validé"
    assert put_resp.json()["is_overdue"] is False
    assert put_resp.json()["category_id"] is None

    # Suppression
    del_resp = client.delete(f"/api/v1/tasks/{task_id}", headers=headers)
    assert del_resp.status_code == 204
    assert client.get(f"/api/v1/tasks/{task_id}", headers=headers).status_code == 404


def test_task_search_filter_and_sort(client: TestClient) -> None:
    headers, _ = register_user_and_get_headers(client)
    categories = client.get("/api/v1/categories", headers=headers).json()
    cat_a = categories[0]["id"]
    cat_b = categories[1]["id"]

    d1 = (date.today() + timedelta(days=1)).isoformat()
    d2 = (date.today() + timedelta(days=5)).isoformat()

    client.post(
        "/api/v1/tasks",
        headers=headers,
        json={"title": "Alpha design", "priority": "high", "status": "todo", "due_date": d2, "category_id": cat_a},
    )
    client.post(
        "/api/v1/tasks",
        headers=headers,
        json={"title": "Beta API", "priority": "low", "status": "done", "due_date": d1, "category_id": cat_b},
    )

    search_resp = client.get("/api/v1/tasks", headers=headers, params={"search": "alpha"})
    assert len(search_resp.json()) == 1
    assert search_resp.json()[0]["title"] == "Alpha design"

    filter_resp = client.get(
        "/api/v1/tasks",
        headers=headers,
        params={"category_id": cat_b, "priority": "low", "status": "done"},
    )
    assert len(filter_resp.json()) == 1
    assert filter_resp.json()[0]["title"] == "Beta API"

    sort_due_asc = client.get("/api/v1/tasks", headers=headers, params={"sort": "due_asc"}).json()
    assert [t["title"] for t in sort_due_asc] == ["Beta API", "Alpha design"]

    sort_due_desc = client.get("/api/v1/tasks", headers=headers, params={"sort": "due_desc"}).json()
    assert [t["title"] for t in sort_due_desc] == ["Alpha design", "Beta API"]


def test_user_isolation_prevents_cross_account_access(client: TestClient) -> None:
    headers_a, _ = register_user_and_get_headers(client, email="usera@example.com")
    headers_b, _ = register_user_and_get_headers(client, email="userb@example.com")

    cat_a = client.get("/api/v1/categories", headers=headers_a).json()[0]["id"]
    task_a = client.post(
        "/api/v1/tasks",
        headers=headers_a,
        json={"title": "Tâche privée A", "category_id": cat_a},
    ).json()
    task_id = task_a["id"]

    # L'utilisateur B ne voit pas la tâche de A dans sa liste
    assert client.get("/api/v1/tasks", headers=headers_b).json() == []
    # Ni en accès direct, modification ou suppression
    assert client.get(f"/api/v1/tasks/{task_id}", headers=headers_b).status_code == 404
    assert client.patch(f"/api/v1/tasks/{task_id}", headers=headers_b, json={"status": "done"}).status_code == 404
    assert client.put(f"/api/v1/tasks/{task_id}", headers=headers_b, json={"title": "Hack"}).status_code == 404
    assert client.delete(f"/api/v1/tasks/{task_id}", headers=headers_b).status_code == 404

    # L'utilisateur B ne peut pas associer une catégorie appartenant à A
    forbidden_cat = client.post(
        "/api/v1/tasks",
        headers=headers_b,
        json={"title": "Tâche B", "category_id": cat_a},
    )
    assert forbidden_cat.status_code == 404
