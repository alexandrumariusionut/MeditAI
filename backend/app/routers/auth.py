import hashlib
import os
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status

from app.database import get_db
from app.middleware.auth import CurrentUser, create_access_token, get_current_user
from app.models.schemas import (
    AddChildRequest,
    ChildProfile,
    EditChildRequest,
    LoginRequest,
    RegisterParentRequest,
    TokenResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    """Hash a password with PBKDF2-HMAC-SHA256. Returns (hash_hex, salt_hex)."""
    if salt is None:
        salt = os.urandom(32)
    pw_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return pw_hash.hex(), salt.hex()


def _verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored 'salt_hex:hash_hex' string."""
    salt_hex, hash_hex = stored_hash.split(":")
    salt = bytes.fromhex(salt_hex)
    computed, _ = _hash_password(password, salt)
    return computed == hash_hex


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_parent(body: RegisterParentRequest) -> TokenResponse:
    """Create a new parent account and return a JWT token."""
    user_id = str(uuid4())
    pw_hash, salt_hex = _hash_password(body.password)
    # Store as "salt:hash" so we can verify later
    stored = f"{salt_hex}:{pw_hash}"

    async with get_db() as db:
        # Check if email already exists
        cursor = await db.execute("SELECT id FROM parents WHERE email = ?", (body.email,))
        if await cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

        await db.execute(
            "INSERT INTO parents (id, email, password_hash, name) VALUES (?, ?, ?, ?)",
            (user_id, body.email, stored, body.name),
        )
        await db.commit()

    token = create_access_token(user_id, body.email)
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest) -> TokenResponse:
    """Authenticate a parent and return a JWT token."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT id, email, password_hash FROM parents WHERE email = ?", (body.email,)
        )
        row = await cursor.fetchone()

    if not row or not _verify_password(body.password, row["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token = create_access_token(row["id"], row["email"])
    return TokenResponse(access_token=token)


@router.post("/add-child", response_model=ChildProfile, status_code=status.HTTP_201_CREATED)
async def add_child(
    body: AddChildRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> ChildProfile:
    """Add a child profile linked to the authenticated parent."""
    child_id = str(uuid4())

    async with get_db() as db:
        await db.execute(
            "INSERT INTO children (id, parent_id, name, grade) VALUES (?, ?, ?, ?)",
            (child_id, current_user.user_id, body.name, body.grade),
        )
        await db.commit()
        cursor = await db.execute("SELECT * FROM children WHERE id = ?", (child_id,))
        row = await cursor.fetchone()

    return ChildProfile(**dict(row))


@router.get("/children", response_model=list[ChildProfile])
async def list_children(
    current_user: CurrentUser = Depends(get_current_user),
) -> list[ChildProfile]:
    """Return all children belonging to the authenticated parent."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM children WHERE parent_id = ?", (current_user.user_id,)
        )
        rows = await cursor.fetchall()

    return [ChildProfile(**dict(r)) for r in rows]


@router.put("/edit-child/{child_id}", response_model=ChildProfile)
async def edit_child(
    child_id: str,
    body: EditChildRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> ChildProfile:
    """Update a child's name and/or grade."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM children WHERE id = ? AND parent_id = ?",
            (child_id, current_user.user_id),
        )
        row = await cursor.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Child not found")

        updates = {}
        if body.name is not None:
            updates["name"] = body.name
        if body.grade is not None:
            updates["grade"] = body.grade

        if not updates:
            return ChildProfile(**dict(row))

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [child_id]
        await db.execute(f"UPDATE children SET {set_clause} WHERE id = ?", values)
        await db.commit()

        cursor = await db.execute("SELECT * FROM children WHERE id = ?", (child_id,))
        row = await cursor.fetchone()

    return ChildProfile(**dict(row))
