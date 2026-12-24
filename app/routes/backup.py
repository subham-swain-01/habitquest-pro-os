import csv
import io
import json
from datetime import date
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response

from app.database import db_session
from app.schemas import ImportJSONPayload
from app.security import get_current_user

router = APIRouter(prefix="/api/v1/backup", tags=["backup"])
VALID_CATEGORIES = {"Health", "Focus", "Mindset", "Personal"}


@router.get("/export")
def export_backup(
    format: str = Query("json", pattern="^(json|csv)$"),
    current_user: dict = Depends(get_current_user),
):
    with db_session() as conn:
        routines = [
            dict(r)
            for r in conn.execute(
                "SELECT id, title, category, target_days_per_week, reminder_time, notes, created_at FROM routines WHERE user_id = ? AND archived = 0 ORDER BY id ASC",
                (current_user["id"],),
            ).fetchall()
        ]
        checkins = [
            dict(c)
            for c in conn.execute(
                "SELECT routine_id, checkin_date FROM checkins WHERE user_id = ? ORDER BY checkin_date ASC",
                (current_user["id"],),
            ).fetchall()
        ]

    checkins_by_routine = {}
    for c in checkins:
        checkins_by_routine.setdefault(c["routine_id"], []).append(c["checkin_date"])

    today_str = date.today().isoformat()

    if format == "json":
        payload = {
            "app": "HabitQuest PRO // OS",
            "version": "1.0",
            "exported_at": today_str,
            "user": {"name": current_user["name"], "email": current_user["email"]},
            "routines": [
                {
                    "title": r["title"],
                    "category": r["category"],
                    "target_days_per_week": r["target_days_per_week"],
                    "reminder_time": r["reminder_time"] or "",
                    "notes": r["notes"] or "",
                    "checkins": checkins_by_routine.get(r["id"], []),
                }
                for r in routines
            ],
        }
        return Response(
            content=json.dumps(payload, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="habitquest-backup-{today_str}.json"'},
        )

    # CSV export
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["title", "category", "target_days_per_week", "reminder_time", "notes", "checkin_dates"])
    for r in routines:
        dates_joined = ";".join(checkins_by_routine.get(r["id"], []))
        writer.writerow([
            r["title"],
            r["category"],
            r["target_days_per_week"],
            r["reminder_time"] or "",
            r["notes"] or "",
            dates_joined,
        ])
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="habitquest-backup-{today_str}.csv"'},
    )


@router.post("/import/json")
def import_json(payload: ImportJSONPayload, current_user: dict = Depends(get_current_user)):
    imported_routines = 0
    imported_checkins = 0
    with db_session() as conn:
        if payload.replace_existing:
            conn.execute("DELETE FROM routines WHERE user_id = ?", (current_user["id"],))

        for item in payload.routines:
            cur = conn.execute(
                """
                INSERT INTO routines (user_id, title, category, target_days_per_week, reminder_time, notes)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    current_user["id"],
                    item.title.strip(),
                    item.category,
                    item.target_days_per_week,
                    item.reminder_time.strip(),
                    item.notes.strip(),
                ),
            )
            rid = cur.lastrowid
            imported_routines += 1
            for d_str in item.checkins:
                try:
                    date.fromisoformat(d_str)
                except ValueError:
                    continue
                conn.execute(
                    "INSERT OR IGNORE INTO checkins (user_id, routine_id, checkin_date) VALUES (?, ?, ?)",
                    (current_user["id"], rid, d_str),
                )
                imported_checkins += 1

    return {"imported_routines": imported_routines, "imported_checkins": imported_checkins}


@router.post("/import/csv")
async def import_csv(
    file: UploadFile = File(...),
    replace_existing: bool = Query(False),
    current_user: dict = Depends(get_current_user),
):
    raw = (await file.read()).decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(raw))
    imported_routines = 0
    imported_checkins = 0

    with db_session() as conn:
        if replace_existing:
            conn.execute("DELETE FROM routines WHERE user_id = ?", (current_user["id"],))

        for row in reader:
            title = (row.get("title") or "").strip()
            if not title:
                continue
            category = (row.get("category") or "Focus").strip().title()
            if category not in VALID_CATEGORIES:
                category = "Focus"
            try:
                target = max(1, min(7, int(row.get("target_days_per_week") or 5)))
            except ValueError:
                target = 5
            reminder_time = (row.get("reminder_time") or "").strip()[:5]
            notes = (row.get("notes") or "").strip()[:300]

            cur = conn.execute(
                """
                INSERT INTO routines (user_id, title, category, target_days_per_week, reminder_time, notes)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (current_user["id"], title, category, target, reminder_time, notes),
            )
            rid = cur.lastrowid
            imported_routines += 1

            dates_raw = (row.get("checkin_dates") or "").strip()
            if dates_raw:
                for d_str in dates_raw.split(";"):
                    d_str = d_str.strip()
                    if not d_str:
                        continue
                    try:
                        date.fromisoformat(d_str)
                    except ValueError:
                        continue
                    conn.execute(
                        "INSERT OR IGNORE INTO checkins (user_id, routine_id, checkin_date) VALUES (?, ?, ?)",
                        (current_user["id"], rid, d_str),
                    )
                    imported_checkins += 1

    if imported_routines == 0:
        raise HTTPException(status_code=400, detail="No valid routines found in CSV file.")

    return {"imported_routines": imported_routines, "imported_checkins": imported_checkins}
