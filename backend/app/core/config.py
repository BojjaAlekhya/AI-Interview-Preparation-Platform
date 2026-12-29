import os
from pathlib import Path
from typing import List
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)


def _normalize_database_url(raw_url: str) -> str:
    """Normalize PostgreSQL URLs for SQLAlchemy + psycopg v3 compatibility."""
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg://", 1)
    if raw_url.startswith("postgresql://") and "+psycopg" not in raw_url:
        return raw_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return raw_url


APP_NAME = os.getenv("APP_NAME", "AI Interview Preparation Platform")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")

_raw_db_url = os.getenv("DATABASE_URL", "sqlite:///./interview_platform.db")
# Resolve relative SQLite path against backend/ directory so running from any CWD works.
if _raw_db_url.startswith("sqlite:///./"):
    _db_filename = _raw_db_url.replace("sqlite:///./", "", 1)
    DATABASE_URL = "sqlite:///" + str((BASE_DIR / _db_filename).resolve()).replace("\\", "/")
else:
    DATABASE_URL = _normalize_database_url(_raw_db_url)

SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-before-deployment")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

_raw_cors = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://localhost:5174,http://localhost:5175,http://127.0.0.1:5173,http://127.0.0.1:5174,http://127.0.0.1:5175",
)
CORS_ORIGINS: List[str] = [origin.strip() for origin in _raw_cors.split(",") if origin.strip()]
CORS_ORIGIN_REGEX = os.getenv("CORS_ORIGIN_REGEX", r"https://.*\.vercel\.app")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Secure code execution sandbox configuration (Piston or Judge0 CE, or local isolated compiler)
CODE_SANDBOX_PROVIDER = os.getenv("CODE_SANDBOX_PROVIDER", "auto").strip().lower()
PISTON_API_URL = os.getenv("PISTON_API_URL", "https://emkc.org/api/v2/piston/execute").strip()
JUDGE0_API_URL = os.getenv("JUDGE0_API_URL", "").strip()
JUDGE0_API_KEY = os.getenv("JUDGE0_API_KEY", "").strip()
SANDBOX_TIMEOUT_SECONDS = int(os.getenv("SANDBOX_TIMEOUT_SECONDS", "6"))
