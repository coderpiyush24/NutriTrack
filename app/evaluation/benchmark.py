import json
import time
from dataclasses import asdict, dataclass

from app.agents.food_parser import parse_food_items_with_usage
from app.evaluation.judge import judge_parser_output

# Approximate gpt-4o-mini pricing (USD per 1M tokens) — update if pricing changes.
INPUT_COST_PER_1M = 0.15
OUTPUT_COST_PER_1M = 0.60

TEST_CASES = [
    {
        "input": "2 boiled eggs and a cup of oats",
        "reference": [
            {"food_name": "boiled egg", "quantity": 2, "unit": "piece"},
            {"food_name": "rolled oats", "quantity": 1, "unit": "cup"},
        ],
    },
    {
        "input": "had dal chawal for lunch, medium portion",
        "reference": [
            {"food_name": "dal", "quantity": 1, "unit": "bowl"},
            {"food_name": "rice", "quantity": 1, "unit": "bowl"},
        ],
    },
    {
        "input": "protein shake with 2 scoops whey and 300ml milk",
        "reference": [
            {"food_name": "whey protein", "quantity": 2, "unit": "scoop"},
            {"food_name": "whole milk", "quantity": 300, "unit": "ml"},
        ],
    },
    {
        "input": "just coffee, black",
        "reference": [{"food_name": "black coffee", "quantity": 1, "unit": "cup"}],
    },
    {
        "input": "big mac meal from mcdonald's",
        "reference": [
            {"food_name": "Big Mac", "quantity": 1, "unit": "piece"},
            {"food_name": "french fries", "quantity": 1, "unit": "piece"},
            {"food_name": "cola", "quantity": 1, "unit": "piece"},
        ],
    },
]


def _estimate_cost(usage: dict) -> float:
    input_cost = usage["prompt_tokens"] / 1_000_000 * INPUT_COST_PER_1M
    output_cost = usage["completion_tokens"] / 1_000_000 * OUTPUT_COST_PER_1M
    return round(input_cost + output_cost, 6)


@dataclass
class CaseResult:
    input: str
    predicted: list
    latency_s: float
    judge_score: int
    judge_reasoning: str
    estimated_cost_usd: float


def run_benchmark() -> dict:
    results: list[CaseResult] = []

    for case in TEST_CASES:
        start = time.perf_counter()
        predicted_items, usage = parse_food_items_with_usage(case["input"])
        latency = time.perf_counter() - start

        predicted_dicts = [item.model_dump() for item in predicted_items]
        verdict = judge_parser_output(case["input"], predicted_dicts, case["reference"])

        results.append(
            CaseResult(
                input=case["input"],
                predicted=predicted_dicts,
                latency_s=round(latency, 2),
                judge_score=verdict.get("score", 0),
                judge_reasoning=verdict.get("reasoning", ""),
                estimated_cost_usd=_estimate_cost(usage),
            )
        )

    avg_latency = sum(r.latency_s for r in results) / len(results)
    avg_score = sum(r.judge_score for r in results) / len(results)
    total_cost = sum(r.estimated_cost_usd for r in results)

    return {
        "results": [asdict(r) for r in results],
        "avg_latency_s": round(avg_latency, 2),
        "avg_judge_score": round(avg_score, 2),
        "total_estimated_cost_usd": round(total_cost, 6),
    }


if __name__ == "__main__":
    report = run_benchmark()
    print(json.dumps(report, indent=2))
