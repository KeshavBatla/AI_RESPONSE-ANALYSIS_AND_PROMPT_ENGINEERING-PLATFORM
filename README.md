# ResponseLens — AI Response Analysis and Prompt Engineering Platform
Website link: https://reponselens.vercel.app/

ResponseLens is a full-stack React + FastAPI + SQLAlchemy platform that lets users compare a raw prompt against an AI-engineered prompt and evaluate both resulting responses side by side across five transparent heuristic quality metrics.

- **Live Frontend (Vercel):** <https://reponselens.vercel.app/>
- **Live Backend (Render):** <https://responselens-backend.onrender.com> (`/api/health`)

## Final Application Features

- **Four-Panel Interactive Workflow (in order):**
  1. **Panel 1 — Original Prompt:** Editable textarea, live character counter (`12,000` max), sample prompt loader, and **Generate & Optimize** trigger with duplicate-submission prevention.
  2. **Panel 2 — Original AI Response:** Displays the live Gemini (or explicitly labelled demo) answer generated from the original prompt, model metadata, safe Markdown rendering (headings, lists, code blocks, tables), and copy button.
  3. **Panel 3 — AI-Enhanced Prompt:** Uses Gemini as a dedicated prompt engineer (treating the user prompt strictly as delimited data) to rewrite the prompt into an improved standalone instruction while preserving intent, audience, language, and explicit constraints. Clearly marked as an instruction (not an answer) with itemized prompt engineering improvements.
  4. **Panel 4 — Enhanced AI Response:** Generates a second answer using the **same configured Gemini model** from the enhanced prompt for a fair comparison.
- **Staged Loading & Resilient Recovery:** Each stage updates its panel as soon as it completes, with per-stage progress indicators and **Retry stage** recovery if a later step fails.
- **Full-Width Metrics Comparison Dashboard:**
  - Original vs. enhanced overall score (equal 20% weighting across 5 metrics) and signed score delta (`+`, `-`, or `0`).
  - Responsive SVG grouped bar chart comparing all five metrics (`Relevance`, `Clarity`, `Conciseness`, `Completeness`, `Structure`).
  - Comparison table with original score, enhanced score, and point difference.
  - Individual heuristic observations for both responses and a summary of prompt optimization improvements.
  - Explicit heuristic disclaimer clarifying that scores reflect observable text properties, not factual correctness.
- **Evaluation History & Persistence:** Completed four-panel evaluation sessions are stored via SQLAlchemy (SQLite locally, PostgreSQL via `DATABASE_URL` in production) and viewable in a dedicated **History** tab separate from the main workspace.

## Project Architecture

```text
Diviyansh/
  frontend_App.jsx       Four-panel React dashboard, SVG grouped bar chart, Markdown view, and History tab
  main.jsx               React DOM entry point
  frontend.css           Responsive ResponseLens teal-and-white styles (4-col -> 2-col -> 1-col)
  index.html             Vite HTML shell
  package.json           Frontend dependencies (react, react-markdown, remark-gfm, vite)
Gurshant/
  database_analysis.py   Heuristic analyzer (5 metrics + requirement parser), fair comparison engine,
                         and SQLAlchemy models + SQLite/PostgreSQL persistence helpers
KeshavBatla/
  backend_main.py        FastAPI routes, Gemini `models.generate_content` wrapper, rate limiting,
                         sanitized error handling, CORS, and DB lifespan initialization
  prompt_optimizer.py    Dedicated prompt engineering engine with structured JSON output schema
tests/
  test_analysis.py       Heuristic metrics, negative/zero delta comparison, and DB persistence tests
  test_optimizer.py      Prompt optimizer unit tests (data wrapping, JSON parsing, demo mode)
  test_api.py            FastAPI endpoint, error mapping, privacy control, and mocked workflow tests
.env.example             Environment variable template (without real credentials)
requirements.txt         Python backend and test dependencies (`google-genai>=2.0.0,<4.0`)
```

## API Endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Service health check (`{"status":"ok"}`) |
| `POST` | `/api/generate` | Generate a response from a prompt (live Gemini or labelled demo) |
| `POST` | `/api/optimize` | Rewrite an original prompt into a structured enhanced prompt + improvement list |
| `POST` | `/api/analyze` | Score a single prompt/response pair across the 5 heuristic metrics |
| `POST` | `/api/compare` | Evaluate both original and enhanced responses against the **same original prompt** and persist the session |
| `GET` | `/api/history` | List recent saved evaluation sessions (protected when `PUBLIC_DEPLOYMENT=true`) |
| `GET` | `/api/history/{session_id}` | Fetch a single saved evaluation session by ID |
| `GET` | `/docs` | Interactive OpenAPI / Swagger documentation |

