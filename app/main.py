from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import auth, nutrition, streak
from app.core.database import init_db
from app.rag.ingest import ingest_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    ingest_if_empty()
    yield


app = FastAPI(title="NutriTrack", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(nutrition.router)
app.include_router(streak.router)


@app.get("/")
async def root():
    return {"status": "ok", "service": "NutriTrack"}
