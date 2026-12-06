"""Point d'entrée de l'application FastAPI MyTasks."""

from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import init_db
from app.routes import auth_router, categories_router, stats_router, tasks_router

logger = logging.getLogger("mytasks")
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialise le schéma de base de données au démarrage."""
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API REST sécurisée pour la gestion professionnelle des tâches MyTasks.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    """Formate proprement les erreurs de validation Pydantic."""
    errors = []
    for err in exc.errors():
        field = ".".join(str(loc) for loc in err.get("loc", []) if loc != "body")
        errors.append({"field": field or "request", "message": err.get("msg", "Donnée invalide")})
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Les données soumises sont invalides.",
            "errors": errors,
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException):
    """Uniformise les réponses JSON d'erreur HTTP."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers,
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    """Capture les erreurs internes sans exposer de détails sensibles."""
    logger.error("Erreur serveur inattendue (%s)", type(exc).__name__)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Une erreur interne est survenue."},
    )


@app.get("/health", tags=["Système"])
def health_check() -> dict[str, str]:
    """Vérifie que le serveur API répond."""
    return {"status": "ok", "service": settings.app_name}


api_v1_router = APIRouter(prefix=settings.api_v1_prefix)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(tasks_router)
api_v1_router.include_router(categories_router)
api_v1_router.include_router(stats_router)
app.include_router(api_v1_router)

_FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
if _FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIR), html=True), name="frontend")
