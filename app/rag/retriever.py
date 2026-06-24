from typing import Optional

import chromadb

from app.core.config import get_settings
from app.rag.embedder import embed_texts

_client = None
_collection = None


def _get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(path=get_settings().chroma_persist_path)
        _collection = _client.get_or_create_collection("usda_foods")
    return _collection


def find_nutrition(food_name: str) -> Optional[dict]:
    collection = _get_collection()
    if collection.count() == 0:
        return None

    results = collection.query(query_embeddings=embed_texts([food_name]), n_results=1)
    metadatas = results.get("metadatas") or []
    if not metadatas or not metadatas[0]:
        return None

    return metadatas[0][0]
