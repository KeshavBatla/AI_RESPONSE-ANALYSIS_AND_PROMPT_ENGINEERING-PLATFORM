import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import "./frontend.css";

const API_BASE = (
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.DEV ? "http://localhost:8000/api" : "/api")
).replace(/\/+$/, "");

const MAX_PROMPT_LENGTH = 12000;

const SAMPLE_PROMPT =
  "Explain photosynthesis to a class 8 student in three bullet points.";

const METRICS = [
  { key: "relevance", label: "Relevance", hint: "Key term overlap with original prompt" },
  { key: "clarity", label: "Clarity", hint: "Sentence length & readability" },
  { key: "conciseness", label: "Conciseness", hint: "Word budget & brevity adherence" },
  { key: "completeness", label: "Completeness", hint: "Coverage of parts & format rules" },
  { key: "structure", label: "Structure", hint: "Lists, headings, code & tables" },
];

const WORKFLOW_STAGES = [
  { id: "orig_gen", label: "1. Original response" },
  { id: "optimize", label: "2. Prompt optimization" },
  { id: "enh_gen", label: "3. Enhanced response" },
  { id: "compare", label: "4. Metric comparison" },
];

async function requestJson(path, options = {}) {
  const { method = "GET", body } = options;
  const response = await fetch(`${API_BASE}/${path}`, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((item) => item.msg).join(" ")
      : data.detail;
    const error = new Error(detail || `Request failed (${response.status})`);
    error.status = response.status;
    throw error;
  }
  return data;
}

function formatDelta(value, decimals = 0) {
  const num = Number(value);
  const formatted = decimals > 0 ? num.toFixed(decimals) : String(Math.round(num));
  if (num > 0) return `+${formatted}`;
  return formatted;
}

function deltaTone(value) {
  if (value > 0) return "positive";
  if (value < 0) return "negative";
  return "neutral";
}

function CopyButton({ text, label = "Copy" }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  return (
    <button
      type="button"
      className={`copy-button ${copied ? "copied" : ""}`}
      onClick={handleCopy}
      disabled={!text}
      aria-label={copied ? "Copied to clipboard" : `${label} to clipboard`}
    >
      {copied ? "Copied ✓" : label}
    </button>
  );
}

function MarkdownView({ content }) {
  return (
    <div className="markdown-body">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
    </div>
  );
}

function PanelStatus({ loading, message, emptyText }) {
  if (loading) {
    return (
      <div className="panel-loading" role="status">
        <span className="spinner" />
        <span>{message}</span>
      </div>
    );
  }
  return (
    <div className="panel-empty">
      <span className="empty-dot" aria-hidden="true" />
      <p>{emptyText}</p>
    </div>
  );
}

