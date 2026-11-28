# Testing & Experimental Evaluation

## Automated Suite

```cmd
.venv\Scripts\python.exe -m pytest -v
cd Diviyansh && npm run build
```

- **Latest verified result (`fdedb6f`):** `31 passed in 1.55s` (`tests/test_analysis.py`, `tests/test_api.py`, `tests/test_optimizer.py`) with Gemini mocked.
- **Vite production build:** Succeeded in `1.79s` with zero `localhost` API URLs in `Diviyansh/dist/`.
- **PostgreSQL driver verification:** `build_engine('postgres://...')` verified `postgresql` + `psycopg`.

## Verified Live Runs (`gemini-3.1-flash-lite`)

Prompt: *"Explain photosynthesis to a class 8 student in three bullet points."*

| Run | Original Overall | Enhanced Overall | Delta | Notes |
|---|---|---|---|---|
| Example 1 | 89.4 (Clarity 47) | 95.0 (Clarity 75) | **+5.6** | Clarity improved +28 points |
| Example 2 | 93.6 (Clarity 68) | 92.8 (Clarity 64) | **-0.8** | Longer sentences lowered Clarity by -4 |
| Example 3 (Live UI) | 91.8 (Rel. 100) | 63.6 (Rel. 0) | **-28.2** | Enhanced answer omitted literal word "photosynthesis", showing lexical sensitivity |
