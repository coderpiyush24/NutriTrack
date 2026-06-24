import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


class Settings:
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    secret_key: str = os.getenv("SECRET_KEY", "")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./nutritrack.db")
    chroma_persist_path: str = os.getenv("CHROMA_PERSIST_PATH", "./chroma_db")
    environment: str = os.getenv("ENVIRONMENT", "development")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")


@lru_cache
def get_settings() -> Settings:
    return Settings()
