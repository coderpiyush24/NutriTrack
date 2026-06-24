from datetime import date, datetime, time, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import MealLogRecord

GOAL_TOLERANCE = 0.15


def _calories_logged_on(db: Session, user_id: int, day: date) -> float:
    start = datetime.combine(day, time.min)
    end = start + timedelta(days=1)
    total = (
        db.query(func.coalesce(func.sum(MealLogRecord.total_calories), 0.0))
        .filter(
            MealLogRecord.user_id == user_id,
            MealLogRecord.created_at >= start,
            MealLogRecord.created_at < end,
        )
        .scalar()
    )
    return float(total or 0.0)


def _is_adherent(total_calories: float, goal: float) -> bool:
    lower = goal * (1 - GOAL_TOLERANCE)
    upper = goal * (1 + GOAL_TOLERANCE)
    return lower <= total_calories <= upper


def compute_streak(db: Session, user_id: int, goal: float) -> dict:
    today = date.today()
    today_total = _calories_logged_on(db, user_id, today)

    cursor = today if today_total > 0 else today - timedelta(days=1)
    streak = 0
    while True:
        total = _calories_logged_on(db, user_id, cursor)
        if total > 0 and _is_adherent(total, goal):
            streak += 1
            cursor -= timedelta(days=1)
        else:
            break

    return {
        "current_streak": streak,
        "today_total_calories": today_total,
        "daily_calorie_goal": goal,
        "today_on_track": _is_adherent(today_total, goal) if today_total > 0 else False,
    }
