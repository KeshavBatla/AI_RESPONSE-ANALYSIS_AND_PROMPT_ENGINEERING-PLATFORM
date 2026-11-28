# Deployment Guide (Render + Vercel + PostgreSQL)

## Backend on Render (`render.yaml`)

- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `python -m uvicorn KeshavBatla.backend_main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/api/health`
- **Required Env Vars:** `PYTHON_VERSION=3.12.8`, `GEMINI_API_KEY`, `GEMINI_MODEL=gemini-3.1-flash-lite`, `FRONTEND_ORIGINS`, `DATABASE_URL`, `DEMO_MODE=false`, `PUBLIC_DEPLOYMENT=true`, `ALLOW_PUBLIC_PERSISTENCE=false`, `RATE_LIMIT_PER_MINUTE=30`.

## Frontend on Vercel (`Diviyansh/`)

- **Framework Preset:** `Vite`
- **Root Directory:** `Diviyansh`
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **Env Var:** `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api`

## Live Deployment URLs

- **Frontend (Vercel):** <https://reponselens.vercel.app/> (verified HTTP 200)
- **Backend (Render):** <https://responselens-backend.onrender.com> (verified `/api/health` HTTP 200 `{"status":"ok"}` and `/api/history` HTTP 403 privacy lock)
