from collections import defaultdict
from datetime import date, timedelta
from typing import Any, Dict, List, Set


def compute_daily_streak(completed_dates: Set[str], today: date) -> int:
    """Consecutive daily check-ins ending today or yesterday."""
    if not completed_dates:
        return 0
    cursor = today
    if cursor.isoformat() not in completed_dates:
        cursor = today - timedelta(days=1)
        if cursor.isoformat() not in completed_dates:
            return 0
    streak = 0
    while cursor.isoformat() in completed_dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def compute_weekly_streak(completed_dates: Set[str], target_days_per_week: int, today: date) -> int:
    """Consecutive ISO weeks meeting target_days_per_week."""
    if not completed_dates or target_days_per_week <= 0:
        return 0
    week_counts: Dict[tuple[int, int], int] = defaultdict(int)
    for d_str in completed_dates:
        try:
            d = date.fromisoformat(d_str)
            iso = d.isocalendar()
            week_counts[(iso[0], iso[1])] += 1
        except ValueError:
            continue

    # Start checking from current week; if current week hasn't met target yet, start from last week
    cur_monday = today - timedelta(days=today.weekday())
    cur_iso = cur_monday.isocalendar()
    streak = 0
    if week_counts.get((cur_iso[0], cur_iso[1]), 0) >= target_days_per_week:
        streak += 1
        check_monday = cur_monday - timedelta(days=7)
    else:
        check_monday = cur_monday - timedelta(days=7)

    while True:
        iso = check_monday.isocalendar()
        if week_counts.get((iso[0], iso[1]), 0) >= target_days_per_week:
            streak += 1
            check_monday -= timedelta(days=7)
        else:
            break
    return streak


def build_dashboard_payload(routines: List[Dict[str, Any]], checkins: List[Dict[str, Any]], today: date) -> Dict[str, Any]:
    today_str = today.isoformat()
    routine_map = {r["id"]: r for r in routines}
    routine_dates: Dict[int, Set[str]] = defaultdict(set)
    date_counts: Dict[str, int] = defaultdict(int)

    for c in checkins:
        rid = c["routine_id"]
        if rid in routine_map:
            routine_dates[rid].add(c["checkin_date"])
            date_counts[c["checkin_date"]] += 1

    enriched_routines = []
    completed_today = 0
    for r in routines:
        dates_set = routine_dates[r["id"]]
        done_today = today_str in dates_set
        if done_today:
            completed_today += 1
        daily_streak = compute_daily_streak(dates_set, today)
        weekly_streak = compute_weekly_streak(dates_set, r["target_days_per_week"], today)

        # 7-day and 30-day counts for this routine
        last_7 = sum(1 for i in range(7) if (today - timedelta(days=i)).isoformat() in dates_set)
        last_30 = sum(1 for i in range(30) if (today - timedelta(days=i)).isoformat() in dates_set)

        enriched_routines.append(
            {
                **r,
                "completed_today": done_today,
                "daily_streak": daily_streak,
                "weekly_streak": weekly_streak,
                "last_7_days": last_7,
                "last_30_days": last_30,
            }
        )

    total_routines = len(routines)

    # 30-day consistency matrix (oldest -> newest = 30 cells)
    matrix_30d = []
    total_30d_checkins = 0
    for offset in range(29, -1, -1):
        d = today - timedelta(days=offset)
        ds = d.isoformat()
        cnt = date_counts.get(ds, 0)
        total_30d_checkins += cnt
        ratio = (cnt / total_routines) if total_routines > 0 else 0.0
        if cnt == 0:
            level = 0
        elif ratio <= 0.25:
            level = 1
        elif ratio <= 0.50:
            level = 2
        elif ratio <= 0.75:
            level = 3
        else:
            level = 4
        matrix_30d.append(
            {
                "date": ds,
                "label": d.strftime("%b %d"),
                "weekday": d.strftime("%a")[0],
                "count": cnt,
                "total": total_routines,
                "ratio": round(ratio * 100),
                "level": level,
            }
        )

    # 7-day velocity
    velocity_7d = matrix_30d[-7:]
    total_7d_checkins = sum(day["count"] for day in velocity_7d)
    possible_7d = max(total_routines * 7, 1)
    possible_30d = max(total_routines * 30, 1)

    rate_7d = round((total_7d_checkins / possible_7d) * 100) if total_routines else 0
    rate_30d = round((total_30d_checkins / possible_30d) * 100) if total_routines else 0

    # Recent verified check-ins (activity audit)
    audit = []
    for c in sorted(checkins, key=lambda x: (x["checkin_date"], x.get("created_at", ""), x["id"]), reverse=True)[:15]:
        r = routine_map.get(c["routine_id"])
        if r:
            audit.append(
                {
                    "id": c["id"],
                    "routine_id": r["id"],
                    "title": r["title"],
                    "category": r["category"],
                    "checkin_date": c["checkin_date"],
                    "created_at": c.get("created_at", ""),
                }
            )

    best_daily_streak = max((r["daily_streak"] for r in enriched_routines), default=0)
    best_weekly_streak = max((r["weekly_streak"] for r in enriched_routines), default=0)

    return {
        "today": today_str,
        "summary": {
            "completed_today": completed_today,
            "total_routines": total_routines,
            "rate_7d": rate_7d,
            "rate_30d": rate_30d,
            "checkins_7d": total_7d_checkins,
            "checkins_30d": total_30d_checkins,
            "best_daily_streak": best_daily_streak,
            "best_weekly_streak": best_weekly_streak,
        },
        "routines": enriched_routines,
        "matrix_30d": matrix_30d,
        "velocity_7d": velocity_7d,
        "audit": audit,
    }
