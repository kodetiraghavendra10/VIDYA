"""VidyaGuide FastAPI entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.routers import auth, chat, interview, quiz, recommendations, resumes, roadmap, students


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


settings = get_settings()
init_db()

app = FastAPI(
    title="VidyaGuide API",
    description="AI career mentor agent for students with evidence-verified resume analysis.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(students.router)
app.include_router(resumes.router)
app.include_router(recommendations.router)
app.include_router(quiz.router)
app.include_router(roadmap.router)
app.include_router(chat.router)
app.include_router(interview.router)


@app.get("/api/health", tags=["system"])
def health_check() -> dict:
    return {
        "status": "ok",
        "service": "VidyaGuide API",
        "database": "Cloud Firestore",
        "firebase_project_id": settings.firebase_project_id,
        "firestore_database_id": settings.firestore_database_id,
        "gemini_model": settings.gemini_model,
        "gemini_key_configured": bool(settings.gemini_api_key.strip()),
    }
