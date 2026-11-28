# Stage 2 : Prototype Integration and Migration to Google Gemini SDK

**Milestone Window:** October 11, 2026 – October 12, 2026  
**Verified Commits:** `d366621`, `01853e8`, `1af3311`, `324061f`, `b33a679`

## Prototype Integration & Mid-Sem Evaluation

- Integrated the React frontend (`Diviyansh/`), FastAPI routes (`KeshavBatla/backend_main.py`), and heuristic analyzer (`Gurshant/database_analysis.py`) into a runnable vertical slice (`d366621`).
- Implemented `GET /api/health`, `POST /api/generate`, and `POST /api/analyze`, along with server-side `.env` loading, input bounds (`MAX_PROMPT_LENGTH = 12_000`, `MAX_RESPONSE_LENGTH = 50_000`), CORS allowlisting, and explicit `DEMO_MODE` labelling.
- Migrated AI provider integration from Anthropic to Google Gemini (`google-genai`) in commit `01853e8` and compiled the Prototype Stage LaTeX report (`project-report-prototype-stage/main.tex`, `main.pdf`) plus `sequence_diagram.pdf` and `use_case_diagram.pdf` (`324061f`, `b33a679`).

## Key Technical Challenge Observed

- Prototype dependency `google-genai>=1.0,<2.0` (`1.75.0`) used the legacy Interactions API schema, which subsequently returned HTTP `400` upstream when Google deprecated the legacy steps format, motivating the SDK upgrade in the final phase.
