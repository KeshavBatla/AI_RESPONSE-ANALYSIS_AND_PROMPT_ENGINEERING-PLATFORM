"""FastAPI backend for ResponseLens (AI Response Analysis & Prompt Engineering Platform)."""

from __future__ import annotations

import asyncio
import logging
import os
import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, Field

from Gurshant.database_analysis import (
    analyze_response,
    compare_responses,
    get_evaluation_session,
    init_db,
    list_evaluation_sessions,
    save_evaluation_session,
)
from KeshavBatla.prompt_optimizer import (
    OPTIMIZER_SYSTEM_INSTRUCTION,
    OptimizedPromptSchema,
    build_optimizer_user_message,
    optimize_prompt_demo,
    parse_optimizer_output,
)
from KeshavBatla.judge import judge_compare_responses, judge_single_response
from KeshavBatla.providers import ProviderError, ProviderResult, ProviderRouter

ROOT_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(ROOT_ENV_FILE)

logger = logging.getLogger(__name__)

router = ProviderRouter()

DEFAULT_MODEL = "gemini-3.1-flash-lite"
MAX_PROMPT_LENGTH = 12_000
MAX_RESPONSE_LENGTH = 50_000
DEFAULT_TIMEOUT_MS = 30_000
DEFAULT_MAX_OUTPUT_TOKENS = 2048
OPTIMIZER_MAX_OUTPUT_TOKENS = 1024


def configured_origins() -> list[str]:
    configured = os.getenv(
        "FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    )
    return [origin.strip() for origin in configured.split(",") if origin.strip()]


def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _int_env(name: str, default: int, minimum: int = 1) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return max(minimum, int(raw.strip()))
    except ValueError:
        return default


# Simple in-memory per-IP rate limiter for paid LLM endpoints
_rate_limit_buckets: dict[str, deque[float]] = defaultdict(deque)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For", "").strip()
    if forwarded:
        first_ip = forwarded.split(",")[0].strip()
        if first_ip:
            return first_ip
    return request.client.host if request.client else "unknown"


def _check_rate_limit(request: Request) -> None:
    limit = _int_env("RATE_LIMIT_PER_MINUTE", 30, minimum=0)
    if limit <= 0:
        return
    client_host = _client_ip(request)
    now = time.monotonic()
    window_start = now - 60.0
    bucket = _rate_limit_buckets[client_host]
    while bucket and bucket[0] < window_start:
        bucket.popleft()
    if len(bucket) >= limit:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please wait a minute before sending more requests.",
        )
    bucket.append(now)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="ResponseLens — AI Response Analysis & Prompt Engineering Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=configured_origins(),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-History-Token"],
)


# ---------------------------------------------------------------------------
# Pydantic request & response schemas
# ---------------------------------------------------------------------------


class GenerateRequest(BaseModel):
    prompt: str = Field(max_length=MAX_PROMPT_LENGTH)
    locked_provider: Optional[str] = None


class GenerateResponse(BaseModel):
    response: str
    model: str
    mode: Literal["live", "demo"]
    provider: str = "gemini"
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    is_fallback: bool = False


class OptimizeRequest(BaseModel):
    prompt: str = Field(max_length=MAX_PROMPT_LENGTH)
    locked_provider: Optional[str] = None


class OptimizeResponse(BaseModel):
    optimized_prompt: str
    improvements: list[str]
    model: str
    mode: Literal["live", "demo"]
    provider: str = "gemini"
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    is_fallback: bool = False


class AnalyzeRequest(BaseModel):
    prompt: str = Field(max_length=MAX_PROMPT_LENGTH)
    response: str = Field(max_length=MAX_RESPONSE_LENGTH)
    locked_provider: Optional[str] = None


class AnalysisResponse(BaseModel):
    relevance: int = Field(ge=0, le=100)
    clarity: int = Field(ge=0, le=100)
    conciseness: int = Field(ge=0, le=100)
    completeness: int = Field(ge=0, le=100)
    structure: int = Field(ge=0, le=100)
    explanations: list[str] = Field(min_length=1)


class JudgeAnalysisResponse(AnalysisResponse):
    reasons: Optional[dict[str, str]] = None
    overall: Optional[float] = None
    scorer_type: Optional[str] = None
    verdict: Optional[str] = None
    judge_provider: Optional[str] = None
    judge_model: Optional[str] = None
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    disclaimer: Optional[str] = None


