# NutriTrack — Claude Code Project Spec

## What This Project Is

NutriTrack is a Generative AI nutrition tracking application. The core capability:
a user types a natural-language meal log ("I had two boiled eggs and a bowl of oats
this morning") and the system parses it, retrieves verified nutrition data, and returns
structured macros (calories, protein, fat) in under 3 seconds.

This is a resume-grade portfolio project demonstrating:
LangGraph multi-agent orchestration · OpenAI API · ChromaDB RAG pipeline ·
FastAPI · JWT auth · Docker · LLM-as-a-judge evaluation · Streak tracking

---

## Immediate Goal (Start Here)

**Build the natural-language → macros pipeline end-to-end before anything else.**

The happy path:
```
User input: "I had 2 boiled eggs and a cup of oats with milk"
     ↓
FoodParserAgent   → extracts: [{food: "boiled egg", qty: 2, unit: "piece"}, ...]
     ↓
NutritionRetriever → queries ChromaDB for each food item → returns per-item macros
     ↓
MacroCalculator   → sums and scales by quantity → {calories, protein_g, fat_g}
     ↓
API response      → structured JSON + readable summary string
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Agent orchestration | LangGraph (StateGraph) |
| LLM | OpenAI API (`gpt-4o-mini`) |
| Vector DB / RAG | ChromaDB (local persistent) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| Source data | USDA FoodData Central (JSON export) |
| Backend | FastAPI + Uvicorn |
| Auth | JWT (python-jose) |
| Containerisation | Docker + docker-compose |
| Hosting | Render |
| Evaluation | LLM-as-a-judge (custom framework) |
| Language | Python 3.11 |

---

## Project Structure

```
nutritrack/
├── CLAUDE.md                  ← you are here
├── app/
│   ├── main.py                ← FastAPI app entry point
│   ├── agents/
│   │   ├── graph.py           ← LangGraph StateGraph definition
│   │   ├── food_parser.py     ← Agent 1: NL → structured food items
│   │   ├── nutrition_retriever.py  ← Agent 2: ChromaDB RAG lookup
│   │   ├── macro_calculator.py     ← Agent 3: sum + scale macros
│   │   └── streak_tracker.py       ← Agent 4: daily adherence logic
│   ├── api/
│   │   ├── routes/
│   │   │   ├── nutrition.py   ← POST /log, GET /history, GET /summary
│   │   │   ├── auth.py        ← POST /register, POST /login
│   │   │   └── streak.py      ← GET /streak, GET /goals
│   │   └── dependencies.py    ← JWT decode, DB session, etc.
│   ├── core/
│   │   ├── config.py          ← env vars (OPENAI_API_KEY, etc.)
│   │   ├── models.py          ← Pydantic models (MealLog, MacroResult, User)
│   │   └── database.py        ← SQLite/PostgreSQL session (SQLAlchemy)
│   ├── rag/
│   │   ├── embedder.py        ← embed USDA records → ChromaDB
│   │   ├── retriever.py       ← similarity search wrapper
│   │   └── ingest.py          ← one-time USDA data ingestion script
│   └── evaluation/
│       ├── judge.py           ← LLM-as-a-judge scorer
│       └── benchmark.py       ← accuracy / latency / cost benchmark runner
├── prompts/
│   ├── food_parser.txt        ← few-shot prompt template for parsing
│   └── macro_judge.txt        ← judge prompt template
├── data/
│   └── usda_sample.json       ← USDA FoodData Central export (place here)
├── tests/
│   ├── test_parser.py
│   ├── test_rag.py
│   └── test_api.py
├── scripts/
│   └── ingest_usda.py         ← run once to populate ChromaDB
├── .env.example
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

---

## Build Order — Follow This Sequence

### Phase 1 — Core pipeline (no API server yet)
1. `app/core/config.py` — load env vars
2. `app/core/models.py` — Pydantic models: `FoodItem`, `MacroResult`, `MealLog`
3. `prompts/food_parser.txt` — few-shot prompt (see Prompt Templates section below)
4. `app/agents/food_parser.py` — calls Claude API, returns `List[FoodItem]`
5. `app/rag/retriever.py` — ChromaDB similarity search, returns nutrition dict per food
6. `app/agents/nutrition_retriever.py` — wraps retriever, enriches FoodItems with macros
7. `app/agents/macro_calculator.py` — multiplies per-unit macros by quantity, sums
8. `app/agents/graph.py` — LangGraph StateGraph wiring all three agents
9. Smoke test: run `graph.invoke({"user_input": "2 boiled eggs and a cup of oats"})` in a script

### Phase 2 — RAG data layer
10. `app/rag/embedder.py` — embed food name + description using sentence-transformers
11. `scripts/ingest_usda.py` — parse USDA JSON, embed, store in ChromaDB
12. Run ingestion, verify retrieval with a few manual queries

### Phase 3 — FastAPI server
13. `app/core/database.py` — SQLAlchemy setup (SQLite for dev)
14. `app/api/dependencies.py` — JWT decode dependency
15. `app/api/routes/auth.py` — register + login
16. `app/api/routes/nutrition.py` — POST /log-meal → invoke graph → return macros
17. `app/main.py` — assemble FastAPI app, register routers
18. Manual test with curl or the auto-generated /docs

### Phase 4 — Streak tracker + remaining routes
19. `app/agents/streak_tracker.py` — add as 4th node in LangGraph
20. `app/api/routes/streak.py`
21. GET /summary, GET /history endpoints

### Phase 5 — Evaluation + Docker
22. `app/evaluation/judge.py` + `benchmark.py`
23. `Dockerfile` + `docker-compose.yml`
24. Deploy to Render

---

## Key Implementation Details

### LangGraph State
```python
# app/agents/graph.py
from typing import TypedDict, List
from langgraph.graph import StateGraph, END

class NutriState(TypedDict):
    user_input: str
    food_items: List[dict]      # output of food_parser
    enriched_items: List[dict]  # output of nutrition_retriever
    macro_result: dict          # output of macro_calculator
    streak_update: dict         # output of streak_tracker
    error: str | None

# Node wiring:
# user_input → food_parser → nutrition_retriever → macro_calculator → streak_tracker → END
# Add conditional edge: if food_parser returns empty list → ask_clarification node
```

### OpenAI API Call Pattern
```python
# Always use this client pattern
from openai import OpenAI
client = OpenAI()  # reads OPENAI_API_KEY from env

response = client.chat.completions.create(
    model="gpt-4o-mini",
    max_tokens=1024,
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message}
    ]
)
return response.choices[0].message.content
```

### Food Parser Prompt Contract
The parser must return valid JSON matching this schema — include this in the prompt:
```json
{
  "food_items": [
    {"food_name": "boiled egg", "quantity": 2, "unit": "piece"},
    {"food_name": "rolled oats", "quantity": 1, "unit": "cup"},
    {"food_name": "whole milk", "quantity": 200, "unit": "ml"}
  ]
}
```
If the input is ambiguous, return `{"food_items": [], "clarification_needed": "..."}`.

### ChromaDB Setup
```python
import chromadb
client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_or_create_collection("usda_foods")

# Query
results = collection.query(
    query_texts=["boiled egg"],
    n_results=3
)
```

### MacroResult Model
```python
class MacroResult(BaseModel):
    total_calories: float
    total_protein_g: float
    total_fat_g: float
    total_carbs_g: float
    items_breakdown: List[FoodItemMacro]
    summary: str  # human-readable e.g. "2 boiled eggs + 1 cup oats = 420 kcal"
```

---

## Prompt Templates

### prompts/food_parser.txt
```
You are a nutrition data extraction engine. Extract all food items from the user's
natural-language meal description.

Return ONLY a valid JSON object matching this exact schema. No preamble, no markdown.

Schema:
{
  "food_items": [
    {"food_name": string, "quantity": number, "unit": string}
  ]
}

Units should be standardised to: piece, cup, g, ml, tbsp, tsp, slice, bowl.
If quantity is ambiguous, use 1. If unit is ambiguous, use "piece" for solids.

Examples:
Input: "I had a banana and two slices of whole wheat bread"
Output: {"food_items": [{"food_name": "banana", "quantity": 1, "unit": "piece"}, {"food_name": "whole wheat bread", "quantity": 2, "unit": "slice"}]}

Input: "egg whites omelette with spinach, had it for breakfast"
Output: {"food_items": [{"food_name": "egg white", "quantity": 3, "unit": "piece"}, {"food_name": "spinach", "quantity": 1, "unit": "cup"}]}

Now extract from this input:
{user_input}
```

---

## Environment Variables (.env)

```
OPENAI_API_KEY=sk-...
SECRET_KEY=your-jwt-secret-here
DATABASE_URL=sqlite:///./nutritrack.db
CHROMA_PERSIST_PATH=./chroma_db
ENVIRONMENT=development
```

---

## Requirements (requirements.txt seed)

```
openai>=1.50.0
langgraph>=0.2.0
langchain-core>=0.3.0
chromadb>=0.5.0
sentence-transformers>=3.0.0
fastapi>=0.115.0
uvicorn[standard]>=0.32.0
python-jose[cryptography]>=3.3.0
python-multipart>=0.0.9
bcrypt>=4.0.0
sqlalchemy>=2.0.0
pydantic>=2.0.0
python-dotenv>=1.0.0
httpx>=0.27.0
pytest>=8.0.0
```

---

## Test Cases for the Parser (use these to verify early)

| Input | Expected food_items |
|---|---|
| "2 boiled eggs and a cup of oats" | boiled egg ×2, rolled oats ×1 cup |
| "had dal chawal for lunch, medium portion" | dal ×1 bowl, rice ×1 bowl |
| "protein shake with 2 scoops whey and 300ml milk" | whey protein ×2 scoop, whole milk ×300 ml |
| "just coffee, black" | black coffee ×1 cup |
| "big mac meal from mcdonald's" | Big Mac ×1, french fries ×1 medium, cola ×1 medium |

---

## Interview Story (for your reference — do not build this, just know it)

When asked "walk me through your architecture":
1. **Entry point** — FastAPI receives POST /log-meal with JWT-authenticated user
2. **Orchestration** — LangGraph StateGraph passes state through 4 agent nodes
3. **Parsing** — OpenAI API with few-shot prompt extracts structured food items from NL input
4. **Retrieval** — ChromaDB similarity search finds matching USDA records (RAG grounding)
5. **Calculation** — MacroCalculator scales per-unit nutrition by quantity, sums across items
6. **Persistence** — result written to DB, streak module checks against daily targets
7. **Evaluation** — LLM-as-a-judge scores parser output against ground truth on test suite

---

## Notes for Claude Code

- Always run `pip install -r requirements.txt` before starting
- Use `python-dotenv` to load `.env` — never hardcode keys
- When creating new files, place them in the correct folder per the structure above
- Prefer `async def` for FastAPI route handlers
- All OpenAI API calls go through `app/agents/` — never call the API directly from routes
- ChromaDB collections are created lazily — handle `CollectionNotFoundError` gracefully
- The USDA ingestion script is a one-time setup — make it idempotent
