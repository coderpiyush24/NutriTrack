import json
from pathlib import Path

from openai import OpenAI

from app.core.config import get_settings
from app.core.models import FoodItem

_PROMPT_PATH = Path(__file__).resolve().parent.parent.parent / "prompts" / "food_parser.txt"
_PROMPT_TEMPLATE = _PROMPT_PATH.read_text(encoding="utf-8")


def _call_openai(user_input: str):
    settings = get_settings()
    client = OpenAI(api_key=settings.openai_api_key)

    prompt = _PROMPT_TEMPLATE.replace("{user_input}", user_input)

    return client.chat.completions.create(
        model=settings.openai_model,
        max_tokens=1024,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": "You are a nutrition data extraction engine. Respond with valid JSON only."},
            {"role": "user", "content": prompt},
        ],
    )


def parse_food_items_with_usage(user_input: str) -> tuple[list[FoodItem], dict]:
    response = _call_openai(user_input)
    data = json.loads(response.choices[0].message.content)
    items = [FoodItem(**item) for item in data.get("food_items", [])]
    usage = {
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "total_tokens": response.usage.total_tokens,
    }
    return items, usage


def parse_food_items(user_input: str) -> list[FoodItem]:
    items, _ = parse_food_items_with_usage(user_input)
    return items