class MetricDeltas(BaseModel):
    relevance: int
    clarity: int
    conciseness: int
    completeness: int
    structure: int


class CompareRequest(BaseModel):
    original_prompt: str = Field(max_length=MAX_PROMPT_LENGTH)
    original_response: str = Field(max_length=MAX_RESPONSE_LENGTH)
    enhanced_response: str = Field(max_length=MAX_RESPONSE_LENGTH)
    enhanced_prompt: Optional[str] = Field(default=None, max_length=MAX_PROMPT_LENGTH * 2)
    prompt_improvements: list[str] = Field(default_factory=list, max_length=10)
    model: Optional[str] = Field(default=None, max_length=120)
    mode: Literal["live", "demo"] = "live"
    save_history: bool = True
    use_judge: bool = False
    locked_provider: Optional[str] = None


class CompareResponse(BaseModel):
    original_scores: JudgeAnalysisResponse
    enhanced_scores: JudgeAnalysisResponse
    original_overall: float
    enhanced_overall: float
    metric_deltas: MetricDeltas
    overall_delta: float
    comparison_summary: list[str]
    weighting: str
    is_heuristic: bool
    scorer_type: str = "heuristic"
    verdict: Optional[str] = None
    judge_provider: Optional[str] = None
    judge_model: Optional[str] = None
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    disclaimer: str
    session_id: Optional[int] = None


class HistorySessionResponse(BaseModel):
    id: int
    original_prompt: str
    original_response: str
    enhanced_prompt: str
    enhanced_response: str
    prompt_improvements: list[str]
    original_scores: AnalysisResponse
    enhanced_scores: AnalysisResponse
    original_overall: float
    enhanced_overall: float
    overall_delta: float
    model: str
    mode: str
    scorer_type: str = "heuristic"
    verdict: Optional[str] = None
    created_at: str


class HistoryListResponse(BaseModel):
    items: list[HistorySessionResponse]
    count: int


# ---------------------------------------------------------------------------
# Provider error handling & Gemini SDK wrapper
# ---------------------------------------------------------------------------


class AIProviderError(Exception):
    def __init__(
        self,
        message: str = "Provider request failed",
        *,
        code: str = "PROVIDER_ERROR",
        status_code: int = 502,
        user_detail: str = "The AI provider could not complete the request. Please try again.",
        retryable: bool = False,
        provider: str = "gemini",
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code
        self.user_detail = user_detail
        self.retryable = retryable
        self.provider = provider

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.user_detail,
            "retryable": self.retryable,
            "provider": self.provider,
        }


def _map_api_error(exc: genai_errors.APIError) -> AIProviderError:
    code = getattr(exc, "code", None)
    if code == 429:
        return AIProviderError(
            "APIError:429",
            code="RATE_LIMIT_EXCEEDED",
            status_code=429,
            user_detail="Gemini API quota or rate limit exceeded. Please wait and try again.",
            retryable=True,
            provider="gemini",
        )
    if code in (401, 403):
        return AIProviderError(
            f"APIError:{code}",
            code="AUTHENTICATION_FAILED",
            status_code=502,
            user_detail="Gemini API authentication failed. Please check the backend API key configuration.",
            retryable=False,
            provider="gemini",
        )
    if code in (400, 404):
        return AIProviderError(
            f"APIError:{code}",
            code="INVALID_MODEL_OR_PROMPT",
            status_code=502,
            user_detail="The configured Gemini model could not process this request.",
            retryable=False,
            provider="gemini",
        )
    if code == 503:
        return AIProviderError(
            "APIError:503",
            code="SERVICE_UNAVAILABLE",
            status_code=503,
            user_detail="The Gemini service is temporarily busy. Please try again in a moment.",
            retryable=True,
            provider="gemini",
        )
    return AIProviderError(
        f"APIError:{code}",
        code="PROVIDER_ERROR",
        status_code=502,
        user_detail="The AI provider returned an error. Please try again.",
        retryable=False,
        provider="gemini",
    )


def _is_timeout_error(exc: Exception) -> bool:
    name = type(exc).__name__.lower()
    return isinstance(exc, TimeoutError) or "timeout" in name


def _resolve_model() -> str:
    return os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def _resolve_credentials() -> tuple[str, bool]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    demo_mode = _env_flag("DEMO_MODE", default=False)
    return api_key, demo_mode


