import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.agents.graph import build_graph

TEST_INPUTS = [
    "2 boiled eggs and a cup of oats",
    "had dal chawal for lunch, medium portion",
    "protein shake with 2 scoops whey and 300ml milk",
    "just coffee, black",
    "big mac meal from mcdonald's",
]


def main():
    graph = build_graph()

    for user_input in TEST_INPUTS:
        print("=" * 70)
        print(f"Input: {user_input}")
        result = graph.invoke({"user_input": user_input})

        print("Parsed food_items:", result.get("food_items"))
        if result.get("error"):
            print("Error:", result["error"])
            continue

        enriched = result.get("enriched_items", [])
        for entry in enriched:
            item = entry["food_item"]
            nutrition = entry["nutrition"]
            matched = nutrition["food_name"] if nutrition else "NO MATCH"
            print(f"  -> {item.quantity} {item.unit} {item.food_name}  matched: {matched}")

        macro_result = result.get("macro_result")
        if macro_result:
            print("Summary:", macro_result["summary"])
            print(
                "Totals:",
                {
                    "calories": macro_result["total_calories"],
                    "protein_g": macro_result["total_protein_g"],
                    "fat_g": macro_result["total_fat_g"],
                    "carbs_g": macro_result["total_carbs_g"],
                },
            )
        print()


if __name__ == "__main__":
    main()
