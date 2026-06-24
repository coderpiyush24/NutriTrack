from app.core.models import FoodItemMacro, MacroResult


def calculate_macros(enriched_items: list[dict]) -> MacroResult:
    breakdown: list[FoodItemMacro] = []
    unmatched: list[str] = []
    total_calories = total_protein = total_fat = total_carbs = 0.0

    for entry in enriched_items:
        item = entry["food_item"]
        nutrition = entry["nutrition"]

        if nutrition is None:
            unmatched.append(item.food_name)
            continue

        scale = item.quantity / (nutrition["basis_quantity"] or 1)
        calories = nutrition["calories"] * scale
        protein = nutrition["protein_g"] * scale
        fat = nutrition["fat_g"] * scale
        carbs = nutrition["carbs_g"] * scale

        breakdown.append(
            FoodItemMacro(
                food_name=item.food_name,
                quantity=item.quantity,
                unit=item.unit,
                calories=round(calories, 1),
                protein_g=round(protein, 1),
                fat_g=round(fat, 1),
                carbs_g=round(carbs, 1),
            )
        )

        total_calories += calories
        total_protein += protein
        total_fat += fat
        total_carbs += carbs

    if breakdown:
        items_text = " + ".join(f"{b.quantity} {b.unit} {b.food_name}" for b in breakdown)
        summary = f"{items_text} = {round(total_calories)} kcal"
    else:
        summary = "No nutrition data found for any item"

    if unmatched:
        summary += f" (no data for: {', '.join(unmatched)})"

    return MacroResult(
        total_calories=round(total_calories, 1),
        total_protein_g=round(total_protein, 1),
        total_fat_g=round(total_fat, 1),
        total_carbs_g=round(total_carbs, 1),
        items_breakdown=breakdown,
        summary=summary,
    )
