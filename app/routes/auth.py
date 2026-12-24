from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.database import db_session
from app.schemas import LoginRequest, SignupRequest, UserSettingsUpdate
from app.security import (
    COOKIE_NAME,
    TOKEN_TTL_SECONDS,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=TOKEN_TTL_SECONDS,
        path="/",
    )


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, response: Response):
    email = payload.email.strip().lower()
    name = payload.name.strip()
    pw_hash, salt = hash_password(payload.password)

    with db_session() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )
        cur = conn.execute(
            """
            INSERT INTO users (name, email, password_hash, password_salt)
            VALUES (?, ?, ?, ?)
            """,
            (name, email, pw_hash, salt),
        )
        user_id = cur.lastrowid
        user = dict(
            conn.execute(
                "SELECT id, name, email, theme, notifications_enabled, email_reminders_enabled, default_reminder_time, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        )

    token = create_access_token(user["id"], user["email"])
    _set_auth_cookie(response, token)
    return {"user": user, "token": token}


@router.post("/login")
def login(payload: LoginRequest, response: Response):
    email = payload.email.strip().lower()
    with db_session() as conn:
        row = conn.execute(
            "SELECT id, name, email, password_hash, password_salt, theme, notifications_enabled, email_reminders_enabled, default_reminder_time, created_at FROM users WHERE email = ?",
            (email,),
        ).fetchone()
        if not row or not verify_password(payload.password, row["password_hash"], row["password_salt"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        user = {
            "id": row["id"],
            "name": row["name"],
            "email": row["email"],
            "theme": row["theme"],
            "notifications_enabled": bool(row["notifications_enabled"]),
            "email_reminders_enabled": bool(row["email_reminders_enabled"]),
            "default_reminder_time": row["default_reminder_time"],
            "created_at": row["created_at"],
        }

    token = create_access_token(user["id"], user["email"])
    _set_auth_cookie(response, token)
    return {"user": user, "token": token}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return {"status": "logged_out"}


@router.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    current_user["notifications_enabled"] = bool(current_user["notifications_enabled"])
    current_user["email_reminders_enabled"] = bool(current_user.get("email_reminders_enabled", 0))
    return {"user": current_user}


@router.patch("/settings")
def update_settings(payload: UserSettingsUpdate, current_user: dict = Depends(get_current_user)):
    updates = []
    params = []
    if payload.theme is not None:
        updates.append("theme = ?")
        params.append(payload.theme)
    if payload.notifications_enabled is not None:
        updates.append("notifications_enabled = ?")
        params.append(1 if payload.notifications_enabled else 0)
    if payload.email_reminders_enabled is not None:
        updates.append("email_reminders_enabled = ?")
        params.append(1 if payload.email_reminders_enabled else 0)
    if payload.default_reminder_time is not None:
        updates.append("default_reminder_time = ?")
        params.append(payload.default_reminder_time)

    if updates:
        params.append(current_user["id"])
        with db_session() as conn:
            conn.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", tuple(params))
            row = conn.execute(
                "SELECT id, name, email, theme, notifications_enabled, email_reminders_enabled, default_reminder_time, created_at FROM users WHERE id = ?",
                (current_user["id"],),
            ).fetchone()
            user = dict(row)
            user["notifications_enabled"] = bool(user["notifications_enabled"])
            user["email_reminders_enabled"] = bool(user.get("email_reminders_enabled", 0))
            return {"user": user}

    current_user["notifications_enabled"] = bool(current_user["notifications_enabled"])
    current_user["email_reminders_enabled"] = bool(current_user.get("email_reminders_enabled", 0))
    return {"user": current_user}
