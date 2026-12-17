# Taskify

**Taskify** est une application web complète et professionnelle de gestion et d'organisation des tâches, dotée d'une interface sombre minimaliste inspirée des outils SaaS modernes (Linear, Notion, Todoist) et d'une API REST sécurisée sous **FastAPI**. 

---

## Fonctionnalités

- **Authentification complète** : inscription, connexion, déconnexion avec révocation de jeton JWT côté serveur, hashage Argon2id et protection des routes privées.
- **Gestion des tâches** : création, édition, suppression avec confirmation, passage au statut terminé, réouverture, descriptions, dates limites, priorités (`low`, `medium`, `high`) et détection des retards.
- **Catégories** : 4 catégories par défaut (*Personnel*, *Travail*, *Études*, *Projets*) ainsi que des catégories personnalisées avec couleur dédiée.
- **Tableau de bord** : indicateurs clés (total, terminées, en cours, en retard), barre de progression, tâches prioritaires, activités récentes et alertes d'échéance.
- **Recherche, filtres et tri** : recherche par titre, filtrage par catégorie, priorité et statut, tri par date de création ou date limite.
- **Calendrier** : grille mensuelle interactive avec navigation, identification visuelle des retards et ajout direct sur une date.
- **Paramètres** : mise à jour du profil et des préférences d'affichage persistées côté serveur.

---

## Technologies utilisées

| Couche | Technologies |
| :--- | :--- |
| **Frontend** | HTML5 sémantique, CSS3 moderne (thème sombre `#0B0F19`), JavaScript Vanilla ES6+, icônes SVG Lucide |
| **Backend** | Python 3, FastAPI, Pydantic v2, Pydantic Settings, SQLAlchemy 2.0, PyJWT, Argon2 (`argon2-cffi`) |
| **Base de données** | SQLite (développement local, clés étrangères activées), compatible PostgreSQL |
| **Outillage & Tests** | Uvicorn, Pytest, HTTPX, Git / GitHub |

---

## Architecture du projet

```text
Taskify/
├── frontend/
│   ├── index.html              # Application principale (Dashboard, Tâches, Calendrier, Catégories, Paramètres)
│   ├── login.html              # Page de connexion
│   ├── register.html           # Page d'inscription
│   ├── assets/
│   │   ├── icons/              # 24 icônes SVG Lucide (stroke 1.8-2px, sans emoji)
│   │   ├── images/             # Illustrations SVG
│   │   └── logo.svg            # Logo vectoriel Taskify
│   ├── css/
│   │   ├── style.css           # Variables de thème, composants de base, modales, toasts
│   │   ├── auth.css            # Styles des pages d'authentification
│   │   ├── dashboard.css       # Layout sidebar, topbar, stats, calendrier, paramètres
│   │   ├── components.css      # Listes de tâches, filtres, menus déroulants, états vides
│   │   └── responsive.css      # Adaptation tablette et mobile
│   └── js/
│       ├── utils.js            # Échappement XSS, formatage, icônes, modales, toasts
│       ├── api.js              # Client HTTP REST (/api/v1) et gestion du jeton Bearer
│       ├── auth.js             # Connexion, inscription, garde de session, déconnexion
│       ├── tasks.js            # CRUD tâches et catégories, filtres et tris
│       ├── dashboard.js        # Statistiques, notifications et calendrier mensuel
│       └── main.js             # Routeur de vues, recherche globale et paramètres
│
├── backend/
│   ├── app/
│   │   ├── config.py           # Configuration par variables d'environnement (.env)
│   │   ├── database.py         # Moteur SQLAlchemy, sessions et PRAGMA SQLite
│   │   ├── dependencies.py     # Dépendances FastAPI (JWT Bearer + utilisateur courant)
│   │   ├── main.py             # Application FastAPI, CORS, gestion centralisée des erreurs
│   │   ├── models/             # Modèles ORM User, RevokedToken, Task, Category
│   │   ├── schemas/            # Validation Pydantic (requêtes et réponses)
│   │   ├── services/           # Logique métier et isolation par propriétaire
│   │   └── routes/             # Endpoints REST (/auth, /tasks, /categories, /stats)
│   ├── tests/
│   │   ├── conftest.py         # Fixtures isolées SQLite en mémoire
│   │   ├── test_auth.py        # Tests d'authentification, JWT et profil
│   │   ├── test_tasks.py       # Tests CRUD tâches, filtres, tris et autorisations
│   │   └── test_categories_stats.py # Tests catégories et statistiques
│   ├── .env.example            # Modèle de configuration environnementale
│   └── requirements.txt        # Dépendances Python
│
├── docs/
│   ├── api.md                  # Spécification détaillée de l'API REST
│   ├── features.md             # Détail des fonctionnalités
│   ├── installation.md         # Guide d'installation Linux / Windows et PostgreSQL
│   └── screenshots/            # Captures d'écran de l'application
├── .gitignore
├── LICENSE
└── README.md
```