async def call_ai_provider(
    prompt: str,
    model: str,
    api_key: str,
    *,
    system_instruction: Optional[str] = None,
    response_schema: Optional[type[BaseModel]] = None,
    max_output_tokens: Optional[int] = None,
) -> str:
    try:
        return await asyncio.to_thread(
            _generate_gemini_text,
            prompt,
            model,
            api_key,
            system_instruction=system_instruction,
            response_schema=response_schema,
            max_output_tokens=max_output_tokens,
        )
    except AIProviderError:
        raise
    except Exception as exc:
        raise AIProviderError(type(exc).__name__) from exc


def _generate_gemini_text(
    prompt: str,
    model: str,
    api_key: str,
    *,
    system_instruction: Optional[str] = None,
    response_schema: Optional[type[BaseModel]] = None,
    max_output_tokens: Optional[int] = None,
) -> str:
    # Cap single client timeout to a reasonable ceiling (default 25s) so worst-case retries stay bounded
    timeout_ms = min(_int_env("GEMINI_TIMEOUT_MS", 25_000, minimum=1_000), 30_000)
    token_budget = max_output_tokens or _int_env(
        "GEMINI_MAX_OUTPUT_TOKENS", DEFAULT_MAX_OUTPUT_TOKENS, minimum=64
    )

    config_kwargs: dict[str, Any] = {
        "max_output_tokens": token_budget,
    }
    if system_instruction:
        config_kwargs["system_instruction"] = system_instruction
    if response_schema is not None:
        config_kwargs["response_mime_type"] = "application/json"
        config_kwargs["response_schema"] = response_schema

    start_time = time.monotonic()
    max_overall_budget_s = 40.0  # Hard overall request timeout budget

    try:
        with genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=timeout_ms),
        ) as client:
            # 2 retries (total 3 attempts) bounded by total elapsed budget and jittered backoff
            for attempt in range(3):
                elapsed = time.monotonic() - start_time
                if elapsed >= max_overall_budget_s:
                    raise TimeoutError("Total provider request time budget exceeded")
                try:
                    response = client.models.generate_content(
                        model=model,
                        contents=prompt,
                        config=types.GenerateContentConfig(**config_kwargs),
                    )
                    break
                except genai_errors.APIError as exc:
                    if getattr(exc, "code", None) == 503 and attempt < 2:
                        # Exponential backoff with jitter: 1.0s - 2.5s
                        jitter = secrets.randbelow(500) / 1000.0
                        backoff = (1.2 * (2**attempt)) + jitter
                        if (time.monotonic() - start_time) + backoff >= max_overall_budget_s:
                            raise
                        time.sleep(backoff)
                        continue
                    raise
    except genai_errors.APIError as exc:
        raise _map_api_error(exc) from None
    except Exception as exc:
        if _is_timeout_error(exc):
            raise AIProviderError(
                type(exc).__name__,
                code="TIMEOUT",
                status_code=504,
                user_detail="The AI provider timed out before completing the request. Please try again.",
                retryable=True,
                provider="gemini",
            ) from None
        raise AIProviderError(
            type(exc).__name__,
            code="UNEXPECTED_ERROR",
            status_code=502,
            user_detail="The AI provider encountered an unexpected error. Please try again.",
            retryable=False,
            provider="gemini",
        ) from None

    text = getattr(response, "text", None)
    if not isinstance(text, str) or not text.strip():
        raise AIProviderError(
            "EmptyModelResponse",
            code="EMPTY_RESPONSE",
            status_code=502,
            user_detail="The AI provider returned an empty response. Please try again.",
            retryable=True,
            provider="gemini",
        )
    return text.strip()


def demo_response(prompt: str) -> str:
    excerpt = " ".join(prompt.split())[:240]
    return (
        "DEMO MODE — this deterministic sample was not generated by an AI model.\n\n"
        f"Prompt received: {excerpt}\n\n"
        "- Covers the requested topic with clear, accessible phrasing.\n"
        "- Organizes key ideas into structured points.\n"
        "- Follows explicit format and audience instructions."
    )


def _has_valid_history_token(request: Request) -> bool:
    expected = os.getenv("HISTORY_ACCESS_TOKEN", "").strip()
    provided = request.headers.get("X-History-Token", "").strip()
    if not expected or not provided:
        return False
    return secrets.compare_digest(provided, expected)


