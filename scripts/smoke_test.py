import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.agents.graph import build_graph


def main():
    graph = build_graph()
    result = graph.invoke({"user_input": "2 boiled eggs and a cup of oats"})

    print("Food items:", result.get("food_items"))
    print("Error:", result.get("error"))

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


if __name__ == "__main__":
    main()
