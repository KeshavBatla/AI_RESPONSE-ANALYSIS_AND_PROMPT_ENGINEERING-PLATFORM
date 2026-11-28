# Team Contributions & Known Limitations

## Team Members & Journals

- **Keshav Batla** (`1024170374`) — Backend API, Gemini SDK, Prompt Optimizer, Deployment ([Journal](../journals/1024170374-keshav-batla/index.md))
- **Diviyanshu** (`1024170335`) — React + Vite Four-Panel Dashboard & Charts ([Journal](../journals/1024170335-diviyanshu/index.md))
- **Gurshant** (`1024170270`) — Heuristic Engine, Fair Comparison & SQLAlchemy Persistence ([Journal](../journals/1024170270-gurshant/index.md))

## Known Limitations

- Heuristic metrics measure observable lexical and structural signals—never factual accuracy or semantic correctness.
- Process-memory rate limiting applies per worker process; multi-instance production scaling should enforce rate limits at the edge proxy.
- Single-turn prompt evaluation only; public anonymous session storage is disabled by default.
