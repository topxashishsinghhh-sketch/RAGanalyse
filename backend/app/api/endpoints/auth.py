"""Auth endpoints: login, current user, change password."""
import time
from collections import defaultdict
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user, get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import TokenResponse
from app.schemas.user import ChangePassword, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])

# Simple in-memory login limit: after MAX_ATTEMPTS failures in LOCK_SECONDS,
# block that email. Resets on restart (Phase 7 hardens this with a persistent store).
_attempts: dict[str, list[float]] = defaultdict(list)
MAX_ATTEMPTS = 5
LOCK_SECONDS = 300


def _is_locked(key: str) -> bool:
    now = time.time()
    _attempts[key] = [t for t in _attempts[key] if now - t < LOCK_SECONDS]
    return len(_attempts[key]) >= MAX_ATTEMPTS


def _note_failure(key: str) -> None:
    _attempts[key].append(time.time())


def _clear(key: str) -> None:
    _attempts.pop(key, None)


@router.post("/login", response_model=TokenResponse)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Log in with email (username) and password. Returns a JWT and the user."""
    key = form.username.strip().lower()
    if _is_locked(key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed attempts. Try again later.",
        )

    user = db.query(User).filter(User.email == form.username).first()
    if user is None or not verify_password(form.password, user.hashed_password):
        _note_failure(key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    _clear(key)
    user.last_login_at = datetime.now()
    db.commit()

    token = create_access_token({"sub": str(user.id)})
    return TokenResponse(access_token=token, user=UserRead.model_validate(user))


@router.get("/me", response_model=UserRead)
def me(current: User = Depends(get_current_active_user)):
    """Return the logged-in user's profile."""
    return current


@router.post("/change-password")
def change_password(
    payload: ChangePassword,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """Let a user change their own password."""
    if not verify_password(payload.old_password, current.hashed_password):
        raise HTTPException(status_code=400, detail="Old password is incorrect")
    if len(payload.new_password) < 8:
        raise HTTPException(status_code=400, detail="New password must be at least 8 characters")
    current.hashed_password = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated"}
