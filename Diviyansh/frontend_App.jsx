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
  { id: "orig_gen", label: "1. Baseline answer" },
  { id: "optimize", label: "2. Prompt rewrite" },
  { id: "orig_judge", label: "3. Baseline score" },
  { id: "enh_gen", label: "4. Improved answer" },
  { id: "compare", label: "5. Compare" },
];

function estimateInitialTokens(promptText) {
  const promptTok = Math.max(10, Math.ceil((promptText || "").length / 4));
  // Baseline gen + rewrite + baseline judge
  return promptTok * 3 + 1800;
}

function estimateImprovedTokens(optimizedPromptText) {
  const promptTok = Math.max(20, Math.ceil((optimizedPromptText || "").length / 4));
  // Enhanced gen + comparison judge
  return promptTok * 2 + 1600;
}

async function requestJson(path, options = {}) {
  const { method = "GET", body, signal, timeoutMs = 45000 } = options;

  let timeoutId = null;
  let effectiveSignal = signal;

  if (timeoutMs > 0 && typeof AbortController !== "undefined") {
    const timeoutController = new AbortController();
    if (signal) {
      signal.addEventListener("abort", () => timeoutController.abort(signal.reason), { once: true });
    }
    timeoutId = window.setTimeout(() => {
      timeoutController.abort(new Error("Stage request timed out after 45 seconds. The server might be waking up or busy."));
    }, timeoutMs);
    effectiveSignal = timeoutController.signal;
  }

  try {
    const response = await fetch(`${API_BASE}/${path}`, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: effectiveSignal,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      let detailMsg = "Request failed";
      let errorObj = null;

      if (data && typeof data.detail === "object" && !Array.isArray(data.detail)) {
        errorObj = data.detail;
        detailMsg = data.detail.message || JSON.stringify(data.detail);
      } else if (Array.isArray(data?.detail)) {
        detailMsg = data.detail.map((item) => item.msg || JSON.stringify(item)).join(" ");
      } else if (typeof data?.detail === "string") {
        detailMsg = data.detail;
      } else {
        detailMsg = `Request failed (${response.status})`;
      }

      const error = new Error(detailMsg);
      error.status = response.status;
      error.details = errorObj;
      throw error;
    }
    return data;
  } finally {
    if (timeoutId) {
      window.clearTimeout(timeoutId);
    }
  }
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
  const [lockProvider, setLockProvider] = useState(true);

  // Stage outputs
  const [originalResult, setOriginalResult] = useState(null);
  const [optimization, setOptimization] = useState(null);
  const [baselineJudge, setBaselineJudge] = useState(null);
  const [enhancedResult, setEnhancedResult] = useState(null);
  const [comparison, setComparison] = useState(null);

  // Pipeline state
  const [activeStage, setActiveStage] = useState(null);
  const [completedStages, setCompletedStages] = useState([]);
  const [failedStage, setFailedStage] = useState(null);
  const [error, setError] = useState(null);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const inFlightRef = useRef(false);
  const abortControllerRef = useRef(null);

  // Warmup and slow request state
  const [backendWarming, setBackendWarming] = useState(false);
  const [backendReady, setBackendReady] = useState(false);

  // History view state (kept separate from the 4-panel dashboard)
  const [historyItems, setHistoryItems] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState(null);

  const isRunning = activeStage !== null;

  // Warmup ping on page load to wake up Render cold starts
  useEffect(() => {
    let unmounted = false;
    requestJson("health", { timeoutMs: 12000 })
      .then(() => {
        if (!unmounted) setBackendReady(true);
      })
      .catch(() => {
        if (!unmounted) setBackendReady(false);
      });
    return () => {
      unmounted = true;
    };
  }, []);

  // Per-stage elapsed timer
  useEffect(() => {
    let intervalId = null;
    if (isRunning) {
      setElapsedSeconds(0);
      intervalId = window.setInterval(() => {
        setElapsedSeconds((prev) => prev + 1);
      }, 1000);
    } else {
      setElapsedSeconds(0);
    }
    return () => {
      if (intervalId) window.clearInterval(intervalId);
    };
  }, [isRunning, activeStage]);

  const cancelPipeline = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort(new Error("Workflow was cancelled by the user."));
      abortControllerRef.current = null;
    }
    inFlightRef.current = false;
    setActiveStage(null);
    setError("Stage was cancelled.");
  };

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

  const executePipeline = async ({ startFrom = "orig_gen", stopAfter = null } = {}) => {
    const cleanPrompt = prompt.trim();
    if (!cleanPrompt) {
      setError("Enter a prompt before starting the evaluation workflow.");
      return;
    }
    if (inFlightRef.current) return;
    inFlightRef.current = true;
    setError(null);
    setFailedStage(null);

    const runController = new AbortController();
    abortControllerRef.current = runController;

    let origResp = originalResult;
    let optData = optimization;
    let baseJudge = baselineJudge;
    let enhResp = enhancedResult;

    if (startFrom === "orig_gen") {
      origResp = null;
      optData = null;
      baseJudge = null;
      enhResp = null;
      setOriginalResult(null);
      setOptimization(null);
      setBaselineJudge(null);
      setEnhancedResult(null);
      setComparison(null);
      setCompletedStages([]);
    } else if (startFrom === "optimize") {
      optData = null;
      baseJudge = null;
      enhResp = null;
      setOptimization(null);
      setBaselineJudge(null);
      setEnhancedResult(null);
      setComparison(null);
      setCompletedStages(["orig_gen"]);
    } else if (startFrom === "orig_judge") {
      baseJudge = null;
      setBaselineJudge(null);
      setCompletedStages(["orig_gen", "optimize"]);
    } else if (startFrom === "enh_gen") {
      enhResp = null;
      setEnhancedResult(null);
      setComparison(null);
      setCompletedStages((prev) =>
        [...new Set([...prev, "orig_gen", "optimize", ...(baseJudge ? ["orig_judge"] : [])])]
      );
    } else if (startFrom === "compare") {
      setComparison(null);
      setCompletedStages((prev) =>
        [...new Set([...prev, "orig_gen", "optimize", ...(baseJudge ? ["orig_judge"] : []), "enh_gen"])]
      );
    }

    try {
      // Call 1: Baseline response to ORIGINAL prompt
      if (!origResp) {
        setActiveStage("orig_gen");
        origResp = await requestJson("generate", {
          method: "POST",
          body: { prompt: cleanPrompt },
          signal: runController.signal,
          timeoutMs: 45000,
        });
        setOriginalResult(origResp);
        setCompletedStages((prev) => [...new Set([...prev, "orig_gen"])]);
      }

      const lockedProviderName = lockProvider && origResp?.provider ? origResp.provider : null;

      // Call 2: Prompt rewrite
      if (!optData) {
        setActiveStage("optimize");
        optData = await requestJson("optimize", {
          method: "POST",
          body: { prompt: cleanPrompt, locked_provider: lockedProviderName },
          signal: runController.signal,
          timeoutMs: 45000,
        });
        setOptimization(optData);
        setCompletedStages((prev) => [...new Set([...prev, "optimize"])]);
      }

      // Call 3: AI Judge scores baseline answer
      if (!baseJudge && (startFrom === "orig_gen" || startFrom === "optimize" || startFrom === "orig_judge")) {
        setActiveStage("orig_judge");
        baseJudge = await requestJson("judge", {
          method: "POST",
          body: {
            prompt: cleanPrompt,
            response: origResp.response,
            locked_provider: lockedProviderName,
          },
          signal: runController.signal,
          timeoutMs: 45000,
        });
        setBaselineJudge(baseJudge);
        setCompletedStages((prev) => [...new Set([...prev, "orig_judge"])]);
      }

      // On-demand gate: stop after baseline score unless user triggered improved answer
      if (stopAfter === "orig_judge") {
        return;
      }

      // Call 4: Generate response from enhanced prompt (same provider if locked)
      if (!enhResp) {
        setActiveStage("enh_gen");
        enhResp = await requestJson("generate", {
          method: "POST",
          body: { prompt: optData.optimized_prompt, locked_provider: lockedProviderName },
          signal: runController.signal,
          timeoutMs: 45000,
        });
        setEnhancedResult(enhResp);
        setCompletedStages((prev) => [...new Set([...prev, "enh_gen"])]);
      }

      // Call 5: ONE comparison judge call scoring BOTH answers against original prompt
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
          use_judge: true,
          locked_provider: lockedProviderName,
        },
        signal: runController.signal,
        timeoutMs: 45000,
      });
      setComparison(compared);
      setCompletedStages(["orig_gen", "optimize", "orig_judge", "enh_gen", "compare"]);
    } catch (err) {
      if (runController.signal.aborted) {
        setError(runController.signal.reason?.message || "Workflow request was cancelled.");
      } else {
        setFailedStage((current) => current || activeStage || startFrom);
        setError(
          err instanceof Error
            ? err.message
            : "An unexpected error occurred during the workflow."
        );
      }
      setActiveStage((current) => {
        if (current && !runController.signal.aborted) setFailedStage(current);
        return null;
      });
    } finally {
      inFlightRef.current = false;
      abortControllerRef.current = null;
      setActiveStage(null);
    }
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    executePipeline({ startFrom: "orig_gen", stopAfter: "orig_judge" });
  };

  const handleGenerateImproved = () => {
    executePipeline({ startFrom: "enh_gen", stopAfter: null });
  };

  const handleRetry = () => {
    const stageToRetry = failedStage || "orig_gen";
    const stopAfter =
      stageToRetry === "orig_gen" || stageToRetry === "optimize" || stageToRetry === "orig_judge"
        ? "orig_judge"
        : null;
    executePipeline({ startFrom: stageToRetry, stopAfter });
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
    setBaselineJudge(null);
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
                <div className="stepper-container">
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
                          {active && (
                            <span className="stage-timer" aria-label="Elapsed stage time">
                              ({elapsedSeconds}s)
                            </span>
                          )}
                        </li>
                      );
                    })}
                  </ol>
                  {isRunning && (
                    <button
                      type="button"
                      className="cancel-run-button"
                      onClick={cancelPipeline}
                      aria-label="Cancel active workflow"
                    >
                      Cancel
                    </button>
                  )}
                </div>
              )}
            </section>

            {isRunning && elapsedSeconds >= 8 && (
              <div className="waking-banner" role="status">
                <span className="spinner" />
                <div>
                  <strong>Server is processing or waking up…</strong>
                  <p>
                    {elapsedSeconds >= 15
                      ? "Free-tier hosting (like Render) can take up to 30-40 seconds to spin up from a cold sleep. Your request is active."
                      : "Connecting to the backend model service, please hold on…"}
                  </p>
                </div>
              </div>
            )}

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
                  <div className="footer-left-group">
                    <span className="char-counter">
                      {prompt.length.toLocaleString()} / {MAX_PROMPT_LENGTH.toLocaleString()} chars
                    </span>
                    <label className="provider-lock-label" title="Lock the same AI provider/model across all stages">
                      <input
                        type="checkbox"
                        checked={lockProvider}
                        onChange={(e) => setLockProvider(e.target.checked)}
                        disabled={isRunning}
                      />
                      <span>Lock provider</span>
                    </label>
                  </div>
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
                        <>
                          Generate &amp; Optimize →
                          {prompt.trim() && (
                            <span className="token-est-badge">
                              ~{estimateInitialTokens(prompt).toLocaleString()} tok
                            </span>
                          )}
                        </>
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
                  <div className="panel-header-actions">
                    {!isRunning && failedStage === "orig_gen" && (
                      <button
                        type="button"
                        className="retry-inline-button"
                        onClick={() => executePipeline({ startFrom: "orig_gen" })}
                        title="Retry generating original response"
                      >
                        ↻ Retry this stage
                      </button>
                    )}
                    <CopyButton text={originalResult?.response || ""} />
                  </div>
                </header>

                <div className="meta-strip">
                  <span className="meta-label">MODEL</span>
                  <span className="meta-value">
                    {originalResult ? originalResult.model : "Pending"}
                  </span>
                  {originalResult && (
                    <>
                      <span className={`mode-pill ${originalResult.mode}`}>
                        {originalResult.mode === "live" ? "Live" : "Demo"}
                      </span>
                      {originalResult.provider && (
                        <span className={`provider-badge ${originalResult.is_fallback ? "fallback" : ""}`}>
                          {originalResult.provider}
                          {originalResult.is_fallback ? " (fallback)" : ""}
                        </span>
                      )}
                    </>
                  )}
                </div>

                <div className="panel-body">
                  {originalResult ? (
                    <>
                      <MarkdownView content={originalResult.response} />
                      {baselineJudge && (
                        <div className="baseline-judge-strip" role="note">
                          <div className="baseline-judge-head">
                            <strong>
                              Baseline Score:{" "}
                              {baselineJudge.overall != null
                                ? `${baselineJudge.overall.toFixed(1)}/100`
                                : "Scored"}
                            </strong>
                            <span className={`scorer-pill ${baselineJudge.scorer_type === "judge" ? "judge" : "heuristic"}`}>
                              {baselineJudge.scorer_type === "judge" ? "AI Judge" : "Heuristic"}
                            </span>
                          </div>
                          {baselineJudge.verdict && <p>{baselineJudge.verdict}</p>}
                        </div>
                      )}
                    </>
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
                  <div className="panel-header-actions">
                    {!isRunning && failedStage === "optimize" && (
                      <button
                        type="button"
                        className="retry-inline-button"
                        onClick={() => executePipeline({ startFrom: "optimize" })}
                        title="Retry prompt optimization"
                      >
                        ↻ Retry this stage
                      </button>
                    )}
                    <CopyButton text={optimization?.optimized_prompt || ""} />
                  </div>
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
                  <div className="panel-header-actions">
                    {!isRunning && failedStage === "enh_gen" && (
                      <button
                        type="button"
                        className="retry-inline-button"
                        onClick={() => executePipeline({ startFrom: "enh_gen" })}
                        title="Retry generating enhanced response"
                      >
                        ↻ Retry this stage
                      </button>
                    )}
                    <CopyButton text={enhancedResult?.response || ""} />
                  </div>
                </header>

                <div className="meta-strip">
                  <span className="meta-label">MODEL</span>
                  <span className="meta-value">
                    {enhancedResult ? enhancedResult.model : "Pending"}
                  </span>
                  {enhancedResult && (
                    <>
                      <span className={`mode-pill ${enhancedResult.mode}`}>
                        {enhancedResult.mode === "live" ? "Live" : "Demo"}
                      </span>
                      {enhancedResult.provider && (
                        <span className={`provider-badge ${enhancedResult.is_fallback ? "fallback" : ""}`}>
                          {enhancedResult.provider}
                          {enhancedResult.is_fallback ? " (fallback)" : ""}
                        </span>
                      )}
                    </>
                  )}
                </div>

                <div className="panel-body">
                  {enhancedResult ? (
                    <MarkdownView content={enhancedResult.response} />
                  ) : optimization && activeStage !== "enh_gen" ? (
                    <div className="on-demand-panel-cta">
                      <p>
                        Prompt rewrite is ready. Generate the improved answer and run a fair side-by-side AI Judge comparison only when you need it.
                      </p>
                      <button
                        type="button"
                        className="primary-button"
                        onClick={handleGenerateImproved}
                        disabled={isRunning}
                      >
                        Generate improved answer →
                        <span className="token-est-badge">
                          ~{estimateImprovedTokens(optimization.optimized_prompt).toLocaleString()} tok
                        </span>
                      </button>
                    </div>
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
                {originalResult?.model && enhancedResult?.model && originalResult.model !== enhancedResult.model && (
                  <div className="model-mismatch-warning" role="alert">
                    <span aria-hidden="true">⚠️</span>
                    <div>
                      <strong>Different Models Used for Comparison</strong>
                      <p>
                        Original response used <code>{originalResult.model}</code> ({originalResult.provider}) while enhanced response used <code>{enhancedResult.model}</code> ({enhancedResult.provider}). Comparisons across different models may reflect model capability rather than prompt engineering improvements.
                      </p>
                    </div>
                  </div>
                )}
                <div className="comparison-header">
                  <div>
                    <p className="eyebrow">
                      05 / BEFORE VS. AFTER METRICS COMPARISON{" "}
                      <span className={`scorer-pill ${comparison.scorer_type === "judge" ? "judge" : "heuristic"}`}>
                        {comparison.scorer_type === "judge" ? "AI Judge" : "Heuristic Fallback"}
                      </span>
                    </p>
                    <h2>Response Quality Evaluation</h2>
                    {comparison.verdict && (
                      <p className="judge-verdict-line">
                        <strong>Judge Verdict:</strong> {comparison.verdict}
                      </p>
                    )}
                  </div>
                  <p className="heuristic-note">
                    {comparison.disclaimer ||
                      "Both responses are scored against the same original prompt. Scores are model opinions / heuristics, not guarantees of factual accuracy."}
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
