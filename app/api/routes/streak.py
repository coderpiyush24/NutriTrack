from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.streak_tracker import compute_streak
from app.api.dependencies import get_current_user
from app.core.database import User, get_db
from app.core.models import GoalsOut, StreakResult

router = APIRouter(tags=["streak"])


@router.get("/streak", response_model=StreakResult)
async def get_streak(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = compute_streak(db, current_user.id, current_user.daily_calorie_goal)
    return StreakResult(**result)


@router.get("/goals", response_model=GoalsOut)
async def get_goals(current_user: User = Depends(get_current_user)):
    return GoalsOut(daily_calorie_goal=current_user.daily_calorie_goal)
