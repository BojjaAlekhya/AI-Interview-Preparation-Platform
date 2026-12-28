from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import APP_NAME, APP_VERSION, CORS_ORIGINS, CORS_ORIGIN_REGEX
from app.core.database import (
    Base,
    SessionLocal,
    check_database_connection,
    engine,
    ensure_user_profile_columns,
)
import app.models  # noqa: F401 - ensures SQLAlchemy models are registered before create_all
from app.routers import analytics, auth, coding, mock_interviews, questions, resume
from app.services.seed_data import seed_database

Base.metadata.create_all(bind=engine)
ensure_user_profile_columns()


def _init_seed_data() -> None:
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


_init_seed_data()

app = FastAPI(
    title=APP_NAME,
    description="An intelligent platform for interview preparation",
    version=APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=CORS_ORIGIN_REGEX or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(questions.router)
app.include_router(mock_interviews.router)
app.include_router(resume.router)
app.include_router(coding.router)
app.include_router(analytics.router)


@app.get("/")
def home():
    return {
        "message": "Welcome to AI Interview Preparation Platform"
    }


@app.get("/health")
def health_check():
    if not check_database_connection():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "error", "database": "disconnected"},
        )
    return {
        "status": "ok",
        "database": "connected"
    }
