import os
import secrets
from pathlib import Path


BACKEND = Path(__file__).resolve().parents[1]


def database_url() -> str:
    return os.getenv("DATABASE_URL") or f"sqlite+aiosqlite:///{(BACKEND / 'chat.db').as_posix()}"


def jwt_secret() -> str:
    configured = os.getenv("JWT_SECRET")
    if configured is not None:
        if len(configured.encode()) < 32:
            raise ValueError("JWT_SECRET должен содержать не менее 32 байт")
        return configured

    path = BACKEND / ".jwt-secret"
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        existing = path.read_text(encoding="utf-8").strip()
        if len(existing.encode()) < 32:
            raise ValueError("Некорректный ключ в .jwt-secret")
        return existing

    secret = secrets.token_urlsafe(48)
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        file.write(secret)
    return secret
