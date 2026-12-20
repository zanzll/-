from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash

from .db import DB
from .models import User


passwords = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)


def issue_token(user_id: int, key: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + timedelta(hours=12)},
        key,
        algorithm="HS256",
    )


def not_authenticated(message: str = "Войдите в аккаунт") -> HTTPException:
    return HTTPException(401, message, headers={"WWW-Authenticate": "Bearer"})


async def current_user(
    request: Request,
    db: DB,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise not_authenticated()
    try:
        claims = jwt.decode(
            credentials.credentials,
            request.app.state.key,
            algorithms=["HS256"],
            options={"require": ["sub", "iat", "exp"]},
        )
        user_id = int(claims["sub"])
        if not 0 < user_id < 2**63:
            raise ValueError
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise not_authenticated("Сессия входа недействительна или истекла") from None
    user = await db.get(User, user_id)
    if user is None:
        raise not_authenticated()
    return user


CurrentUser = Annotated[User, Depends(current_user)]
