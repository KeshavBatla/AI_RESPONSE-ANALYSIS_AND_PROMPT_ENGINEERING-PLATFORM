# API Reference

All routes are served by FastAPI (`KeshavBatla/backend_main.py`). Interactive Swagger docs are available at `/docs`.

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/health` | Returns `{"status": "ok"}`. |
| `POST` | `/api/generate` | Generates a live Gemini or labelled demo response (`prompt` max 12,000 chars). |
| `POST` | `/api/optimize` | Rewrites `prompt` into `{optimized_prompt, improvements, model, mode}` using structured JSON output. |
| `POST` | `/api/analyze` | Evaluates a single `(prompt, response)` pair across the five heuristic metrics. |
| `POST` | `/api/compare` | Scores both `original_response` and `enhanced_response` against `original_prompt` and optionally saves the session. |
| `GET` | `/api/history` | Returns saved sessions (`limit` 1–100). Returns HTTP `403` when `PUBLIC_DEPLOYMENT=true` without valid `X-History-Token`. |
| `GET` | `/api/history/{session_id}` | Returns one saved session by ID (`404` if missing, `403` if restricted). |

## Error Mapping

- `400`: Empty prompt, empty response, or blank comparison fields.
- `429`: Per-IP sliding-window rate limit exceeded or upstream Gemini quota exceeded.
- `502`: Upstream Gemini auth/model/empty-response failure (sanitized without credential leaks).
- `503`: Missing `GEMINI_API_KEY` (when `DEMO_MODE=false`) or exhausted transient Gemini 503 retries.
- `504`: Gemini HTTP client timeout (`GEMINI_TIMEOUT_MS`).
