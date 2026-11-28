# Database & Heuristic Scoring Documentation

## SQLAlchemy Schema (`Gurshant/database_analysis.py`)

![Entity Relationship Diagram](assets/diagrams/09_erd_diagram.png)

- **Active Runtime Table (`evaluation_sessions`):** Persists `original_prompt`, `original_response`, `enhanced_prompt`, `enhanced_response`, `prompt_improvements_json`, `original_scores_json`, `enhanced_scores_json`, `original_overall`, `enhanced_overall`, `overall_delta`, `model`, `mode`, and `created_at`.
- **Legacy Week-1 Tables (`prompts`, `responses`, `analysis_results`):** Retained in module definitions for backward compatibility; not written at runtime.
- **Driver Compatibility:** Defaults to local SQLite (`responselens.db`) using `NullPool`. Production `postgres://` and `postgresql://` URLs are automatically normalized to `postgresql+psycopg://` with `pool_pre_ping=True`.

## Five Heuristic Metrics (0–100)

1. **Relevance:** Topic keyword overlap between `original_prompt` (excluding stopwords, instruction verbs, and format meta-words) and `response`, awarding `1.0` for exact matches and `0.75` for $\ge 5$-char prefix matches.
2. **Clarity:** Prose average sentence length ($\text{clamp}(100 - \max(0, \bar{L} - 20) \times 3)$, or `70` for code-only outputs).
3. **Conciseness:** Explicit word limit overflow penalty when requested, else soft budget (`180` brief / `250` standard).
4. **Completeness:** Combines prompt clause coverage (`55%`) and explicit output requirement checks (`45%` when bullets, numbered counts, JSON, tables, or programming-context code are requested).
5. **Structure:** `50` for unstructured prose (`35` if structure was requested), up to `100` for lists, headings, code blocks, or tables matching requested format constraints.

Overall score uses equal 20% weights across all five metrics; `compare_responses` evaluates both responses against the **same `original_prompt`** and preserves positive, negative, and zero deltas honestly.
