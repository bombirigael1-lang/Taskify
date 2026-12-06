"""Routes d'authentification et de gestion du profil utilisateur."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_token_payload
from app.models.user import User
from app.schemas.user import TokenResponse, UserLogin, UserRead, UserRegister, UserUpdate
from app.services.auth_service import (
    authenticate_user,
    register_user,
    revoke_token,
    update_user_profile,
)

router = APIRouter(prefix="/auth", tags=["Authentification"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)) -> TokenResponse:
    """Crée un compte utilisateur avec ses catégories par défaut."""
    return register_user(db, payload)


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> TokenResponse:
    """Authentifie l'utilisateur et renvoie un jeton JWT."""
    return authenticate_user(db, payload)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    payload: dict = Depends(get_token_payload),
    db: Session = Depends(get_db),
) -> Response:
    """Révoque le jeton d'accès courant."""
    revoke_token(db, payload)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserRead, status_code=status.HTTP_200_OK)
def read_me(current_user: User = Depends(get_current_user)) -> User:
    """Retourne les informations du compte authentifié."""
    return current_user


@router.patch("/me", response_model=UserRead, status_code=status.HTTP_200_OK)
def patch_me(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    """Met à jour le profil ou les préférences d'affichage de l'utilisateur."""
    return update_user_profile(db, current_user, payload)
