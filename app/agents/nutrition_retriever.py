from app.core.models import FoodItem
from app.rag.retriever import find_nutrition


def enrich_food_items(food_items: list[FoodItem]) -> list[dict]:
    enriched = []
    for item in food_items:
        nutrition = find_nutrition(item.food_name)
        enriched.append({"food_item": item, "nutrition": nutrition})
    return enriched
