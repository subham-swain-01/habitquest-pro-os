from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, status

from app.database import db_session
from app.schemas import RoutineCreate, RoutineUpdate
from app.security import get_current_user

router = APIRouter(prefix="/api/v1/routines", tags=["routines"])

SAMPLE_ROUTINES = [
    ("Deep Work Block (90m)", "Focus", 5, "09:00", "Phone on airplane mode, single priority task."),
    ("Morning Mobility & Run", "Health", 5, "07:00", "20 minutes movement + hydration."),
    ("Evening Reflection Journal", "Mindset", 5, "21:00", "3 wins, 1 lesson, tomorrow's top priority."),
    ("Read 20 Pages", "Personal", 4, "21:30", "Non-fiction or technical book before sleep."),
    ("Zero-Inbox Triage", "Focus", 5, "17:30", "Clear notifications and prep next day's queue."),
]


@router.get("")
def list_routines(current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT id, user_id, title, category, target_days_per_week, reminder_time, notes, created_at, updated_at
            FROM routines
            WHERE user_id = ? AND archived = 0
            ORDER BY id ASC
            """,
            (current_user["id"],),
        ).fetchall()
    return {"routines": [dict(r) for r in rows]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_routine(payload: RoutineCreate, current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO routines (user_id, title, category, target_days_per_week, reminder_time, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                current_user["id"],
                payload.title.strip(),
                payload.category,
                payload.target_days_per_week,
                payload.reminder_time.strip(),
                payload.notes.strip(),
            ),
        )
        row = conn.execute(
            "SELECT id, user_id, title, category, target_days_per_week, reminder_time, notes, created_at, updated_at FROM routines WHERE id = ? AND user_id = ?",
            (cur.lastrowid, current_user["id"]),
        ).fetchone()
    return {"routine": dict(row)}


@router.put("/{routine_id}")
def update_routine(routine_id: int, payload: RoutineUpdate, current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        existing = conn.execute(
            "SELECT id FROM routines WHERE id = ? AND user_id = ? AND archived = 0",
            (routine_id, current_user["id"]),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Routine not found")

        updates = []
        params = []
        if payload.title is not None:
            updates.append("title = ?")
            params.append(payload.title.strip())
        if payload.category is not None:
            updates.append("category = ?")
            params.append(payload.category)
        if payload.target_days_per_week is not None:
            updates.append("target_days_per_week = ?")
            params.append(payload.target_days_per_week)
        if payload.reminder_time is not None:
            updates.append("reminder_time = ?")
            params.append(payload.reminder_time.strip())
        if payload.notes is not None:
            updates.append("notes = ?")
            params.append(payload.notes.strip())

        if updates:
            updates.append("updated_at = datetime('now')")
            params.extend([routine_id, current_user["id"]])
            conn.execute(
                f"UPDATE routines SET {', '.join(updates)} WHERE id = ? AND user_id = ?",
                tuple(params),
            )

        row = conn.execute(
            "SELECT id, user_id, title, category, target_days_per_week, reminder_time, notes, created_at, updated_at FROM routines WHERE id = ? AND user_id = ?",
            (routine_id, current_user["id"]),
        ).fetchone()
    return {"routine": dict(row)}


@router.delete("/{routine_id}")
def delete_routine(routine_id: int, current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        cur = conn.execute(
            "DELETE FROM routines WHERE id = ? AND user_id = ?",
            (routine_id, current_user["id"]),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Routine not found")
    return {"deleted": True, "id": routine_id}


@router.post("/sample", status_code=status.HTTP_201_CREATED)
def load_sample_routines(current_user: dict = Depends(get_current_user)):
    today = date.today()
    created_ids = []
    with db_session() as conn:
        for title, category, target, reminder, notes in SAMPLE_ROUTINES:
            cur = conn.execute(
                """
                INSERT INTO routines (user_id, title, category, target_days_per_week, reminder_time, notes)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (current_user["id"], title, category, target, reminder, notes),
            )
            created_ids.append(cur.lastrowid)

        # Seed a realistic few days of check-ins so analytics & consistency matrix come alive immediately
        seed_patterns = {
            0: [0, 1, 2, 3, 5, 6, 8, 9, 12],
            1: [0, 1, 2, 4, 5, 7, 10],
            2: [0, 2, 3, 4, 6, 9],
            3: [1, 3, 5, 8],
            4: [0, 1, 4, 6],
        }
        for idx, rid in enumerate(created_ids):
            for days_ago in seed_patterns.get(idx, []):
                d_str = (today - timedelta(days=days_ago)).isoformat()
                conn.execute(
                    "INSERT OR IGNORE INTO checkins (user_id, routine_id, checkin_date) VALUES (?, ?, ?)",
                    (current_user["id"], rid, d_str),
                )
    return {"created": len(created_ids)}
