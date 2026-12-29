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
    is_pg = engine.dialect.name == "postgresql"
    bool_false = "FALSE" if is_pg else "0"
    bool_true = "TRUE" if is_pg else "1"

    table_migrations: Dict[str, Dict[str, str]] = {
        "users": {
            "target_role": "ALTER TABLE users ADD COLUMN target_role VARCHAR(100) NOT NULL DEFAULT 'Software Engineer'",
            "experience_level": "ALTER TABLE users ADD COLUMN experience_level VARCHAR(50) NOT NULL DEFAULT 'Entry Level'",
            "bio": "ALTER TABLE users ADD COLUMN bio TEXT",
            "is_active": f"ALTER TABLE users ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT {bool_true}",
            "updated_at": "ALTER TABLE users ADD COLUMN updated_at TIMESTAMP" if is_pg else "ALTER TABLE users ADD COLUMN updated_at DATETIME",
        },
        "interview_sessions": {
            "job_role": "ALTER TABLE interview_sessions ADD COLUMN job_role VARCHAR(100) NOT NULL DEFAULT 'Software Engineer'",
            "experience_level": "ALTER TABLE interview_sessions ADD COLUMN experience_level VARCHAR(50) NOT NULL DEFAULT 'Fresher'",
            "voice_preference": "ALTER TABLE interview_sessions ADD COLUMN voice_preference VARCHAR(120)",
            "current_difficulty": "ALTER TABLE interview_sessions ADD COLUMN current_difficulty VARCHAR(20) NOT NULL DEFAULT 'medium'",
            "generation_mode": "ALTER TABLE interview_sessions ADD COLUMN generation_mode VARCHAR(40) NOT NULL DEFAULT 'local_adaptive'",
            "technical_skills": "ALTER TABLE interview_sessions ADD COLUMN technical_skills TEXT NOT NULL DEFAULT '[]'",
            "use_ai_generation": f"ALTER TABLE interview_sessions ADD COLUMN use_ai_generation BOOLEAN NOT NULL DEFAULT {bool_true}",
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
        "coding_problems": {
            "constraints": "ALTER TABLE coding_problems ADD COLUMN constraints TEXT NOT NULL DEFAULT ''",
            "examples_json": "ALTER TABLE coding_problems ADD COLUMN examples_json TEXT NOT NULL DEFAULT '[]'",
            "is_ai_generated": f"ALTER TABLE coding_problems ADD COLUMN is_ai_generated BOOLEAN NOT NULL DEFAULT {bool_false}",
            "generation_source": "ALTER TABLE coding_problems ADD COLUMN generation_source VARCHAR(40) NOT NULL DEFAULT 'curated_bank'",
            "created_by_user_id": "ALTER TABLE coding_problems ADD COLUMN created_by_user_id INTEGER",
        },
        "coding_submissions": {
            "compilation_error": "ALTER TABLE coding_submissions ADD COLUMN compilation_error TEXT",
            "runtime_error": "ALTER TABLE coding_submissions ADD COLUMN runtime_error TEXT",
            "stdout": "ALTER TABLE coding_submissions ADD COLUMN stdout TEXT",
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
