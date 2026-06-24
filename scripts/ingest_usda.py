import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import chromadb

from app.core.config import get_settings
from app.rag.embedder import embed_texts

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "usda_sample.json"


def ingest() -> int:
    settings = get_settings()
    records = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    client = chromadb.PersistentClient(path=settings.chroma_persist_path)
    collection = client.get_or_create_collection("usda_foods")

    documents = [f"{r['food_name']} - {r['description']}" for r in records]
    embeddings = embed_texts(documents)
    ids = [r["food_name"] for r in records]
    metadatas = [
        {
            "food_name": r["food_name"],
            "basis_quantity": r["basis_quantity"],
            "basis_unit": r["basis_unit"],
            "calories": r["calories"],
            "protein_g": r["protein_g"],
            "fat_g": r["fat_g"],
            "carbs_g": r["carbs_g"],
        }
        for r in records
    ]

    collection.upsert(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)
    return len(records)


if __name__ == "__main__":
    count = ingest()
    print(f"Ingested {count} USDA records into ChromaDB at {get_settings().chroma_persist_path}")
