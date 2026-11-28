# Stage 2 : Requirement-Aware Scoring, Fair Comparison, and PostgreSQL Persistence

**Milestone Window:** November 2026 (verified commit `fdedb6f` on November 29, 2026)

## Heuristic Refinements & Fair Comparison

- Added `_extract_prompt_requirements` to detect explicit user output constraints (bullet counts, numbered lists, item counts, word limits, JSON, tables, and programming-context code requests—refined during live testing to avoid false positives on school-level phrases such as `"class 8"`).
- Excluded instruction verbs and format meta-words (`bullet`, `points`, `class`, `student`) from topic keyword overlap when substantive topic terms exist, ensuring Relevance tracks subject coverage while Completeness and Structure track constraint adherence.
- Implemented `compare_responses(original_prompt, original_response, enhanced_response)` evaluating **both** responses against the **same original prompt** with equal weights (`compute_overall_score`) and honest signed deltas (`+`, `-`, `0`), explicitly labelled with `HEURISTIC_DISCLAIMER`.

## Runtime Persistence & Multi-Environment Database Support

- Added the active `EvaluationSession` ORM table (`evaluation_sessions`) and CRUD helpers (`init_db`, `save_evaluation_session`, `list_evaluation_sessions`, `get_evaluation_session`).
- Configured SQLite (`responselens.db`) with `NullPool` (preventing Windows file-locking issues) for local development and normalized `postgres://` / `postgresql://` `DATABASE_URL` strings to `postgresql+psycopg://` with `pool_pre_ping=True` for production PostgreSQL.
- Verified with unit tests in `tests/test_analysis.py` covering explicit constraints, negative/zero deltas, SQLite roundtrips, and PostgreSQL URL normalization.
