from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from .db import DB
from .models import User
from .schemas import Credentials, Token
from .security import issue_token, not_authenticated, passwords


router = APIRouter(prefix="/auth", tags=["Аккаунт"])


@router.post("/register", status_code=201)
async def register(data: Credentials, request: Request, db: DB) -> Token:
    password_hash = await run_in_threadpool(passwords.hash, data.password)
    user = User(username=data.username, password_hash=password_hash)
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "Это имя пользователя уже занято") from None
    return Token(access_token=issue_token(user.id, request.app.state.key))


@router.post("/login")
async def login(data: Credentials, request: Request, db: DB) -> Token:
    user = await db.scalar(select(User).where(User.username == data.username))
    password_hash = user.password_hash if user else request.app.state.dummy_password
    valid = await run_in_threadpool(passwords.verify, data.password, password_hash)
    if user is None or not valid:
        raise not_authenticated("Неверное имя пользователя или пароль")
    return Token(access_token=issue_token(user.id, request.app.state.key))