def _history_is_accessible(request: Request) -> bool:
    if not _env_flag("ENABLE_HISTORY", default=True):
        return False
    if _env_flag("PUBLIC_DEPLOYMENT", default=False):
        return _has_valid_history_token(request)
    return True


def _history_persistence_allowed(request: Request) -> bool:
    if not _env_flag("ENABLE_HISTORY", default=True):
        return False
    if _env_flag("PUBLIC_DEPLOYMENT", default=False):
        # Disable persistent public-session storage by default unless explicitly
        # enabled AND authorized with HISTORY_ACCESS_TOKEN.
        return _env_flag("ALLOW_PUBLIC_PERSISTENCE", default=False) and _has_valid_history_token(
            request
        )
    return True


# ---------------------------------------------------------------------------
# API routes
# ---------------------------------------------------------------------------


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/generate", response_model=GenerateResponse)
async def generate(req: GenerateRequest, request: Request) -> GenerateResponse:
    prompt = req.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")

    _check_rate_limit(request)
    _, demo_mode = _resolve_credentials()

    try:
        res = await router.execute(
            call_type="text",
            prompt=prompt,
            locked_provider=req.locked_provider,
        )
        # Determine if this was a fallback response
        is_fb = (
            req.locked_provider is None
            and len(router.provider_order) > 0
            and res.provider != router.provider_order[0]
        )
        return GenerateResponse(
            response=res.text,
            model=res.model,
            mode="live",
            provider=res.provider,
            input_tokens=res.input_tokens,
            output_tokens=res.output_tokens,
            latency_ms=res.latency_ms,
            is_fallback=is_fb,
        )
    except ProviderError as exc:
        if demo_mode:
            return GenerateResponse(
                response=demo_response(prompt),
                model="deterministic-demo",
                mode="demo",
                provider="demo",
            )
        logger.warning(
            "Generation failed across providers: code=%s status=%s reason=%s",
            exc.code,
            exc.status_code,
            str(exc),
        )
        raise HTTPException(status_code=exc.status_code, detail=exc.to_dict()) from None


@app.post("/api/optimize", response_model=OptimizeResponse)
async def optimize(req: OptimizeRequest, request: Request) -> OptimizeResponse:
    prompt = req.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")

    _check_rate_limit(request)
    _, demo_mode = _resolve_credentials()

    user_message = build_optimizer_user_message(prompt)
    try:
        res = await router.execute(
            call_type="json",
            prompt=user_message,
            system_instruction=OPTIMIZER_SYSTEM_INSTRUCTION,
            response_schema=OptimizedPromptSchema,
            max_tokens=_int_env(
                "OPTIMIZER_MAX_OUTPUT_TOKENS",
                OPTIMIZER_MAX_OUTPUT_TOKENS,
                minimum=128,
            ),
            locked_provider=req.locked_provider,
        )
        result = parse_optimizer_output(res.text, prompt)
        is_fb = (
            req.locked_provider is None
            and len(router.provider_order) > 0
            and res.provider != router.provider_order[0]
        )
        return OptimizeResponse(
            optimized_prompt=result.optimized_prompt,
            improvements=result.improvements,
            model=res.model,
            mode="live",
            provider=res.provider,
            input_tokens=res.input_tokens,
            output_tokens=res.output_tokens,
            latency_ms=res.latency_ms,
            is_fallback=is_fb,
        )
    except ProviderError as exc:
        if demo_mode:
            demo_opt = optimize_prompt_demo(prompt)
            return OptimizeResponse(
                optimized_prompt=demo_opt.optimized_prompt,
                improvements=demo_opt.improvements,
                model="deterministic-demo",
                mode="demo",
                provider="demo",
            )
        logger.warning(
            "Optimization failed across providers: code=%s status=%s reason=%s",
            exc.code,
            exc.status_code,
            str(exc),
        )
        raise HTTPException(status_code=exc.status_code, detail=exc.to_dict()) from None
    except ValueError as exc:
        logger.warning("Prompt optimizer output parsing failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=502,
            detail="The prompt optimizer returned an invalid output. Please try again.",
        ) from None


@app.post("/api/analyze", response_model=AnalysisResponse)
async def analyze(req: AnalyzeRequest) -> AnalysisResponse:
    if not req.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")
    if not req.response.strip():
        raise HTTPException(status_code=400, detail="Response cannot be empty")

    return AnalysisResponse(**analyze_response(req.prompt, req.response))


