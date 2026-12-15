# Guide d'installation — Taskify

Ce guide détaille l'installation, la configuration et l'exécution locale de **Taskify** sous Linux et Windows.

## 1. Prérequis

- **Python 3.11+** (recommandé : Python 3.12 ou supérieur)
- **pip** et **venv**
- **Git**
- Navigateur web moderne (Chrome, Firefox, Edge, Safari)

## 2. Récupération du projet

```bash
git clone https://github.com/bombirigael1-lang/Taskify.git
cd Taskify
```

## 3. Configuration de l'environnement backend

### Sous Linux / macOS

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Sous Windows (PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Sous Windows (Invite de commandes `cmd`)

```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

## 4. Variables d'environnement

Copiez le fichier modèle `backend/.env.example` vers `backend/.env` :

```bash
# Linux / macOS
cp .env.example .env

# Windows PowerShell
Copy-Item .env.example .env
```

Générez une clé secrète JWT robuste :

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Éditez ensuite `backend/.env` :

```env
APP_NAME=Taskify
ENVIRONMENT=development
DEBUG=false
SECRET_KEY=<collez-la-cle-generee-de-64-caracteres>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
DATABASE_URL=sqlite:///./mytasks.db
CORS_ORIGINS=http://localhost:5500,http://127.0.0.1:5500,http://localhost:8000,http://127.0.0.1:8000
```

> **Note de sécurité :** le fichier `.env` est ignoré par Git (`.gitignore`). Ne committez jamais vos secrets ni vos fichiers `.db`.

## 5. Démarrage de l'application

### Option A : Démarrage unifié (Backend + Frontend servis par FastAPI)

Depuis `backend/` (avec l'environnement virtuel activé) :

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Accédez à :
- Application web : `http://127.0.0.1:8000/`
- Documentation Swagger : `http://127.0.0.1:8000/docs`
- Documentation ReDoc : `http://127.0.0.1:8000/redoc`

### Option B : Backend et Frontend séparés

Terminal 1 (Backend depuis `backend/`) :

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2 (Frontend depuis `frontend/`) :

```bash
python3 -m http.server 5500
```

Accédez ensuite à `http://127.0.0.1:5500/`.

## 6. Migration future vers PostgreSQL

L'application utilise **SQLAlchemy 2.0** sans requêtes SQL spécifiques à SQLite :

1. Installez le pilote PostgreSQL (`pip install psycopg[binary]`).
2. Mettez à jour `DATABASE_URL` dans `.env` :
   ```env
   DATABASE_URL=postgresql+psycopg://utilisateur:motdepasse@localhost:5432/mytasks
   ```
3. Démarrez l'API : les tables sont créées automatiquement au lancement via `init_db()` (ou via Alembic pour des migrations incrémentales en production).
