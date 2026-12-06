# Documentation de l'API REST — MyTasks

Toutes les routes métier sont exposées sous le préfixe `/api/v1`.
La documentation interactive OpenAPI est disponible sur `/docs` et `/redoc` lorsque le serveur est actif.

## Authentification

Les routes protégées exigent l'en-tête HTTP :

```http
Authorization: Bearer <access_token>
```

### `POST /api/v1/auth/register`

Inscrit un nouvel utilisateur, crée ses 4 catégories par défaut (`Personnel`, `Travail`, `Études`, `Projets`) et retourne un jeton JWT.

- **Corps JSON :**
  ```json
  {
    "full_name": "Alex Martin",
    "email": "alex@exemple.com",
    "password": "Password123"
  }
  ```
- **Codes :** `201 Created`, `409 Conflict` (e-mail déjà utilisé), `422 Unprocessable Content` (validation).

### `POST /api/v1/auth/login`

Authentifie un utilisateur existant et retourne un jeton JWT.

- **Corps JSON :**
  ```json
  {
    "email": "alex@exemple.com",
    "password": "Password123"
  }
  ```
- **Codes :** `200 OK`, `401 Unauthorized` (identifiants invalides).

### `POST /api/v1/auth/logout`

Révoque le jeton JWT courant côté serveur (`revoked_tokens`).

- **Codes :** `204 No Content`, `401 Unauthorized`.

### `GET /api/v1/auth/me`

Retourne le profil et les préférences d'affichage de l'utilisateur authentifié.

- **Codes :** `200 OK`, `401 Unauthorized`.

### `PATCH /api/v1/auth/me`

Met à jour le profil (`full_name`, `email`) ou les préférences (`compact_mode`, `show_completed_in_dashboard`).

- **Codes :** `200 OK`, `409 Conflict`, `422 Unprocessable Content`.

---

## Tâches

Toutes les opérations vérifient que la tâche et sa catégorie appartiennent à l'utilisateur authentifié (`404 Not Found` sinon).

### `GET /api/v1/tasks`

Liste les tâches de l'utilisateur connecté.

- **Paramètres de requête optionnels :**
  - `search` : recherche insensible à la casse sur le titre
  - `category_id` : identifiant entier de catégorie
  - `priority` : `low` | `medium` | `high`
  - `status` : `todo` | `in_progress` | `done`
  - `sort` : `created_desc` (défaut) | `created_asc` | `due_asc` | `due_desc`

### `POST /api/v1/tasks`

Crée une tâche (`201 Created`).

```json
{
  "title": "Préparer la démo client",
  "description": "Valider les scénarios critiques",
  "status": "todo",
  "priority": "high",
  "due_date": "2026-12-15",
  "category_id": 1
}
```

### `GET /api/v1/tasks/{task_id}`

Récupère le détail d'une tâche (`200 OK` ou `404 Not Found`).

### `PUT /api/v1/tasks/{task_id}`

Remplace l'ensemble des attributs d'une tâche (`200 OK`).

### `PATCH /api/v1/tasks/{task_id}`

Met à jour partiellement une tâche (ex. basculer `status` vers `done` ou réouvrir vers `todo` / `in_progress`).

### `DELETE /api/v1/tasks/{task_id}`

Supprime une tâche (`204 No Content`).

---

## Catégories

### `GET /api/v1/categories`

Liste toutes les catégories de l'utilisateur avec `task_count`.

### `POST /api/v1/categories`

Crée une catégorie personnalisée (`201 Created`, `409 Conflict` si le nom existe déjà pour cet utilisateur).

```json
{
  "name": "Clients",
  "color": "#6366F1"
}
```

### `PUT /api/v1/categories/{category_id}`

Modifie le nom ou la couleur hexadécimale d'une catégorie (`200 OK`).

### `DELETE /api/v1/categories/{category_id}`

Supprime une catégorie (`204 No Content`). Les tâches liées sont conservées avec `category_id = null`.

---

## Statistiques

### `GET /api/v1/stats/dashboard`

Retourne les indicateurs agrégés pour le tableau de bord :

- `total_tasks`
- `completed_tasks`
- `in_progress_tasks`
- `todo_tasks`
- `doing_tasks`
- `overdue_tasks`
- `completion_percentage`
- `priority_tasks` (5 tâches actives prioritaires)
- `recent_tasks` (5 tâches récemment mises à jour)
