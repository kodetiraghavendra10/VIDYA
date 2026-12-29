"""User registration, login, session verification, and logout endpoints (Cloud Firestore)."""

from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException

from app.firestore_db import Record, get_store
from app.schemas import (
    AuthLoginRequest,
    AuthRegisterRequest,
    AuthResponse,
    UserResponse,
)
from app.services.auth import (
    _extract_bearer_token,
    create_session,
    get_current_user,
    hash_password,
    normalize_email,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse)
def register_user(
    payload: AuthRegisterRequest,
    store: Any = Depends(get_store),
) -> AuthResponse:
    email = normalize_email(payload.email)
    name = payload.name.strip()
    if len(name) < 2:
        raise HTTPException(status_code=400, detail="Please enter your full name.")
    existing = store.get_user_by_email(email)
    if existing:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists. Please sign in instead.",
        )

    user = store.create_user(
        name=name,
        email=email,
        password_hash=hash_password(payload.password),
    )
    token = create_session(store, user.id)
    return AuthResponse(token=token, user=UserResponse.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login_user(
    payload: AuthLoginRequest,
    store: Any = Depends(get_store),
) -> AuthResponse:
    email = normalize_email(payload.email)
    user = store.get_user_by_email(email)
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password.",
        )
    token = create_session(store, user.id)
    return AuthResponse(token=token, user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserResponse)
def read_current_user(user: Record = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(user)


@router.post("/logout")
def logout_user(
    authorization: str | None = Header(default=None),
    store: Any = Depends(get_store),
) -> dict:
    token = _extract_bearer_token(authorization)
    if token:
        store.delete_session(token)
    return {"status": "signed_out"}
