"""FastAPI dependencies for authentication and authorization (sync)."""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import Role, User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Return the logged-in user from the JWT, or raise 401."""
    payload = decode_token(token)
    if payload is None:
        raise _unauthorized()

    sub = payload.get("sub")
    if sub is None:
        raise _unauthorized()

    try:
        user_id = int(sub)
    except (TypeError, ValueError):
        raise _unauthorized()

    user = db.get(User, user_id)
    if user is None:
        raise _unauthorized()

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")
    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Alias for clarity: the current active user."""
    return current_user


def require_role(*allowed: Role):
    """Build a dependency that allows only the given roles."""
    async def checker(
        current_user: User = Depends(get_current_active_user),
    ) -> User:
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role: {[r.value for r in allowed]}",
            )
        return current_user

    return checker


require_admin = require_role(Role.ADMIN)
require_staff = require_role(Role.ADMIN, Role.TEACHER)
