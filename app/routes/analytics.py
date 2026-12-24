from datetime import date
from fastapi import APIRouter, Depends

from app.analytics import build_dashboard_payload
from app.database import db_session
from app.security import get_current_user

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


@router.get("/dashboard")
def get_dashboard(current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        routines = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, user_id, title, category, target_days_per_week, reminder_time, notes, created_at, updated_at
                FROM routines
                WHERE user_id = ? AND archived = 0
                ORDER BY id ASC
                """,
                (current_user["id"],),
            ).fetchall()
        ]
        checkins = [
            dict(c)
            for c in conn.execute(
                """
                SELECT id, user_id, routine_id, checkin_date, created_at
                FROM checkins
                WHERE user_id = ?
                ORDER BY checkin_date DESC, id DESC
                """,
                (current_user["id"],),
            ).fetchall()
        ]

    return build_dashboard_payload(routines, checkins, date.today())
