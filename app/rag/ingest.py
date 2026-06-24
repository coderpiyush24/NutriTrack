import json
from pathlib import Path

import chromadb

from app.core.config import get_settings
from app.rag.embedder import embed_texts

DATA_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "usda_sample.json"


def ingest_if_empty() -> int:
    settings = get_settings()
    client = chromadb.PersistentClient(path=settings.chroma_persist_path)
    collection = client.get_or_create_collection("usda_foods")

    if collection.count() > 0:
        return 0

    return ingest(client=client, collection=collection)


def ingest(client=None, collection=None) -> int:
    settings = get_settings()
    if client is None:
        client = chromadb.PersistentClient(path=settings.chroma_persist_path)
    if collection is None:
        collection = client.get_or_create_collection("usda_foods")

    records = json.loads(DATA_PATH.read_text(encoding="utf-8"))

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
