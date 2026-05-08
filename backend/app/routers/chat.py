from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.database import get_db
from app.middleware.auth import CurrentUser, get_current_user
from app.models.schemas import (
    ConversationResponse,
    MessageResponse,
    SendMessageRequest,
    StartChatRequest,
)
from app.services.chat_service import stream_chat_response

router = APIRouter(prefix="/chat", tags=["chat"])


async def _verify_conversation_ownership(conversation_id: str, parent_id: str) -> None:
    """Verify that a conversation belongs to a child of the given parent."""
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT c.id FROM conversations c
               JOIN children ch ON ch.id = c.child_id
               WHERE c.id = ? AND ch.parent_id = ?""",
            (conversation_id, parent_id),
        )
        if not await cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")


@router.post("/start", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def start_conversation(
    body: StartChatRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> ConversationResponse:
    """Create a new conversation for a child on a given topic."""
    async with get_db() as db:
        # Verify the child belongs to this parent
        cursor = await db.execute(
            "SELECT id FROM children WHERE id = ? AND parent_id = ?",
            (body.child_id, current_user.user_id),
        )
        if not await cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Child not found")

        conv_id = str(uuid4())
        await db.execute(
            "INSERT INTO conversations (id, child_id, topic, language) VALUES (?, ?, ?, ?)",
            (conv_id, body.child_id, body.topic, body.language),
        )
        await db.commit()

        cursor = await db.execute("SELECT * FROM conversations WHERE id = ?", (conv_id,))
        row = await cursor.fetchone()

    return ConversationResponse(**dict(row))


@router.post("/message")
async def send_message(
    body: SendMessageRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> StreamingResponse:
    """Send a message and stream the AI tutor's response via SSE."""
    await _verify_conversation_ownership(body.conversation_id, current_user.user_id)

    return StreamingResponse(
        stream_chat_response(body.conversation_id, body.content),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/history/{conversation_id}", response_model=list[MessageResponse])
async def get_chat_history(
    conversation_id: str,
    current_user: CurrentUser = Depends(get_current_user),
) -> list[MessageResponse]:
    """Return all messages for a conversation, verifying parent ownership."""
    await _verify_conversation_ownership(conversation_id, current_user.user_id)

    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at",
            (conversation_id,),
        )
        rows = await cursor.fetchall()

    return [MessageResponse(**dict(m)) for m in rows]
