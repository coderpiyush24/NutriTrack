import json

from openai import OpenAI

from app.core.config import get_settings

JUDGE_SYSTEM_PROMPT = """You are an evaluation judge for a nutrition-tracking app's food-parsing agent.
You will be given a user's natural-language meal description, the agent's parsed output, and a
human-written reference (ground truth) list of expected food items.

Score how well the agent's output matches the reference on a 1-5 scale:
5 = all food items correctly identified with reasonable quantity/unit
3 = most items correct, minor quantity/unit issues or one missing/extra item
1 = mostly wrong, food items missing or hallucinated

Return ONLY valid JSON matching this schema: {"score": int, "reasoning": string}
"""


def judge_parser_output(user_input: str, predicted: list[dict], reference: list[dict]) -> dict:
    settings = get_settings()
    client = OpenAI(api_key=settings.openai_api_key)

    user_message = (
        f"User input: {user_input}\n"
        f"Predicted food_items: {json.dumps(predicted)}\n"
        f"Reference food_items: {json.dumps(reference)}"
    )

    response = client.chat.completions.create(
        model=settings.openai_model,
        max_tokens=300,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
    )

    return json.loads(response.choices[0].message.content)
