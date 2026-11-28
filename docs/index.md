![TIET Logo](assets/tiet-logo.svg){ .tiet-logo }

**UCS503P: Software Engineering (Project)**  
**Thapar Institute of Engineering and Technology, Patiala (CSED)**

# ResponseLens — AI Response Analysis and Prompt Engineering Platform

**ResponseLens** is a full-stack React + FastAPI + SQLAlchemy platform that lets users enter a prompt, inspect the baseline Gemini response, examine an AI-engineered prompt instruction, compare the enhanced response produced by the same Gemini model, and review five transparent heuristic quality indicators side by side.

## Key Capabilities

- **Four-Panel Workspace:** Original Prompt → Original AI Response → AI-Enhanced Prompt (explicitly marked as an instruction) → Enhanced AI Response.
- **Three-Call Gemini Pipeline:** Uses `google-genai >= 2.0.0` (`models.generate_content`) with `<original_prompt>` data isolation and Pydantic-validated structured output (`OptimizedPromptSchema`).
- **Fair Heuristic Evaluation:** Evaluates both responses against the **same original prompt** using equal weights across Relevance, Clarity, Conciseness, Completeness, and Structure, supporting positive, negative, and zero deltas.
- **Dual-Environment Persistence:** SQLite locally (`responselens.db`) and PostgreSQL (`psycopg[binary]`) in production, with anonymous public-session storage disabled by default when `PUBLIC_DEPLOYMENT=true`.

> **Heuristic Transparency:** All scores reflect observable surface characteristics and do **not** verify factual accuracy or semantic correctness.
