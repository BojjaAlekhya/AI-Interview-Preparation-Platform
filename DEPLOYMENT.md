# Deployment Guide (Vercel + Render + Neon PostgreSQL)

## 1. Database Setup (Neon PostgreSQL - Free Tier)
1. Create a free project on [Neon](https://neon.tech).
2. Copy the PostgreSQL connection string (`postgresql://user:password@host/dbname?sslmode=require`).
   - `backend/app/core/config.py` automatically normalizes `postgres://` and `postgresql://` to `postgresql+psycopg://` for SQLAlchemy 2 + `psycopg` v3.

## 2. Backend Deployment (Render)
1. Push your repository to GitHub (`.gitignore` excludes `.env`, `venv/`, `node_modules/`, and `*.db`).
2. On [Render](https://render.com), create a **New Web Service** from your repo (or use `render.yaml` Blueprint):
   - **Root Directory**: `backend`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path**: `/health`
3. Set Environment Variables in Render:
   - `PYTHON_VERSION`: `3.11.11`
   - `DATABASE_URL`: Your Neon PostgreSQL connection string
   - `SECRET_KEY`: Long random secret (e.g. `python -c "import secrets; print(secrets.token_hex(32))"`)
   - `ALGORITHM`: `HS256`
   - `ACCESS_TOKEN_EXPIRE_MINUTES`: `60`
   - `CORS_ORIGINS`: `https://your-vercel-app.vercel.app`
   - `CORS_ORIGIN_REGEX`: `https://.*\.vercel\.app` (allows Vercel production and preview deployments)
   - `OPENAI_API_KEY`: *(Optional)* Add an OpenAI API key to enable generative LLM follow-up questions in AI Mock Interviews; when omitted, PrepPulse AI automatically runs its local adaptive NLP follow-up engine.

## 3. Frontend Deployment (Vercel)
1. On [Vercel](https://vercel.com), import the repository and set:
   - **Root Directory**: `frontend`
   - **Framework Preset**: `Vite`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
2. Set Environment Variable in Vercel:
   - `VITE_API_BASE_URL`: `https://ai-interview-preparation-platform-gb5p.onrender.com`
3. `frontend/vercel.json` handles client-side React Router fallback rewrites automatically.
