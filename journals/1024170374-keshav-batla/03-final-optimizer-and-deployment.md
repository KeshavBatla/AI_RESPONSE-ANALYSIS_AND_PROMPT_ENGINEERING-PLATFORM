# Stage 3 : Prompt Optimization Engine, SDK Upgrade, and Production Readiness

**Milestone Window:** November 2026 (verified commit `fdedb6f` on November 29, 2026)

## Implementation & SDK Migration

- Upgraded `requirements.txt` to `google-genai>=2.0.0,<4.0` (verified `3.6.1` locally) and migrated outbound generation to `client.models.generate_content` with `types.GenerateContentConfig`.
- Authored `KeshavBatla/prompt_optimizer.py` with `<original_prompt>` data delimiters, `OPTIMIZER_SYSTEM_INSTRUCTION`, Pydantic `OptimizedPromptSchema`, JSON fence stripping, plain-text fallback, and deterministic `optimize_prompt_demo`.
- Extended `KeshavBatla/backend_main.py` with `POST /api/optimize`, `POST /api/compare`, `GET /api/history`, and `GET /api/history/{session_id}`, ensuring the standard workflow uses three LLM calls (same `GEMINI_MODEL` for baseline and enhanced answer generation).

## Security, Error Handling & Deployment Configuration

- Added `APIError` status mapping (`429` quota, `401`/`403` auth, `400`/`404` model/request, `503` transient retry with backoff up to 3 attempts, `504` timeout, `502` empty response) and sanitized logging without credential leakage.
- Added per-IP sliding-window rate limiting (`RATE_LIMIT_PER_MINUTE`, `X-Forwarded-For` aware) and `PUBLIC_DEPLOYMENT=true` privacy controls (`ALLOW_PUBLIC_PERSISTENCE=false` default; `X-History-Token` protection).
- Authored `render.yaml`, `.env.example`, `tests/test_optimizer.py`, and expanded `tests/test_api.py` (`31 passed` in the final suite; live `gemini-3.1-flash-lite` end-to-end test verified).
