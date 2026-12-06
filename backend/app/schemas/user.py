"""Schémas Pydantic pour l'authentification et le profil utilisateur."""

from datetime import datetime
import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserRegister(BaseModel):
    """Données requises pour créer un compte utilisateur."""

    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Le nom complet doit contenir au moins 2 caractères.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        if not re.search(r"[A-Z]", value):
            raise ValueError("Le mot de passe doit contenir au moins une majuscule.")
        if not re.search(r"[a-z]", value):
            raise ValueError("Le mot de passe doit contenir au moins une minuscule.")
        if not re.search(r"\d", value):
            raise ValueError("Le mot de passe doit contenir au moins un chiffre.")
        return value


class UserLogin(BaseModel):
    """Identifiants de connexion."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class UserUpdate(BaseModel):
    """Mise à jour du profil et des préférences d'affichage."""

    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None
    compact_mode: bool | None = None
    show_completed_in_dashboard: bool | None = None
    overdue_notifications: bool | None = None

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Le nom complet doit contenir au moins 2 caractères.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> str | None:
        if value is None:
            return None
        return str(value).strip().lower()


class UserRead(BaseModel):
    """Représentation publique d'un utilisateur."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    is_active: bool
    compact_mode: bool
    show_completed_in_dashboard: bool
    overdue_notifications: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """Réponse renvoyée après connexion ou inscription réussie."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserRead
