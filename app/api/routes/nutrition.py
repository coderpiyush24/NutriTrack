from datetime import date, datetime, time, timedelta
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.agents.graph import build_graph
from app.api.dependencies import get_current_user
from app.core.database import MealLogRecord, User, get_db
from app.core.models import DailySummary, MacroResult, MealLogOut, MealLogRequest, MealLogResponse, StreakResult

router = APIRouter(prefix="/nutrition", tags=["nutrition"])
_graph = build_graph()


@router.post("/log-meal", response_model=MealLogResponse)
async def log_meal(
    payload: MealLogRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = _graph.invoke(
        {
            "user_input": payload.user_input,
            "user_id": current_user.id,
            "db_session": db,
            "daily_calorie_goal": current_user.daily_calorie_goal,
        }
    )
    if result.get("error"):
        raise HTTPException(status_code=422, detail=result["error"])

    macro_result = MacroResult(**result["macro_result"])
    streak_update = result.get("streak_update") or {}

    return MealLogResponse(
        macro_result=macro_result,
        streak=StreakResult(**streak_update) if streak_update else None,
    )


@router.get("/history", response_model=List[MealLogOut])
async def get_history(
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(MealLogRecord)
        .filter(MealLogRecord.user_id == current_user.id)
        .order_by(MealLogRecord.created_at.desc())
        .limit(limit)
        .all()
    )


@router.get("/summary", response_model=DailySummary)
async def get_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    today = date.today()
    start = datetime.combine(today, time.min)
    end = start + timedelta(days=1)

    total_calories, total_protein, total_fat, total_carbs, meals_logged = (
        db.query(
            func.coalesce(func.sum(MealLogRecord.total_calories), 0.0),
            func.coalesce(func.sum(MealLogRecord.total_protein_g), 0.0),
            func.coalesce(func.sum(MealLogRecord.total_fat_g), 0.0),
            func.coalesce(func.sum(MealLogRecord.total_carbs_g), 0.0),
            func.count(MealLogRecord.id),
        )
        .filter(
            MealLogRecord.user_id == current_user.id,
            MealLogRecord.created_at >= start,
            MealLogRecord.created_at < end,
        )
        .one()
    )

    return DailySummary(
        date=today,
        total_calories=total_calories,
        total_protein_g=total_protein,
        total_fat_g=total_fat,
        total_carbs_g=total_carbs,
        calorie_goal=current_user.daily_calorie_goal,
        meals_logged=meals_logged,
    )
