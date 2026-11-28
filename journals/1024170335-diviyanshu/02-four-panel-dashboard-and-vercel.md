# Stage 2 : Four-Panel Workflow, Charting, and Production Build

**Milestone Window:** November 2026 (verified commit `fdedb6f` on November 29, 2026)

## Four-Panel Workspace & Staged Execution

- Transformed `Diviyansh/frontend_App.jsx` and `Diviyansh/frontend.css` into the final responsive four-column layout (4 columns on desktop `> 1240px`, 2 columns on tablet, 1 column on mobile) preserving the exact panel sequence:
  1. Original Prompt (editable textarea, character counter, Sample prompt, Clear, Generate & Optimize)
  2. Original AI Response (safe Markdown rendering, model metadata, Copy button)
  3. AI-Enhanced Prompt (explicit `INSTRUCTION TO MODEL` badge, improvement list, Copy button)
  4. Enhanced AI Response (safe Markdown rendering, same-model indicator, Copy button)
- Implemented staged sequential execution with `inFlightRef` duplicate-submission protection and per-stage **Retry stage** recovery that preserves previously completed panels.

## Visualization, History View & Vercel Readiness

- Integrated `react-markdown` + `remark-gfm` for XSS-safe rendering of headings, lists, tables, and fenced code blocks.
- Built a custom responsive SVG `GroupedBarChart`, overall KPI cards (including signed `+`, `-`, `0` deltas), comparison breakdown table, side-by-side observations, and explicit heuristic quality disclaimer.
- Separated the **History** tab (`GET /api/history`) from the main workspace so saved sessions can be reopened cleanly locally while handling `403` gracefully on public deployments.
- Scoped the `http://localhost:8000/api` fallback strictly to `import.meta.env.DEV` so `vite build` produces a clean Vercel bundle with zero hardcoded `localhost` URLs.
