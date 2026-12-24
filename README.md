# HabitQuest PRO // OS

A local-first, obsidian-dark habit & routine operating system built with **FastAPI**, **SQLite**, **IndexedDB**, and **Vanilla HTML/CSS/JS** (zero build step, zero C-compiler dependencies on Windows).

## Features Included
- **User Management**: Sign up, login, logout with PBKDF2-HMAC-SHA256 salted password hashing and signed HttpOnly/Bearer tokens.
- **Data Security**: Authenticated API routes + strict SQLite row-level `user_id` ownership checks + XSS escaping + security headers.
- **Habit Management**: Create, edit, delete routines, plus 1-click "Load sample routines".
- **Daily Tracking**: Instant check-in / check-out with strikethrough feedback and toast alerts.
- **Streak System**: Real-time daily streak (`Xd`) and weekly target streak (`Xw`) calculation.
- **Analytics**: 7-day Weekly Velocity bar chart, toggleable 30-day progress view, 7D/30D completion rates, and Activity Audit log.
- **Consistency Matrix**: GitHub-style 30-day activity heatmap with 5-level density scale and hover tooltips.
- **Categories**: Health, Focus, Mindset, Personal with color-coded badges and filter pills.
- **Notifications**: Daily reminder scheduler using the Web Notifications API + in-app alert fallback.
- **Backup**: Export & Import full workspace in **JSON** or **CSV**.
- **IndexedDB**: Structured browser storage (`HabitQuestProOS_DB`) mirroring routines, audit logs, and dashboard snapshots for offline resilience.
- **Responsive UI & Dark Mode**: Obsidian Dark default + Light mode switcher, responsive across desktop, tablet, and mobile.

## Quick Start (Windows PowerShell)

```powershell
# 1. Extract the zip and open the folder
cd habitquest-pro-os

# 2. Create & activate a Python virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the local server
python run.py
```

Then open **http://127.0.0.1:8000** in your browser.

*(The SQLite database `habitquest.db` is created automatically on first startup.)*

## Running Tests (Optional)
```powershell
pip install pytest httpx
pytest
```
