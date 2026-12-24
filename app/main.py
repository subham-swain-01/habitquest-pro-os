import asyncio
from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import db_session, ensure_email_column, init_db
from app.notifier import is_smtp_configured, send_routine_reminder
from app.routes import analytics, auth, backup, checkins, notifications, routines

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

_sent_email_keys = set()


async def _gmail_reminder_loop():
    """Checks every 30s for unchecked routines matching the current HH:MM and sends Gmail reminders."""
    while True:
        try:
            if is_smtp_configured():
                now = datetime.now()
                current_hm = now.strftime("%H:%M")
                today_str = date.today().isoformat()

                with db_session() as conn:
                    rows = conn.execute(
                        """
                        SELECT r.id AS routine_id, r.title, r.category, r.reminder_time,
                               u.id AS user_id, u.name, u.email, u.default_reminder_time
                        FROM routines r
                        JOIN users u ON u.id = r.user_id
                        WHERE r.archived = 0
                          AND u.email_reminders_enabled = 1
                          AND NOT EXISTS (
                              SELECT 1 FROM checkins c
                              WHERE c.routine_id = r.id AND c.checkin_date = ?
                          )
                        """,
                        (today_str,),
                    ).fetchall()

                for row in rows:
                    target_hm = (row["reminder_time"] or row["default_reminder_time"] or "20:00").strip()
                    fire_key = f"{today_str}_{row['user_id']}_{row['routine_id']}_{target_hm}"
                    if target_hm == current_hm and fire_key not in _sent_email_keys:
                        _sent_email_keys.add(fire_key)
                        await asyncio.to_thread(
                            send_routine_reminder,
                            row["email"],
                            row["name"],
                            row["title"],
                            row["category"],
                        )
        except Exception as exc:
            print("Reminder loop error:", exc)
        await asyncio.sleep(30)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    ensure_email_column()
    task = asyncio.create_task(_gmail_reminder_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(
    title="HabitQuest PRO // OS",
    version="1.1.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


app.include_router(auth.router)
app.include_router(routines.router)
app.include_router(checkins.router)
app.include_router(analytics.router)
app.include_router(backup.router)
app.include_router(notifications.router)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def serve_spa():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/v1/health")
def health_check():
    return {"status": "ok", "app": "HabitQuest PRO // OS", "smtp_configured": is_smtp_configured()}
