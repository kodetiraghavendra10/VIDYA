"""Authentication helpers: scrypt password hashing and Cloud Firestore session tokens."""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Depends, Header, HTTPException

from app.firestore_db import Record, get_store

SESSION_DAYS = 7
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(email: str) -> str:
    cleaned = (email or "").strip().lower()
    if not _EMAIL_RE.match(cleaned):
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    return cleaned


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1)
    return f"scrypt${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, salt_b64, digest_b64 = stored_hash.split("$", 2)
        if scheme != "scrypt":
            return False
        salt = base64.b64decode(salt_b64.encode())
        expected = base64.b64decode(digest_b64.encode())
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def create_session(store: Any, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)
    store.create_session(token=token, user_id=user_id, expires_at=expires_at)
    return token


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip() or None
    return None


def _lookup_user(store: Any, token: str | None) -> Record | None:
    if not token:
        return None
    session_row = store.get_session(token)
    if not session_row:
        return None
    exp = session_row.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        store.delete_session(token)
        return None
    return store.get_user(session_row.user_id)


def get_optional_user(
    authorization: str | None = Header(default=None),
    store: Any = Depends(get_store),
) -> Record | None:
    token = _extract_bearer_token(authorization)
    return _lookup_user(store, token)


def get_current_user(
    authorization: str | None = Header(default=None),
    store: Any = Depends(get_store),
) -> Record:
    token = _extract_bearer_token(authorization)
    user = _lookup_user(store, token)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Please sign in to continue.",
        )
    return user