---

## Prérequis

- Python **3.11+** (`python3 --version`)
- `pip` et `venv`
- Git

---

## Installation (Linux et Windows)

### 1. Cloner le dépôt

```bash
git clone https://github.com/bombirigael1-lang/Taskify.git
cd Taskify/backend
```

### 2. Créer et activer l'environnement virtuel

**Linux / macOS :**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell) :**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Installer les dépendances

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configurer les variables d'environnement

Copiez le fichier modèle et générez une clé secrète :

```bash
# Linux / macOS
cp .env.example .env

# Windows PowerShell
Copy-Item .env.example .env
```

Générez un secret aléatoire et renseignez-le dans `backend/.env` :

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Variables principales dans `backend/.env` :

- `SECRET_KEY` : clé de signature JWT (minimum 32 caractères, obligatoire en production)
- `ACCESS_TOKEN_EXPIRE_MINUTES` : durée de validité des jetons (défaut : `60`)
- `DATABASE_URL` : chaîne SQLAlchemy (`sqlite:///./mytasks.db` par défaut, ou URL PostgreSQL)
- `CORS_ORIGINS` : origines autorisées séparées par des virgules

---

## Démarrage

### Démarrer le backend (FastAPI + Uvicorn)

Depuis `backend/` (environnement virtuel activé) :

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Le backend sert également le frontend par défaut sur `http://127.0.0.1:8000/`.

### Démarrer le frontend séparément (optionnel)

Si vous souhaitez servir le frontend indépendamment depuis `frontend/` :

```bash
cd ../frontend
python3 -m http.server 5500
```

Ouvrez ensuite `http://127.0.0.1:5500/`.

---

## Exécution des tests

Depuis le dossier `backend/` :

```bash
pytest -v
```

Les tests utilisent une base SQLite en mémoire isolée par test et couvrent l'authentification, la révocation des jetons, la validation des données, l'isolation stricte entre utilisateurs, le CRUD complet et les statistiques.

---

## Documentation de l'API

- Documentation interactive Swagger UI : `http://127.0.0.1:8000/docs`
- Documentation ReDoc : `http://127.0.0.1:8000/redoc`
- Référence complète des endpoints : [docs/api.md](docs/api.md)
- Guide d'installation détaillé : [docs/installation.md](docs/installation.md)
- Détail des fonctionnalités : [docs/features.md](docs/features.md)

---

## Captures d'écran 

Les captures d'écran de l'interface sombre sont disponibles dans `docs/screenshots/` :

- Page de présentation : `docs/screenshots/landing.png`
- Tableau de bord : `docs/screenshots/dashboard.png`
- Page de connexion : `docs/screenshots/login.png`

---

## Licence

Ce projet est distribué sous licence MIT. Consultez le fichier [LICENSE](LICENSE) pour plus de détails.
