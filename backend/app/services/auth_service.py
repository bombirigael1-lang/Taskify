"""Service d'authentification : hashage Argon2, JWT et gestion des comptes."""

from datetime import datetime, timedelta, timezone
import uuid

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import HTTPException, status
import jwt
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.category import Category
from app.models.user import RevokedToken, User
from app.schemas.user import TokenResponse, UserLogin, UserRegister, UserRead, UserUpdate

_password_hasher = PasswordHasher()
_DUMMY_HASH = _password_hasher.hash("DummyPassword123!")

DEFAULT_CATEGORIES = (
    ("Personnel", "#6366F1"),
    ("Travail", "#22C55E"),
    ("Études", "#F59E0B"),
    ("Projets", "#818CF8"),
)


def hash_password(password: str) -> str:
    """Hash un mot de passe avec Argon2id."""
    return _password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Vérifie un mot de passe en clair face à un hash Argon2."""
    try:
        return _password_hasher.verify(hashed_password, plain_password)
    except VerifyMismatchError:
        return False


def create_access_token(user_id: int) -> tuple[str, int]:
    """Génère un JWT signé avec identifiant unique (jti) et expiration."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires_delta = timedelta(minutes=settings.access_token_expire_minutes)
    expire_at = now + expires_delta

    payload = {
        "sub": str(user_id),
        "jti": uuid.uuid4().hex,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire_at.timestamp()),
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)
    return token, settings.access_token_expire_minutes * 60


def decode_access_token(token: str) -> dict:
    """Décode et valide la signature et l'expiration d'un JWT."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp", "jti", "type"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expirée. Veuillez vous reconnecter.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Jeton d'authentification invalide.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Type de jeton non autorisé.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload


def _seed_default_categories(db: Session, user_id: int) -> None:
    """Crée les catégories initiales pour chaque nouvel utilisateur."""
    for name, color in DEFAULT_CATEGORIES:
        db.add(
            Category(
                name=name,
                color=color,
                is_default=True,
                user_id=user_id,
            )
        )


def register_user(db: Session, payload: UserRegister) -> TokenResponse:
    """Inscrit un nouvel utilisateur et retourne un jeton d'accès."""
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Un compte existe déjà avec cette adresse e-mail.",
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.flush()
    _seed_default_categories(db, user.id)
    db.commit()
    db.refresh(user)

    token, expires_in = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserRead.model_validate(user),
    )


def authenticate_user(db: Session, payload: UserLogin) -> TokenResponse:
    """Authentifie un utilisateur et génère un jeton JWT."""
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None:
        # Limite la fuite temporelle si l'adresse e-mail n'existe pas.
        verify_password(payload.password, _DUMMY_HASH)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou mot de passe incorrect.",
        )

    if not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou mot de passe incorrect.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ce compte utilisateur est désactivé.",
        )

    token, expires_in = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserRead.model_validate(user),
    )


def revoke_token(db: Session, payload: dict) -> None:
    """Enregistre l'identifiant du jeton (jti) comme révoqué."""
    jti = payload.get("jti")
    exp_ts = payload.get("exp")
    if not jti or not exp_ts:
        return

    # Purge opportuniste des jetons déjà expirés.
    now = datetime.now(timezone.utc)
    db.execute(delete(RevokedToken).where(RevokedToken.expires_at < now))

    already_revoked = db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
    if already_revoked is None:
        db.add(
            RevokedToken(
                jti=jti,
                expires_at=datetime.fromtimestamp(exp_ts, tz=timezone.utc),
            )
        )
        db.commit()


def is_token_revoked(db: Session, jti: str) -> bool:
    """Vérifie si un identifiant JWT figure dans la liste de révocation."""
    return db.scalar(select(RevokedToken.id).where(RevokedToken.jti == jti)) is not None


def update_user_profile(db: Session, user: User, payload: UserUpdate) -> User:
    """Met à jour les informations et préférences du compte connecté."""
    if payload.email is not None and payload.email != user.email:
        conflict = db.scalar(select(User).where(User.email == payload.email, User.id != user.id))
        if conflict is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cette adresse e-mail est déjà utilisée.",
            )
        user.email = payload.email

    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.compact_mode is not None:
        user.compact_mode = payload.compact_mode
    if payload.show_completed_in_dashboard is not None:
        user.show_completed_in_dashboard = payload.show_completed_in_dashboard
    if payload.overdue_notifications is not None:
        user.overdue_notifications = payload.overdue_notifications

    db.commit()
    db.refresh(user)
    return user