function GroupedBarChart({ originalScores, enhancedScores }) {
  const width = 760;
  const height = 270;
  const margin = { top: 24, right: 20, bottom: 48, left: 42 };
  const plotWidth = width - margin.left - margin.right;
  const plotHeight = height - margin.top - margin.bottom;
  const groupWidth = plotWidth / METRICS.length;
  const barWidth = Math.min(34, groupWidth * 0.28);
  const gap = 8;
  const ticks = [0, 25, 50, 75, 100];

  return (
    <div className="chart-wrap">
      <div className="chart-legend" aria-label="Chart legend">
        <span className="legend-item">
          <span className="legend-swatch orig" /> Original Response
        </span>
        <span className="legend-item">
          <span className="legend-swatch enh" /> Enhanced Response
        </span>
      </div>
      <svg
        className="grouped-chart"
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="Grouped bar chart comparing original and enhanced response heuristic scores across five metrics"
      >
        {ticks.map((tick) => {
          const y = margin.top + plotHeight - (tick / 100) * plotHeight;
          return (
            <g key={tick}>
              <line
                x1={margin.left}
                x2={width - margin.right}
                y1={y}
                y2={y}
                stroke="#e7eef0"
                strokeDasharray={tick === 0 ? undefined : "3 4"}
              />
              <text
                x={margin.left - 8}
                y={y + 4}
                textAnchor="end"
                fontSize="11"
                fill="#7a8b93"
              >
                {tick}
              </text>
            </g>
          );
        })}

        {METRICS.map((metric, idx) => {
          const origVal = Number(originalScores[metric.key] ?? 0);
          const enhVal = Number(enhancedScores[metric.key] ?? 0);
          const groupCenter = margin.left + groupWidth * idx + groupWidth / 2;
          const origX = groupCenter - barWidth - gap / 2;
          const enhX = groupCenter + gap / 2;
          const origH = (origVal / 100) * plotHeight;
          const enhH = (enhVal / 100) * plotHeight;
          const origY = margin.top + plotHeight - origH;
          const enhY = margin.top + plotHeight - enhH;

          return (
            <g key={metric.key}>
              <rect
                x={origX}
                y={origY}
                width={barWidth}
                height={origH}
                rx="5"
                fill="#7ea3a8"
              />
              <text
                x={origX + barWidth / 2}
                y={origY - 6}
                textAnchor="middle"
                fontSize="11"
                fontWeight="600"
                fill="#526a73"
              >
                {origVal}
              </text>

              <rect
                x={enhX}
                y={enhY}
                width={barWidth}
                height={enhH}
                rx="5"
                fill="#087e82"
              />
              <text
                x={enhX + barWidth / 2}
                y={enhY - 6}
                textAnchor="middle"
                fontSize="11"
                fontWeight="700"
                fill="#07676b"
              >
                {enhVal}
              </text>

              <text
                x={groupCenter}
                y={height - 16}
                textAnchor="middle"
                fontSize="12"
                fontWeight="600"
                fill="#29404d"
              >
                {metric.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export default function App() {
  const [activeView, setActiveView] = useState("workspace");
  const [prompt, setPrompt] = useState("");

  // Stage outputs
  const [originalResult, setOriginalResult] = useState(null);
  const [optimization, setOptimization] = useState(null);
  const [enhancedResult, setEnhancedResult] = useState(null);
  const [comparison, setComparison] = useState(null);

  // Pipeline state
  const [activeStage, setActiveStage] = useState(null);
  const [completedStages, setCompletedStages] = useState([]);
  const [failedStage, setFailedStage] = useState(null);
  const [error, setError] = useState(null);
  const inFlightRef = useRef(false);

  // History view state (kept separate from the 4-panel dashboard)
  const [historyItems, setHistoryItems] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState(null);

  const isRunning = activeStage !== null;

  const fetchHistory = async () => {
    setHistoryLoading(true);
    setHistoryError(null);
    try {
      const data = await requestJson("history?limit=25");
      setHistoryItems(data.items || []);
    } catch (err) {
      setHistoryError(
        err instanceof Error ? err.message : "Could not load evaluation history."
      );
    } finally {
      setHistoryLoading(false);
    }
  };

  useEffect(() => {
    if (activeView === "history") {
      fetchHistory();
    }
  }, [activeView]);

  const executePipeline = async ({ startFrom = "orig_gen" } = {}) => {
    const cleanPrompt = prompt.trim();
    if (!cleanPrompt) {
      setError("Enter a prompt before starting the evaluation workflow.");
      return;
    }
    if (inFlightRef.current) return;
    inFlightRef.current = true;
    setError(null);
    setFailedStage(null);

    let origResp = originalResult;
    let optData = optimization;
    let enhResp = enhancedResult;

    if (startFrom === "orig_gen") {
      origResp = null;
      optData = null;
      enhResp = null;
      setOriginalResult(null);
      setOptimization(null);
      setEnhancedResult(null);
      setComparison(null);
      setCompletedStages([]);
    } else if (startFrom === "optimize") {
      optData = null;
      enhResp = null;
      setOptimization(null);
      setEnhancedResult(null);
      setComparison(null);
      setCompletedStages(["orig_gen"]);
    } else if (startFrom === "enh_gen") {
      enhResp = null;
      setEnhancedResult(null);
      setComparison(null);
      setCompletedStages(["orig_gen", "optimize"]);
    } else if (startFrom === "compare") {
      setComparison(null);
      setCompletedStages(["orig_gen", "optimize", "enh_gen"]);
    }

    try {
      // Stage 1: Generate response from original prompt
      if (!origResp) {
        setActiveStage("orig_gen");
        origResp = await requestJson("generate", {
          method: "POST",
          body: { prompt: cleanPrompt },
        });
        setOriginalResult(origResp);
        setCompletedStages((prev) => [...new Set([...prev, "orig_gen"])]);
      }

      // Stage 2: Optimize original prompt into an enhanced instruction
      if (!optData) {
        setActiveStage("optimize");
        optData = await requestJson("optimize", {
          method: "POST",
          body: { prompt: cleanPrompt },
        });
        setOptimization(optData);
        setCompletedStages((prev) => [...new Set([...prev, "optimize"])]);
      }

      // Stage 3: Generate response from enhanced prompt (same model)
      if (!enhResp) {
        setActiveStage("enh_gen");
        enhResp = await requestJson("generate", {
          method: "POST",
          body: { prompt: optData.optimized_prompt },
        });
        setEnhancedResult(enhResp);
        setCompletedStages((prev) => [...new Set([...prev, "enh_gen"])]);
      }

      // Stage 4: Evaluate & fairly compare both responses against original prompt
      setActiveStage("compare");
      const compared = await requestJson("compare", {
        method: "POST",
        body: {
          original_prompt: cleanPrompt,
          original_response: origResp.response,
          enhanced_response: enhResp.response,
          enhanced_prompt: optData.optimized_prompt,
          prompt_improvements: optData.improvements || [],
          model: enhResp.model || origResp.model,
          mode: enhResp.mode || origResp.mode || "live",
          save_history: true,
        },
      });
      setComparison(compared);
      setCompletedStages(["orig_gen", "optimize", "enh_gen", "compare"]);
    } catch (err) {
      setFailedStage((current) => current || activeStage || startFrom);
      setError(
        err instanceof Error
          ? err.message
          : "An unexpected error occurred during the workflow."
      );
      setActiveStage((current) => {
        if (current) setFailedStage(current);
        return null;
      });
    } finally {
      inFlightRef.current = false;
      setActiveStage(null);
    }
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    executePipeline({ startFrom: "orig_gen" });
  };

  const handleRetry = () => {
    const stageToRetry = failedStage || "orig_gen";
    executePipeline({ startFrom: stageToRetry });
  };

  const handleLoadSample = () => {
    if (isRunning) return;
    setPrompt(SAMPLE_PROMPT);
    setError(null);
  };

  const handleReset = () => {
    if (isRunning) return;
    setPrompt("");
    setOriginalResult(null);
    setOptimization(null);
    setEnhancedResult(null);
    setComparison(null);
    setCompletedStages([]);
    setFailedStage(null);
    setError(null);
  };

  const handleLoadSession = (session) => {
    setPrompt(session.original_prompt);
    setOriginalResult({
      response: session.original_response,
      model: session.model,
      mode: session.mode,
    });
    setOptimization({
      optimized_prompt: session.enhanced_prompt,
      improvements: session.prompt_improvements || [],
      model: session.model,
      mode: session.mode,
    });
    setEnhancedResult({
      response: session.enhanced_response,
      model: session.model,
      mode: session.mode,
    });

    const metricDeltas = {};
    const summary = [];
    for (const m of METRICS) {
      const orig = Number(session.original_scores[m.key] ?? 0);
      const enh = Number(session.enhanced_scores[m.key] ?? 0);
      const diff = enh - orig;
      metricDeltas[m.key] = diff;
      if (diff > 0) summary.push(`${m.label} improved by +${diff} points (${orig} → ${enh}).`);
      else if (diff < 0) summary.push(`${m.label} decreased by ${diff} points (${orig} → ${enh}).`);
      else summary.push(`${m.label} remained unchanged at ${orig}/100.`);
    }

    setComparison({
      original_scores: session.original_scores,
      enhanced_scores: session.enhanced_scores,
      original_overall: session.original_overall,
      enhanced_overall: session.enhanced_overall,
      metric_deltas: metricDeltas,
      overall_delta: session.overall_delta,
      comparison_summary: summary,
      weighting: "equal",
      is_heuristic: true,
      disclaimer:
        "All scores are transparent heuristic quality indicators based on observable surface features. They do not measure factual accuracy or semantic correctness.",
      session_id: session.id,
    });
    setCompletedStages(["orig_gen", "optimize", "enh_gen", "compare"]);
    setFailedStage(null);
    setError(null);
    setActiveView("workspace");
  };

  const isDemoMode =
    originalResult?.mode === "demo" ||
    optimization?.mode === "demo" ||
    enhancedResult?.mode === "demo";

  return (
    <div className="app-frame">
      <header className="topbar">
        <div className="topbar-inner">
          <a
            className="brand"
            href="#workspace"
            onClick={(e) => {
              e.preventDefault();
              setActiveView("workspace");
            }}
          >
            <span className="brand-mark" aria-hidden="true">R</span>
            <span>ResponseLens</span>
          </a>

          <nav className="topbar-nav" aria-label="Primary sections">
            <button
              type="button"
              className={`nav-pill ${activeView === "workspace" ? "active" : ""}`}
              onClick={() => setActiveView("workspace")}
            >
              Evaluation Workspace
            </button>
            <button
              type="button"
              className={`nav-pill ${activeView === "history" ? "active" : ""}`}
              onClick={() => setActiveView("history")}
            >
              History
            </button>
          </nav>
        </div>
      </header>

      <main className="app-shell">
        {activeView === "workspace" ? (
          <>
            <section className="hero-bar">
              <div>
                <p className="eyebrow">AI RESPONSE ANALYSIS &amp; PROMPT ENGINEERING</p>
                <h1>
                  Compare raw vs. <span>engineered prompts</span> side by side.
                </h1>
                <p className="intro-copy">
                  Run your original prompt, let Gemini engineer a stronger instruction,
                  generate the improved answer, and inspect five transparent heuristic metrics.
                </p>
              </div>
              {(isRunning || completedStages.length > 0) && (
                <ol className="stage-stepper" aria-label="Workflow progress">
                  {WORKFLOW_STAGES.map((stage) => {
                    const done = completedStages.includes(stage.id);
                    const active = activeStage === stage.id;
                    const failed = !active && failedStage === stage.id;
                    return (
                      <li
                        key={stage.id}
                        className={`stage-step ${done ? "done" : ""} ${active ? "active" : ""} ${failed ? "failed" : ""}`}
                      >
                        <span className="stage-dot" aria-hidden="true">
                          {done ? "✓" : active ? "•" : failed ? "!" : ""}
                        </span>
                        <span>{stage.label}</span>
                      </li>
                    );
                  })}
                </ol>
              )}
            </section>

            {isDemoMode && (
              <div className="demo-banner" role="note">
                <span aria-hidden="true">ⓘ</span>
                <div>
                  <strong>Demo Mode Active</strong>
                  <p>
                    Deterministic sample outputs are displayed because live Gemini
                    credentials are not configured on the backend.
                  </p>
                </div>
              </div>
            )}

            {error && (
              <div className="error-banner" role="alert">
                <div>
                  <strong>Workflow Error</strong>
                  <p>{error}</p>
                </div>
                <div className="error-actions">
                  <button
                    type="button"
                    className="retry-button"
                    onClick={handleRetry}
                    disabled={isRunning}
                  >
                    Retry stage
                  </button>
                </div>
              </div>
            )}

            {/* FOUR-PANEL WORKSPACE IN EXACT ORDER */}
            <section className="four-panel-grid" aria-label="Prompt and response workflow panels">
              {/* PANEL 1: ORIGINAL PROMPT */}
              <form className="panel workflow-panel panel-prompt" onSubmit={handleSubmit}>
                <header className="panel-header">
                  <div>
                    <span className="panel-step">PANEL 01</span>
                    <h2>Original Prompt</h2>
                  </div>
                  <button
                    type="button"
                    className="text-button"
                    onClick={handleLoadSample}
                    disabled={isRunning}
                  >
                    Sample prompt ↗
                  </button>
                </header>

                <label className="visually-hidden" htmlFor="original-prompt-input">
                  Original prompt
                </label>
                <textarea
                  id="original-prompt-input"
                  className="prompt-textarea"
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder="Enter any prompt (coding, explanation, creative writing, summary, analysis)..."
                  maxLength={MAX_PROMPT_LENGTH}
                  rows={10}
                  disabled={isRunning}
                />

                <div className="panel-footer">
                  <span className="char-counter">
                    {prompt.length.toLocaleString()} / {MAX_PROMPT_LENGTH.toLocaleString()} chars
                  </span>
                  <div className="panel-actions">
                    {(originalResult || prompt) && (
                      <button
                        type="button"
                        className="ghost-button"
                        onClick={handleReset}
                        disabled={isRunning}
                      >
                        Clear
                      </button>
                    )}
                    <button
                      type="submit"
                      className="primary-button"
                      disabled={isRunning || !prompt.trim()}
                    >
                      {isRunning ? (
                        <>
                          <span className="spinner" /> Running…
                        </>
                      ) : (
                        <>Generate &amp; Optimize →</>
                      )}
                    </button>
                  </div>
                </div>
              </form>

              {/* PANEL 2: ORIGINAL AI RESPONSE */}
              <article className="panel workflow-panel panel-original-response">
                <header className="panel-header">
                  <div>
                    <span className="panel-step">PANEL 02</span>
                    <h2>Original AI Response</h2>
                  </div>
                  <CopyButton text={originalResult?.response || ""} />
                </header>

                <div className="meta-strip">
                  <span className="meta-label">MODEL</span>
                  <span className="meta-value">
                    {originalResult ? originalResult.model : "Pending"}
                  </span>
                  {originalResult && (
                    <span className={`mode-pill ${originalResult.mode}`}>
                      {originalResult.mode === "live" ? "Live" : "Demo"}
                    </span>
                  )}
                </div>

                <div className="panel-body">
                  {originalResult ? (
                    <MarkdownView content={originalResult.response} />
                  ) : (
                    <PanelStatus
                      loading={activeStage === "orig_gen"}
                      message="Generating baseline response from your original prompt…"
                      emptyText="The baseline AI response generated from your original prompt will appear here."
                    />
                  )}
                </div>
              </article>

              {/* PANEL 3: AI-ENHANCED PROMPT */}
              <article className="panel workflow-panel panel-enhanced-prompt">
                <header className="panel-header">
                  <div>
                    <span className="panel-step">PANEL 03</span>
                    <h2>AI-Enhanced Prompt</h2>
                  </div>
                  <CopyButton text={optimization?.optimized_prompt || ""} />
                </header>

                <div className="instruction-badge" role="note">
                  <span>INSTRUCTION TO MODEL</span>
                  <small>Rewritten prompt — not an answer</small>
                </div>

                <div className="panel-body">
                  {optimization ? (
                    <>
                      <div className="enhanced-prompt-box">
                        <pre>{optimization.optimized_prompt}</pre>
                      </div>
                      {optimization.improvements?.length > 0 && (
                        <div className="improvements-box">
                          <h3>Prompt Engineering Improvements</h3>
                          <ul>
                            {optimization.improvements.map((item, idx) => (
                              <li key={`${idx}-${item}`}>{item}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </>
                  ) : (
                    <PanelStatus
                      loading={activeStage === "optimize"}
                      message="Engineering an improved standalone prompt instruction…"
                      emptyText="Gemini's rewritten prompt instruction and applied improvements will appear here."
                    />
                  )}
                </div>
              </article>

              {/* PANEL 4: ENHANCED AI RESPONSE */}
              <article className="panel workflow-panel panel-enhanced-response">
                <header className="panel-header">
                  <div>
                    <span className="panel-step">PANEL 04</span>
                    <h2>Enhanced AI Response</h2>
                  </div>
                  <CopyButton text={enhancedResult?.response || ""} />
                </header>

                <div className="meta-strip">
                  <span className="meta-label">MODEL</span>
                  <span className="meta-value">
                    {enhancedResult ? enhancedResult.model : "Pending"}
                  </span>
                  {enhancedResult && (
                    <span className={`mode-pill ${enhancedResult.mode}`}>
                      {enhancedResult.mode === "live" ? "Live" : "Demo"}
                    </span>
                  )}
                </div>

                <div className="panel-body">
                  {enhancedResult ? (
                    <MarkdownView content={enhancedResult.response} />
                  ) : (
                    <PanelStatus
                      loading={activeStage === "enh_gen"}
                      message="Generating response from the AI-enhanced prompt…"
                      emptyText="The response generated from the enhanced prompt will appear here."
                    />
                  )}
                </div>
              </article>
            </section>

            {/* FULL-WIDTH METRICS COMPARISON DASHBOARD */}
            {activeStage === "compare" && !comparison && (
              <section className="panel comparison-loading" role="status">
                <span className="spinner" />
                <span>Evaluating both responses against your original prompt…</span>
              </section>
            )}

            {comparison && (
              <section className="comparison-dashboard" aria-live="polite">
                <div className="comparison-header">
                  <div>
                    <p className="eyebrow">05 / BEFORE VS. AFTER METRICS COMPARISON</p>
                    <h2>Response Quality Evaluation</h2>
                  </div>
                  <p className="heuristic-note">
                    Both responses are scored against the <strong>same original prompt</strong> using
                    equal-weighted heuristic indicators (not a factual accuracy check).
                  </p>
                </div>

                <div className="kpi-row">
                  <div className="panel kpi-card">
                    <span className="kpi-label">Original Overall Score</span>
                    <strong className="kpi-value">
                      {comparison.original_overall.toFixed(1)}
                      <small>/100</small>
                    </strong>
                    <span className="kpi-sub">Equal weight across 5 heuristic metrics</span>
                  </div>

                  <div className="panel kpi-card highlight">
                    <span className="kpi-label">Enhanced Overall Score</span>
                    <strong className="kpi-value teal">
                      {comparison.enhanced_overall.toFixed(1)}
                      <small>/100</small>
                    </strong>
                    <span className="kpi-sub">Scored against original requirements</span>
                  </div>

                  <div className="panel kpi-card">
                    <span className="kpi-label">Overall Score Difference</span>
                    <strong className={`kpi-value delta ${deltaTone(comparison.overall_delta)}`}>
                      {formatDelta(comparison.overall_delta, 1)}
                      <small> pts</small>
                    </strong>
                    <span className="kpi-sub">
                      {comparison.overall_delta > 0
                        ? "Net heuristic improvement"
                        : comparison.overall_delta < 0
                        ? "Net heuristic regression"
                        : "No net change"}
                    </span>
                  </div>
                </div>

                <div className="comparison-grid">
                  <div className="panel chart-panel">
                    <div className="subpanel-head">
                      <h3>Grouped Metric Comparison</h3>
                      <span>0–100 heuristic scale</span>
                    </div>
                    <GroupedBarChart
                      originalScores={comparison.original_scores}
                      enhancedScores={comparison.enhanced_scores}
                    />
                  </div>

                  <div className="panel table-panel">
                    <div className="subpanel-head">
                      <h3>Metric Breakdown Table</h3>
                      <span>Equal weights (20% each)</span>
                    </div>
                    <div className="table-scroll">
                      <table className="comparison-table">
                        <thead>
                          <tr>
                            <th>Metric</th>
                            <th>Original</th>
                            <th>Enhanced</th>
                            <th>Difference</th>
                          </tr>
                        </thead>
                        <tbody>
                          {METRICS.map((m) => {
                            const orig = comparison.original_scores[m.key];
                            const enh = comparison.enhanced_scores[m.key];
                            const diff = comparison.metric_deltas[m.key];
                            return (
                              <tr key={m.key}>
                                <td>
                                  <span className="metric-name">{m.label}</span>
                                  <small className="metric-hint">{m.hint}</small>
                                </td>
                                <td>{orig}</td>
                                <td><strong>{enh}</strong></td>
                                <td>
                                  <span className={`delta-badge ${deltaTone(diff)}`}>
                                    {formatDelta(diff)} pts
                                  </span>
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>

                <div className="observations-grid">
                  <article className="panel obs-card">
                    <h3>Original Response Observations</h3>
                    <ul>
                      {comparison.original_scores.explanations.map((line, idx) => (
                        <li key={`orig-${idx}`}>{line}</li>
                      ))}
                    </ul>
                  </article>

                  <article className="panel obs-card">
                    <h3>Enhanced Response Observations</h3>
                    <ul>
                      {comparison.enhanced_scores.explanations.map((line, idx) => (
                        <li key={`enh-${idx}`}>{line}</li>
                      ))}
                    </ul>
                  </article>

                  <article className="panel obs-card">
                    <h3>Improvements &amp; Prompt Summary</h3>
                    <ul>
                      {comparison.comparison_summary.map((line, idx) => (
                        <li key={`sum-${idx}`}>{line}</li>
                      ))}
                    </ul>
                    {optimization?.improvements?.length > 0 && (
                      <div className="prompt-summary-tags">
                        {optimization.improvements.map((imp, idx) => (
                          <span key={`imp-${idx}`} className="imp-tag">{imp}</span>
                        ))}
                      </div>
                    )}
                  </article>
                </div>

                <div className="disclaimer-box" role="note">
                  <strong>Heuristic Quality Disclaimer:</strong> {comparison.disclaimer}
                </div>
              </section>
            )}
          </>
        ) : (
          <section className="history-view" aria-label="Saved evaluation history">
            <div className="history-header">
              <div>
                <p className="eyebrow">EVALUATION ARCHIVE</p>
                <h1>Saved Evaluation Sessions</h1>
                <p className="intro-copy">
                  Inspect previously completed four-panel runs and reload any session into the workspace.
                </p>
              </div>
              <button
                type="button"
                className="ghost-button"
                onClick={fetchHistory}
                disabled={historyLoading}
              >
                {historyLoading ? "Refreshing…" : "Refresh"}
              </button>
            </div>

            {historyError && (
              <div className="error-banner" role="alert">
                <div>
                  <strong>History Unavailable</strong>
                  <p>{historyError}</p>
                </div>
              </div>
            )}

            {historyLoading ? (
              <div className="panel comparison-loading" role="status">
                <span className="spinner" />
                <span>Loading saved sessions…</span>
              </div>
            ) : !historyError && historyItems.length === 0 ? (
              <div className="panel empty-history">
                <p>No completed evaluation sessions saved yet. Run a prompt in the Evaluation Workspace first.</p>
              </div>
            ) : (
              <div className="history-list">
                {historyItems.map((item) => (
                  <article key={item.id} className="panel history-card">
                    <div className="history-card-top">
                      <span className="history-date">
                        {new Date(item.created_at).toLocaleString()} · {item.model} ({item.mode})
                      </span>
                      <span className={`delta-badge ${deltaTone(item.overall_delta)}`}>
                        {item.original_overall.toFixed(1)} → {item.enhanced_overall.toFixed(1)} ({formatDelta(item.overall_delta, 1)} pts)
                      </span>
                    </div>
                    <p className="history-prompt">{item.original_prompt}</p>
                    <div className="history-card-actions">
                      <button
                        type="button"
                        className="primary-button small"
                        onClick={() => handleLoadSession(item)}
                      >
                        Open in Workspace →
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
        )}
      </main>

      <footer className="footer">
        <span>ResponseLens — Prompt Engineering &amp; Response Analysis Platform</span>
        <span>All metric scores are heuristic indicators and do not guarantee factual correctness.</span>
      </footer>
    </div>
  );
}
