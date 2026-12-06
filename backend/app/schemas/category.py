"""Schémas Pydantic pour les catégories."""

from datetime import datetime
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


class CategoryBase(BaseModel):
    """Champs communs pour la création et la modification d'une catégorie."""

    name: str = Field(min_length=1, max_length=60)
    color: str = Field(default="#6366F1", min_length=7, max_length=7)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Le nom de la catégorie ne peut pas être vide.")
        return cleaned

    @field_validator("color")
    @classmethod
    def validate_color(cls, value: str) -> str:
        cleaned = value.strip()
        if not HEX_COLOR_RE.match(cleaned):
            raise ValueError("La couleur doit être au format hexadécimal (#RRGGBB).")
        return cleaned.upper()


class CategoryCreate(CategoryBase):
    """Données pour créer une catégorie personnalisée."""


class CategoryUpdate(BaseModel):
    """Données pour modifier une catégorie."""

    name: str | None = Field(default=None, min_length=1, max_length=60)
    color: str | None = Field(default=None, min_length=7, max_length=7)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Le nom de la catégorie ne peut pas être vide.")
        return cleaned

    @field_validator("color")
    @classmethod
    def validate_color(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not HEX_COLOR_RE.match(cleaned):
            raise ValueError("La couleur doit être au format hexadécimal (#RRGGBB).")
        return cleaned.upper()


class CategoryRead(BaseModel):
    """Représentation publique d'une catégorie avec compteur de tâches."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str
    is_default: bool
    task_count: int = 0
    created_at: datetime
