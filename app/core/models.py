from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel


class FoodItem(BaseModel):
    food_name: str
    quantity: float
    unit: str


class FoodItemMacro(BaseModel):
    food_name: str
    quantity: float
    unit: str
    calories: float
    protein_g: float
    fat_g: float
    carbs_g: float


class MacroResult(BaseModel):
    total_calories: float
    total_protein_g: float
    total_fat_g: float
    total_carbs_g: float
    items_breakdown: List[FoodItemMacro]
    summary: str


class MealLog(BaseModel):
    user_input: str
    food_items: List[FoodItem] = []
    macro_result: Optional[MacroResult] = None


class MealLogRequest(BaseModel):
    user_input: str


class UserCreate(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class StreakResult(BaseModel):
    current_streak: int
    today_total_calories: float
    daily_calorie_goal: float
    today_on_track: bool


class GoalsOut(BaseModel):
    daily_calorie_goal: float


class MealLogResponse(BaseModel):
    macro_result: MacroResult
    streak: Optional[StreakResult] = None


class MealLogOut(BaseModel):
    id: int
    user_input: str
    total_calories: float
    total_protein_g: float
    total_fat_g: float
    total_carbs_g: float
    summary: str
    created_at: datetime

    class Config:
        from_attributes = True


class DailySummary(BaseModel):
    date: date
    total_calories: float
    total_protein_g: float
    total_fat_g: float
    total_carbs_g: float
    calorie_goal: float
    meals_logged: int
