from typing import Any, List, Optional, TypedDict

from langgraph.graph import END, StateGraph

from app.agents.food_parser import parse_food_items
from app.agents.macro_calculator import calculate_macros
from app.agents.nutrition_retriever import enrich_food_items
from app.agents.streak_tracker import compute_streak
from app.core.database import MealLogRecord


class NutriState(TypedDict):
    user_input: str
    user_id: Optional[int]
    db_session: Optional[Any]
    daily_calorie_goal: Optional[float]
    food_items: List[dict]
    enriched_items: List[dict]
    macro_result: dict
    streak_update: dict
    error: Optional[str]


def food_parser_node(state: NutriState) -> NutriState:
    items = parse_food_items(state["user_input"])
    if not items:
        return {**state, "food_items": [], "error": "Could not identify any food items in the input."}
    return {**state, "food_items": items, "error": None}


def nutrition_retriever_node(state: NutriState) -> NutriState:
    enriched = enrich_food_items(state["food_items"])
    return {**state, "enriched_items": enriched}


def macro_calculator_node(state: NutriState) -> NutriState:
    result = calculate_macros(state["enriched_items"])

    db = state.get("db_session")
    user_id = state.get("user_id")
    if db is not None and user_id is not None:
        record = MealLogRecord(
            user_id=user_id,
            user_input=state["user_input"],
            total_calories=result.total_calories,
            total_protein_g=result.total_protein_g,
            total_fat_g=result.total_fat_g,
            total_carbs_g=result.total_carbs_g,
            summary=result.summary,
        )
        db.add(record)
        db.commit()

    return {**state, "macro_result": result.model_dump()}


def streak_tracker_node(state: NutriState) -> NutriState:
    db = state.get("db_session")
    user_id = state.get("user_id")
    goal = state.get("daily_calorie_goal")
    if db is None or user_id is None or goal is None:
        return {**state, "streak_update": {}}

    streak_result = compute_streak(db, user_id, goal)
    return {**state, "streak_update": streak_result}


def build_graph():
    graph = StateGraph(NutriState)
    graph.add_node("food_parser", food_parser_node)
    graph.add_node("nutrition_retriever", nutrition_retriever_node)
    graph.add_node("macro_calculator", macro_calculator_node)
    graph.add_node("streak_tracker", streak_tracker_node)

    graph.set_entry_point("food_parser")
    graph.add_conditional_edges(
        "food_parser",
        lambda state: "has_items" if state["food_items"] else "no_items",
        {"has_items": "nutrition_retriever", "no_items": END},
    )
    graph.add_edge("nutrition_retriever", "macro_calculator")
    graph.add_edge("macro_calculator", "streak_tracker")
    graph.add_edge("streak_tracker", END)

    return graph.compile()
