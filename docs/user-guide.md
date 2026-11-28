# User Guide

## Four-Panel Evaluation Workspace

1. **Panel 1 — Original Prompt:** Enter any prompt (up to 12,000 characters) or click **Sample prompt ↗**, then click **Generate & Optimize →**.
2. **Panel 2 — Original AI Response:** Displays the baseline answer as soon as Stage 1 finishes, rendered safely as Markdown with model metadata and a **Copy** button.
3. **Panel 3 — AI-Enhanced Prompt:** Displays the rewritten instruction under an **INSTRUCTION TO MODEL** banner alongside itemized prompt engineering improvements.
4. **Panel 4 — Enhanced AI Response:** Displays the answer generated using the enhanced prompt and the **same configured Gemini model**.

![Completed Four-Panel Workflow](assets/screenshots/02-four-panel-workflow.png)

## Comparison Dashboard & History

Below the four panels, the **Response Quality Evaluation** section displays overall score KPIs, the signed point difference, an SVG grouped bar chart, a per-metric breakdown table, and observations for both responses.

![Metrics Comparison Dashboard](assets/screenshots/04-overall-scores-chart.png)

Click **History** in the top navigation bar to inspect locally saved sessions and reload any past evaluation into the workspace. On public deployments (`PUBLIC_DEPLOYMENT=true`), `/api/history` is restricted unless an authorized `X-History-Token` is provided.
