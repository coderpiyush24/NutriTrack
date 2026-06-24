import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import get_settings
from app.rag.ingest import ingest

if __name__ == "__main__":
    count = ingest()
    print(f"Ingested {count} USDA records into ChromaDB at {get_settings().chroma_persist_path}")
