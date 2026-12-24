import os
import tempfile
from datetime import date, timedelta

# Point DB to a temp file before importing app
tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
tmp_db.close()
os.environ["HABITQUEST_DB_PATH"] = tmp_db.name

from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db

init_db()
client = TestClient(app)


def test_full_user_isolation_streaks_and_backup():
    # 1. Sign up User A
    res_a = client.post("/api/v1/auth/signup", json={
        "name": "Alice",
        "email": "alice@example.com",
        "password": "password123",
    })
    assert res_a.status_code == 201
    token_a = res_a.json()["token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # 2. Sign up User B
    res_b = client.post("/api/v1/auth/signup", json={
        "name": "Bob",
        "email": "bob@example.com",
        "password": "password123",
    })
    assert res_b.status_code == 201
    token_b = res_b.json()["token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # 3. User A creates a routine
    r_create = client.post("/api/v1/routines", headers=headers_a, json={
        "title": "Deep Work",
        "category": "Focus",
        "target_days_per_week": 3,
        "reminder_time": "09:00",
    })
    assert r_create.status_code == 201
    rid = r_create.json()["routine"]["id"]

    # 4. Row-level policy check: User B cannot edit or delete User A's routine
    assert client.put(f"/api/v1/routines/{rid}", headers=headers_b, json={"title": "Hacked"}).status_code == 404
    assert client.delete(f"/api/v1/routines/{rid}", headers=headers_b).status_code == 404

    # 5. Toggle check-ins for today and yesterday -> 2d daily streak
    today = date.today()
    yesterday = (today - timedelta(days=1)).isoformat()
    assert client.post("/api/v1/checkins/toggle", headers=headers_a, json={"routine_id": rid}).json()["checked"] is True
    assert client.post("/api/v1/checkins/toggle", headers=headers_a, json={"routine_id": rid, "checkin_date": yesterday}).json()["checked"] is True

    dash = client.get("/api/v1/analytics/dashboard", headers=headers_a).json()
    assert dash["summary"]["completed_today"] == 1
    assert dash["routines"][0]["daily_streak"] == 2
    assert len(dash["matrix_30d"]) == 30
    assert len(dash["velocity_7d"]) == 7

    # 6. Export JSON & CSV
    exp_json = client.get("/api/v1/backup/export?format=json", headers=headers_a)
    assert exp_json.status_code == 200
    assert exp_json.json()["routines"][0]["title"] == "Deep Work"

    exp_csv = client.get("/api/v1/backup/export?format=csv", headers=headers_a)
    assert exp_csv.status_code == 200
    assert "Deep Work" in exp_csv.text

    # 7. Import JSON into User B
    imp = client.post("/api/v1/backup/import/json", headers=headers_b, json={
        "routines": exp_json.json()["routines"],
        "replace_existing": False,
    })
    assert imp.status_code == 200
    assert imp.json()["imported_routines"] == 1
    assert imp.json()["imported_checkins"] == 2
