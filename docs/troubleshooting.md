# Troubleshooting

- **PowerShell blocks `npm` (`npm.ps1` execution policy error):** Run commands from Windows Command Prompt (`cmd.exe`) or invoke `npm.cmd` in PowerShell.
- **HTTP 503 from `/api/generate` or `/api/optimize`:** Either `GEMINI_API_KEY` is missing (with `DEMO_MODE=false`) or Gemini returned transient overload errors across all 3 retry attempts; wait briefly and click **Retry stage**.
- **HTTP 403 on `/api/history`:** Expected when `PUBLIC_DEPLOYMENT=true` without a matching `X-History-Token` header.
- **CORS blocked in browser:** Verify `FRONTEND_ORIGINS` on the backend matches the exact frontend origin (including scheme and port, with no trailing slash).
- **Port already in use:** Start Uvicorn on another port (`--port 8002`) and update `VITE_API_BASE_URL` for Vite.