## Environment Variables

Copy `.env.example` to `.env` in the repository root. Never commit `.env` or place API keys in `VITE_*` variables.

| Variable | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | *(required for live mode)* | Private Google Gemini API key (backend-only) |
| `GEMINI_MODEL` | `gemini-3.1-flash-lite` | Gemini model used for optimization and both generation stages |
| `DEMO_MODE` | `false` | Enables clearly labelled deterministic demo responses when no API key is set |
| `FRONTEND_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed CORS origins |
| `DATABASE_URL` | `sqlite:///./responselens.db` | SQLAlchemy database URL (defaults to local SQLite; supports PostgreSQL) |
| `ENABLE_HISTORY` | `true` | Enables/disables database history persistence and endpoints |
| `PUBLIC_DEPLOYMENT` | `false` | When `true`, blocks unauthenticated access to `/api/history` and disables anonymous prompt persistence |
| `ALLOW_PUBLIC_PERSISTENCE` | `false` | When `PUBLIC_DEPLOYMENT=true`, keeps public session storage off unless explicitly enabled with `X-History-Token` |
| `HISTORY_ACCESS_TOKEN` | *(empty)* | Optional shared token required in `X-History-Token` when `PUBLIC_DEPLOYMENT=true` |
| `RATE_LIMIT_PER_MINUTE` | `30` | Per-IP sliding-window limit for `/api/generate` and `/api/optimize` (`0` disables) |
| `GEMINI_TIMEOUT_MS` | `30000` | Gemini HTTP client timeout in milliseconds |
| `GEMINI_MAX_OUTPUT_TOKENS` | `2048` | Max output tokens for answer generation |
| `OPTIMIZER_MAX_OUTPUT_TOKENS` | `1024` | Max output tokens for prompt optimization |
| `VITE_API_BASE_URL` | `http://localhost:8000/api` | Frontend build/runtime API base URL (in `Diviyansh/`) |

## Database Configuration

- **Local Development:** Uses SQLite (`responselens.db` at the repository root, ignored by Git) automatically initialized via FastAPI startup lifespan (`init_db()`).
- **Production (PostgreSQL):** `requirements.txt` includes `psycopg[binary]` and automatically normalizes `postgres://` / `postgresql://` URLs to `postgresql+psycopg://`. Set `DATABASE_URL`:
  ```text
  DATABASE_URL=postgresql://user:password@host:5432/responselens
  ```
- **Render + Vercel Deployment:** Root [`render.yaml`](./render.yaml) configures the FastAPI service (`pip install -r requirements.txt`, `uvicorn KeshavBatla.backend_main:app --host 0.0.0.0 --port $PORT`, health check `/api/health`). Deploy `Diviyansh/` on Vercel with the Vite preset and `VITE_API_BASE_URL` pointing to your Render `/api` URL.
- **Public Deployment Privacy:** Set `PUBLIC_DEPLOYMENT=true` when hosting publicly without user authentication. Without a matching `X-History-Token` header for `HISTORY_ACCESS_TOKEN`, `/api/history` returns HTTP `403` and unauthenticated sessions are not exposed.

## Windows CMD Setup & Startup Commands

Open **Windows Command Prompt (`cmd.exe`)** at the repository root:

### 1. First-time installation

```cmd
cd /d C:\path\to\AI_RESPONSE-ANALYSIS_AND_PROMPT_ENGINEERING-PLATFORM
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt

cd Diviyansh
npm install
cd ..
```

### 2. Run locally with live Gemini API (two CMD windows)

**CMD Window 1 — Backend (from repository root):**

```cmd
set DEMO_MODE=false
.venv\Scripts\python.exe -m uvicorn KeshavBatla.backend_main:app --host 127.0.0.1 --port 8000
```

**CMD Window 2 — Frontend (from repository root):**

```cmd
cd Diviyansh
npm run dev
```

Open `http://127.0.0.1:5173` in your browser.

### 3. Run locally in Demo Mode (no API key required)

**CMD Window 1 — Backend:**

