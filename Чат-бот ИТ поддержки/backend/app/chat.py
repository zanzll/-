from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response
from sqlalchemy import delete, select

from .bot import reply_to
from .db import DB
from .models import ChatSession, Message
from .schemas import ChatInput, Exchange, MessageOut, SessionOut
from .security import CurrentUser


router = APIRouter(prefix="/chat", tags=["Чат"])
SessionID = Annotated[int, Path(gt=0, le=2**63 - 1)]


async def require_session(db: DB, session_id: int, user_id: int) -> None:
    found = await db.scalar(
        select(ChatSession.id).where(ChatSession.id == session_id, ChatSession.user_id == user_id)
    )
    if found is None:
        raise HTTPException(404, "Диалог не найден")


@router.post("/session", status_code=201)
async def create_session(db: DB, user: CurrentUser) -> SessionOut:
    session = ChatSession(user_id=user.id)
    db.add(session)
    await db.commit()
    return SessionOut.model_validate(session)


@router.post("/message")
async def send_message(data: ChatInput, db: DB, user: CurrentUser) -> Exchange:
    await require_session(db, data.session_id, user.id)
    message = Message(session_id=data.session_id, sender="user", text=data.text)
    answer = Message(session_id=data.session_id, sender="bot", text=reply_to(data.text))
    db.add_all([message, answer])
    await db.commit()
    return Exchange(user=MessageOut.model_validate(message), bot=MessageOut.model_validate(answer))


@router.get("/history/{session_id}")
async def history(session_id: SessionID, db: DB, user: CurrentUser) -> list[MessageOut]:
    await require_session(db, session_id, user.id)
    rows = await db.scalars(select(Message).where(Message.session_id == session_id).order_by(Message.id))
    return [MessageOut.model_validate(row) for row in rows]


@router.delete("/history/{session_id}", status_code=204)
async def clear_history(session_id: SessionID, db: DB, user: CurrentUser) -> Response:
    await require_session(db, session_id, user.id)
    await db.execute(delete(Message).where(Message.session_id == session_id))
    await db.commit()
    return Response(status_code=204)