@app.post("/api/judge", response_model=JudgeAnalysisResponse)
async def judge_single(req: AnalyzeRequest, request: Request) -> JudgeAnalysisResponse:
    if not req.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")
    if not req.response.strip():
        raise HTTPException(status_code=400, detail="Response cannot be empty")

    _check_rate_limit(request)
    _, demo_mode = _resolve_credentials()
    scored = await judge_single_response(
        router,
        req.prompt.strip(),
        req.response.strip(),
        locked_provider=req.locked_provider,
        demo_mode=demo_mode,
    )
    return JudgeAnalysisResponse(**scored)


@app.post("/api/compare", response_model=CompareResponse)
async def compare(req: CompareRequest, request: Request) -> CompareResponse:
    if not req.original_prompt.strip():
        raise HTTPException(status_code=400, detail="Original prompt cannot be empty")
    if not req.original_response.strip():
        raise HTTPException(status_code=400, detail="Original response cannot be empty")
    if not req.enhanced_response.strip():
        raise HTTPException(status_code=400, detail="Enhanced response cannot be empty")

    _, demo_mode = _resolve_credentials()
    if req.use_judge:
        comparison = await judge_compare_responses(
            router,
            req.original_prompt.strip(),
            req.original_response.strip(),
            req.enhanced_response.strip(),
            locked_provider=req.locked_provider,
            demo_mode=demo_mode or req.mode == "demo",
        )
    else:
        comparison = compare_responses(
            original_prompt=req.original_prompt.strip(),
            original_response=req.original_response.strip(),
            enhanced_response=req.enhanced_response.strip(),
        )
        comparison["scorer_type"] = "heuristic"

    session_id: Optional[int] = None
    if (
        req.save_history
        and req.enhanced_prompt
        and req.enhanced_prompt.strip()
        and _history_persistence_allowed(request)
    ):
        try:
            saved = save_evaluation_session(
                original_prompt=req.original_prompt.strip(),
                original_response=req.original_response.strip(),
                enhanced_prompt=req.enhanced_prompt.strip(),
                enhanced_response=req.enhanced_response.strip(),
                prompt_improvements=[
                    item.strip() for item in req.prompt_improvements if item.strip()
                ],
                comparison=comparison,
                model=(req.model or _resolve_model()).strip(),
                mode=req.mode,
            )
            session_id = saved["id"]
        except Exception as exc:
            logger.warning("Failed to persist evaluation session: %s", type(exc).__name__)

    return CompareResponse(
        original_scores=JudgeAnalysisResponse(**comparison["original_scores"]),
        enhanced_scores=JudgeAnalysisResponse(**comparison["enhanced_scores"]),
        original_overall=comparison["original_overall"],
        enhanced_overall=comparison["enhanced_overall"],
        metric_deltas=MetricDeltas(**comparison["metric_deltas"]),
        overall_delta=comparison["overall_delta"],
        comparison_summary=comparison["comparison_summary"],
        weighting=comparison["weighting"],
        is_heuristic=comparison["is_heuristic"],
        scorer_type=comparison.get("scorer_type", "heuristic"),
        verdict=comparison.get("verdict"),
        judge_provider=comparison.get("judge_provider"),
        judge_model=comparison.get("judge_model"),
        input_tokens=comparison.get("input_tokens", 0),
        output_tokens=comparison.get("output_tokens", 0),
        latency_ms=comparison.get("latency_ms", 0),
        disclaimer=comparison["disclaimer"],
        session_id=session_id,
    )


@app.get("/api/history", response_model=HistoryListResponse)
def get_history(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100),
) -> HistoryListResponse:
    if not _history_is_accessible(request):
        raise HTTPException(
            status_code=403,
            detail="Evaluation history is not publicly accessible in this deployment.",
        )
    items = list_evaluation_sessions(limit=limit)
    return HistoryListResponse(
        items=[HistorySessionResponse(**item) for item in items],
        count=len(items),
    )


@app.get("/api/history/{session_id}", response_model=HistorySessionResponse)
def get_history_item(session_id: int, request: Request) -> HistorySessionResponse:
    if not _history_is_accessible(request):
        raise HTTPException(
            status_code=403,
            detail="Evaluation history is not publicly accessible in this deployment.",
        )
    item = get_evaluation_session(session_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Evaluation session not found")
    return HistorySessionResponse(**item)
