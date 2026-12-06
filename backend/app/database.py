"""Configuration SQLAlchemy et gestion des sessions de base de données."""

from collections.abc import Generator
from typing import Any

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Classe de base pour tous les modèles ORM SQLAlchemy."""


def _build_engine():
    settings = get_settings()
    connect_args: dict[str, Any] = {}
    if settings.database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    db_engine = create_engine(
        settings.database_url,
        connect_args=connect_args,
        pool_pre_ping=True,
    )

    if settings.database_url.startswith("sqlite"):
        @event.listens_for(db_engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return db_engine


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Fournit une session SQLAlchemy par requête et la ferme proprement."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_user_columns(db_engine) -> None:
    """Ajoute de manière sûre les nouvelles colonnes manquantes sur une base existante."""
    inspector = inspect(db_engine)
    if "users" not in inspector.get_table_names():
        return
    existing_cols = {col["name"] for col in inspector.get_columns("users")}
    if "overdue_notifications" not in existing_cols:
        with db_engine.begin() as conn:
            conn.execute(
                text(
                    "ALTER TABLE users ADD COLUMN overdue_notifications BOOLEAN NOT NULL DEFAULT 1"
                )
            )


def init_db(target_engine=None) -> None:
    """Crée toutes les tables déclarées dans la base de données."""
    from app import models  # noqa: F401

    db_engine = target_engine or engine
    Base.metadata.create_all(bind=db_engine)
    _ensure_user_columns(db_engine)