```cmd
set DEMO_MODE=true
set GEMINI_API_KEY=
.venv\Scripts\python.exe -m uvicorn KeshavBatla.backend_main:app --host 127.0.0.1 --port 8000
```

**CMD Window 2 — Frontend:**

```cmd
cd Diviyansh
npm run dev
```

## Production Build & Startup Commands

Build the frontend static bundle (from `Diviyansh/`):

```cmd
cd Diviyansh
set VITE_API_BASE_URL=https://your-backend-domain.com/api
npm run build
```

This generates production assets in `Diviyansh\dist\`.

Start the FastAPI backend for production (from repository root):

```cmd
set PUBLIC_DEPLOYMENT=true
.venv\Scripts\python.exe -m uvicorn KeshavBatla.backend_main:app --host 0.0.0.0 --port 8000 --workers 2
```

## Automated Testing & Verification Results

Run the automated test suite (Gemini calls are mocked in `pytest`) and frontend production build:

```cmd
.venv\Scripts\python.exe -m pytest -v
cd Diviyansh && npm run build
```

Observed results after final backend and frontend changes:

- **Automated Backend & Analysis Tests (`pytest`):** `31 passed` across `tests/test_analysis.py`, `tests/test_optimizer.py`, and `tests/test_api.py` (covering prompt generation, optimization, enhanced generation, metric comparison, negative/zero score deltas, empty/invalid inputs, provider timeout/quota/error sanitization, SQLite persistence, PostgreSQL URL normalization, and public history privacy checks).
- **Frontend Production Build (`vite build`):** Succeeded (`dist/index.html`, CSS, and JS bundles built cleanly with zero errors).
- **Live End-to-End Gemini Verification (`gemini-3.1-flash-lite`):** Tested with `"Explain photosynthesis to a class 8 student in three bullet points."`:
  - Panel 2 returned a live three-bullet explanation.
  - Panel 3 returned an improved standalone prompt instruction preserving the 8th-grade audience and exact three-bullet constraint, plus optimization notes.
  - Panel 4 returned a live three-bullet answer generated from the enhanced prompt (`original_overall: 93.6`, `enhanced_overall: 92.8`, `overall_delta: -0.8`, demonstrating honest negative/equal delta reporting without score manipulation).

## Known Limitations

- **Heuristic Metrics Are Surface Indicators:** The five metrics (`relevance`, `clarity`, `conciseness`, `completeness`, `structure`) measure observable textual signals (keyword overlap, sentence length, word count, explicit formatting compliance, and list/heading markers). They do **not** verify factual accuracy, logical soundness, or semantic correctness.
- **No User Accounts / Multi-Tenant Auth:** History storage is single-workspace by design; for public hosting without authentication, set `PUBLIC_DEPLOYMENT=true` to lock down history endpoints.
- **In-Memory Rate Limiting:** The built-in per-IP rate limiter tracks requests in process memory per worker; multi-instance production deployments should enforce limits at a reverse proxy or API gateway.
- **Transient Upstream Provider Spikes:** Occasional upstream Gemini `503` responses are retried briefly and otherwise surfaced with a clear retry action in the UI.

## Academic Deliverables & Documentation Index

- **Project Proposal:** [`Project_Proposal/`](./Project_Proposal/) (`AI_Response_Analysis_Prompt_Engineering_Platform_Report_v2.tex`, `.pdf`)
- **Prototype Stage Report:** [`project-report-prototype-stage/`](./project-report-prototype-stage/) (`main.tex`, `main.pdf`, prototype diagrams)
- **Final Academic Report:** [`project-report-final/`](./project-report-final/) (`main.tex`, `main.pdf`, modular `sections/`, 12 vector diagrams + `.mmd` sources, and live application screenshots)
- **Individual Team Journals:** [`journals/`](./journals/)
  - [Keshav Batla (`1024170374`)](./journals/1024170374-keshav-batla/index.md)
  - [Diviyanshu (`1024170335`)](./journals/1024170335-diviyanshu/index.md)
  - [Gurshant (`1024170270`)](./journals/1024170270-gurshant/index.md)
- **MkDocs Documentation:** [`docs/`](./docs/) and [`mkdocs.yml`](./mkdocs.yml)
- **Submission Checklist:** [`FINAL_SUBMISSION_CHECKLIST.md`](./FINAL_SUBMISSION_CHECKLIST.md) (unresolved placeholders and live URL verification steps)
