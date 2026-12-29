"""VidyaGuide FastAPI entrypoint."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import init_db
from app.routers import auth, chat, interview, quiz, recommendations, resumes, roadmap, students

logger = logging.getLogger("vidyaguide")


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
    allow_origin_regex=r"^https://([a-z0-9-]+--)?funny-axolotl-e3bcd4\.netlify\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    msg = str(exc)
    # Never leak keys/tokens in HTTP error bodies
    if "PRIVATE KEY" in msg or "AIza" in msg or "AQ." in msg:
        safe_detail = f"Backend error ({type(exc).__name__}). Check server logs."
    else:
        safe_detail = f"Backend error ({type(exc).__name__}): {msg[:240]}"
    origin = request.headers.get("origin", "")
    headers = {}
    if origin in settings.cors_origins_list or origin.endswith("--funny-axolotl-e3bcd4.netlify.app"):
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
    return JSONResponse(status_code=500, content={"detail": safe_detail}, headers=headers)

app.include_router(auth.router)
app.include_router(students.router)
app.include_router(resumes.router)
app.include_router(recommendations.router)
app.include_router(quiz.router)
app.include_router(roadmap.router)
app.include_router(chat.router)
app.include_router(interview.router)


@app.get("/", tags=["system"])
def root_status() -> dict:
    return {
        "status": "ok",
        "service": "VidyaGuide API",
        "health": "/api/health",
        "docs": "/docs",
    }


@app.get("/api/health", tags=["system"])
def health_check() -> dict:
    from app.firestore_db import _parse_service_account_json

    creds_path = settings.resolved_credentials_path
    raw_sa = settings.firebase_service_account_json.strip()
    firestore_creds_ok = bool(raw_sa) or bool(creds_path and creds_path.exists())
    sa_project_id = None
    sa_email_domain = None
    sa_source = "none"
    if raw_sa:
        sa_source = "env_json"
        try:
            info = _parse_service_account_json(raw_sa)
            sa_project_id = info.get("project_id")
            email = str(info.get("client_email") or "")
            sa_email_domain = email.split("@")[-1] if "@" in email else None
        except Exception:
            sa_source = "env_json_invalid"
    elif creds_path and creds_path.exists():
        sa_source = "file"
        try:
            info = _parse_service_account_json(creds_path.read_text(encoding="utf-8"))
            sa_project_id = info.get("project_id")
            email = str(info.get("client_email") or "")
            sa_email_domain = email.split("@")[-1] if "@" in email else None
        except Exception:
            sa_source = "file_invalid"
    return {
        "status": "ok",
        "service": "VidyaGuide API",
        "database": "Cloud Firestore",
        "firebase_project_id": settings.firebase_project_id,
        "firestore_database_id": settings.firestore_database_id,
        "firestore_credentials_configured": firestore_creds_ok,
        "sa_source": sa_source,
        "sa_project_id": sa_project_id,
        "sa_email_domain": sa_email_domain,
        "gemini_model": settings.gemini_model,
        "gemini_key_configured": bool(settings.gemini_api_key.strip()),
    }
