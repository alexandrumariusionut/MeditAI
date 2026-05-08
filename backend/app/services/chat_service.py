import json
from collections.abc import AsyncGenerator
from uuid import uuid4

from anthropic import AsyncAnthropicBedrock

from app.config import get_settings
from app.database import get_db
from app.prompts.socratic import get_anti_answer_patterns, get_system_prompt
from app.services.math_verify import VerifyStatus, verify_math


async def _load_history(conversation_id: str) -> list[dict[str, str]]:
    """Load previous messages for a conversation from SQLite."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY created_at",
            (conversation_id,),
        )
        rows = await cursor.fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in rows]


async def _get_conversation_meta(conversation_id: str) -> dict:
    """Fetch conversation topic and child grade to build the system prompt."""
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT c.topic, c.language, ch.grade
               FROM conversations c
               JOIN children ch ON ch.id = c.child_id
               WHERE c.id = ?""",
            (conversation_id,),
        )
        row = await cursor.fetchone()
    return dict(row) if row else {}


async def stream_chat_response(
    conversation_id: str,
    user_message: str,
) -> AsyncGenerator[str, None]:
    """Stream a Claude response via AWS Bedrock as SSE events and persist messages."""
    settings = get_settings()
    # Use AWS credentials from environment/config (no API key needed)
    client = AsyncAnthropicBedrock(aws_region=settings.AWS_REGION)

    # Persist user message
    user_msg_id = str(uuid4())
    async with get_db() as db:
        await db.execute(
            "INSERT INTO messages (id, conversation_id, role, content) VALUES (?, ?, ?, ?)",
            (user_msg_id, conversation_id, "user", user_message),
        )
        await db.commit()

    # Build system prompt from conversation metadata
    meta = await _get_conversation_meta(conversation_id)
    language = meta.get("language", "ro")
    system_prompt = get_system_prompt(meta["grade"], meta["topic"], language)

    # Load conversation history (now includes the user message we just inserted)
    history = await _load_history(conversation_id)

    # Stream the response from Claude via Bedrock
    full_response = ""
    try:
        async with client.messages.stream(
            model=settings.BEDROCK_MODEL_ID,
            max_tokens=300,
            system=system_prompt,
            messages=history,
        ) as stream:
            async for text in stream.text_stream:
                full_response += text
                yield f"data: {json.dumps({'content': text})}\n\n"
    except Exception as e:
        yield f"data: {json.dumps({'error': str(e)})}\n\n"
        return

    # Verify math in the response
    verification = verify_math(full_response)
    if verification.status == VerifyStatus.FAIL:
        warning = (
            "\n\n⚠️ I detected a possible calculation error. Check the results!"
            if language == "en"
            else "\n\n⚠️ Am detectat o posibilă eroare de calcul. Verifică rezultatele!"
        )
        full_response += warning
        yield f"data: {json.dumps({'content': warning})}\n\n"

    # Persist assistant message
    assistant_msg_id = str(uuid4())
    async with get_db() as db:
        await db.execute(
            "INSERT INTO messages (id, conversation_id, role, content) VALUES (?, ?, ?, ?)",
            (assistant_msg_id, conversation_id, "assistant", full_response),
        )
        await db.commit()

    # Signal stream end
    yield f"data: {json.dumps({'done': True})}\n\n"
