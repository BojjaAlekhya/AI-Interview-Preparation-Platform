from typing import Any, Dict, Generator
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.core.config import DATABASE_URL

connect_args: Dict[str, Any] = {}

if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy session and ensure it is closed after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> bool:
    """Execute a lightweight query to verify database connectivity."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def ensure_user_profile_columns() -> None:
    """Safely add newly introduced columns on existing SQLite/PostgreSQL tables."""
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())

    table_migrations: Dict[str, Dict[str, str]] = {
        "users": {
            "target_role": "ALTER TABLE users ADD COLUMN target_role VARCHAR(100) NOT NULL DEFAULT 'Software Engineer'",
            "experience_level": "ALTER TABLE users ADD COLUMN experience_level VARCHAR(50) NOT NULL DEFAULT 'Entry Level'",
            "bio": "ALTER TABLE users ADD COLUMN bio TEXT",
            "is_active": "ALTER TABLE users ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT 1",
            "updated_at": "ALTER TABLE users ADD COLUMN updated_at DATETIME",
        },
        "interview_sessions": {
            "job_role": "ALTER TABLE interview_sessions ADD COLUMN job_role VARCHAR(100) NOT NULL DEFAULT 'Software Engineer'",
            "experience_level": "ALTER TABLE interview_sessions ADD COLUMN experience_level VARCHAR(50) NOT NULL DEFAULT 'Fresher'",
            "voice_preference": "ALTER TABLE interview_sessions ADD COLUMN voice_preference VARCHAR(120)",
            "current_difficulty": "ALTER TABLE interview_sessions ADD COLUMN current_difficulty VARCHAR(20) NOT NULL DEFAULT 'medium'",
            "generation_mode": "ALTER TABLE interview_sessions ADD COLUMN generation_mode VARCHAR(40) NOT NULL DEFAULT 'local_adaptive'",
        },
        "interview_results": {
            "strong_answers_json": "ALTER TABLE interview_results ADD COLUMN strong_answers_json TEXT NOT NULL DEFAULT '[]'",
            "weak_answers_json": "ALTER TABLE interview_results ADD COLUMN weak_answers_json TEXT NOT NULL DEFAULT '[]'",
            "study_topics_json": "ALTER TABLE interview_results ADD COLUMN study_topics_json TEXT NOT NULL DEFAULT '[]'",
            "readiness_assessment": "ALTER TABLE interview_results ADD COLUMN readiness_assessment TEXT NOT NULL DEFAULT ''",
        },
        "resume_records": {
            "jd_match_score": "ALTER TABLE resume_records ADD COLUMN jd_match_score FLOAT",
            "missing_skills_json": "ALTER TABLE resume_records ADD COLUMN missing_skills_json TEXT NOT NULL DEFAULT '[]'",
        },
    }

    with engine.begin() as conn:
        for table, migrations in table_migrations.items():
            if table not in table_names:
                continue
            existing = {col["name"] for col in inspector.get_columns(table)}
            for col_name, ddl in migrations.items():
                if col_name not in existing:
                    conn.execute(text(ddl))
