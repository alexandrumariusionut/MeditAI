from datetime import datetime

from pydantic import BaseModel, Field


# ── Auth requests ──────────────────────────────────────────────
class RegisterParentRequest(BaseModel):
    email: str
    password: str
    name: str


class LoginRequest(BaseModel):
    email: str
    password: str


class AddChildRequest(BaseModel):
    name: str
    grade: int = Field(ge=1, le=8)


class EditChildRequest(BaseModel):
    name: str | None = None
    grade: int | None = Field(default=None, ge=1, le=8)


# ── Auth responses ─────────────────────────────────────────────
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ── Chat requests ──────────────────────────────────────────────
class StartChatRequest(BaseModel):
    child_id: str
    topic: str
    language: str = "ro"


class SendMessageRequest(BaseModel):
    conversation_id: str
    content: str


# ── Response models ────────────────────────────────────────────
class ParentProfile(BaseModel):
    id: str
    email: str
    name: str
    created_at: datetime | None = None


class ChildProfile(BaseModel):
    id: str
    parent_id: str
    name: str
    grade: int
    created_at: datetime | None = None


class ConversationResponse(BaseModel):
    id: str
    child_id: str
    topic: str
    language: str = "ro"
    created_at: datetime | None = None


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    created_at: datetime | None = None
