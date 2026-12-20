from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_serializer, field_validator


class Credentials(BaseModel):
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=32)]
    password: Annotated[str, Field(min_length=8, max_length=128)]

    @field_validator("password")
    @classmethod
    def nonblank_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Введите пароль")
        return value


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class ChatInput(BaseModel):
    session_id: Annotated[int, Field(gt=0, le=2**63 - 1, strict=True)]
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class Timestamped(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime

    @field_serializer("created_at")
    def timestamp(self, value: datetime) -> str:
        return value.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")


class SessionOut(Timestamped):
    pass


class MessageOut(Timestamped):
    sender: Literal["user", "bot"]
    text: str


class Exchange(BaseModel):
    user: MessageOut
    bot: MessageOut
