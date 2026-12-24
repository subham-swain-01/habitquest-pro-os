from datetime import date
from fastapi import APIRouter, Depends, HTTPException

from app.database import db_session
from app.schemas import CheckinToggleRequest
from app.security import get_current_user

router = APIRouter(prefix="/api/v1/checkins", tags=["checkins"])


@router.post("/toggle")
def toggle_checkin(payload: CheckinToggleRequest, current_user: dict = Depends(get_current_user)):
    target_date = payload.checkin_date or date.today().isoformat()
    try:
        date.fromisoformat(target_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")

    with db_session() as conn:
        # Row-level ownership check
        routine = conn.execute(
            "SELECT id, title FROM routines WHERE id = ? AND user_id = ? AND archived = 0",
            (payload.routine_id, current_user["id"]),
        ).fetchone()
        if not routine:
            raise HTTPException(status_code=404, detail="Routine not found")

        existing = conn.execute(
            "SELECT id FROM checkins WHERE routine_id = ? AND user_id = ? AND checkin_date = ?",
            (payload.routine_id, current_user["id"], target_date),
        ).fetchone()

        if existing:
            conn.execute(
                "DELETE FROM checkins WHERE id = ? AND user_id = ?",
                (existing["id"], current_user["id"]),
            )
            checked = False
        else:
            conn.execute(
                "INSERT INTO checkins (user_id, routine_id, checkin_date) VALUES (?, ?, ?)",
                (current_user["id"], payload.routine_id, target_date),
            )
            checked = True

    return {
        "routine_id": payload.routine_id,
        "checkin_date": target_date,
        "checked": checked,
    }
