"""Google Gemini LLM provider implementation."""

from __future__ import annotations

import asyncio
import os
import secrets
import time
from typing import Any, Optional
from pydantic import BaseModel
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from KeshavBatla.providers.base import LLMProvider, ProviderError, ProviderResult

DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"


class GeminiProvider(LLMProvider):
    provider_name: str = "gemini"

    def __init__(self, api_key: Optional[str] = None, default_model: Optional[str] = None) -> None:
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "").strip()
        self.default_model = (
            default_model or os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
        )

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _map_gemini_error(self, exc: genai_errors.APIError) -> ProviderError:
        code = getattr(exc, "code", None)
        if code == 429:
            return ProviderError(
                "Gemini:429",
                code="RATE_LIMIT_EXCEEDED",
                status_code=429,
                user_detail="Gemini API rate limit or quota exceeded.",
                retryable=True,
                provider=self.provider_name,
            )
        if code in (401, 403):
            return ProviderError(
                f"Gemini:{code}",
                code="AUTHENTICATION_FAILED",
                status_code=502,
                user_detail="Gemini authentication failed. Please verify your GEMINI_API_KEY.",
                retryable=False,
                provider=self.provider_name,
            )
        if code == 503:
            return ProviderError(
                "Gemini:503",
                code="SERVICE_UNAVAILABLE",
                status_code=503,
                user_detail="Gemini service is temporarily unavailable or overloaded.",
                retryable=True,
                provider=self.provider_name,
            )
        if code in (400, 404):
            return ProviderError(
                f"Gemini:{code}",
                code="INVALID_MODEL_OR_PROMPT",
                status_code=502,
                user_detail=f"The configured Gemini model could not process this request: {exc}",
                retryable=False,
                provider=self.provider_name,
            )
        return ProviderError(
            f"Gemini:{code}",
            code="PROVIDER_ERROR",
            status_code=502,
            user_detail=f"Gemini returned an error: {exc}",
            retryable=False,
            provider=self.provider_name,
        )

    def _execute_sync(
        self,
        prompt: str,
        *,
        model: str,
        system_instruction: Optional[str] = None,
        response_schema: Optional[type[BaseModel]] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
    ) -> ProviderResult:
        if not self.api_key:
            raise ProviderError(
                "Missing Gemini API key",
                code="MISSING_CREDENTIALS",
                status_code=503,
                user_detail="GEMINI_API_KEY is not configured.",
                retryable=False,
                provider=self.provider_name,
            )

        timeout_ms = 25_000
        config_kwargs: dict[str, Any] = {
            "temperature": temperature,
        }
        if max_tokens:
            config_kwargs["max_output_tokens"] = max_tokens
        if system_instruction:
            config_kwargs["system_instruction"] = system_instruction
        if response_schema is not None:
            config_kwargs["response_mime_type"] = "application/json"
            config_kwargs["response_schema"] = response_schema

        start_time = time.monotonic()
        try:
            with genai.Client(
                api_key=self.api_key,
                http_options=types.HttpOptions(timeout=timeout_ms),
            ) as client:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(**config_kwargs),
                )
        except genai_errors.APIError as exc:
            raise self._map_gemini_error(exc) from None
        except Exception as exc:
            name = type(exc).__name__.lower()
            if isinstance(exc, TimeoutError) or "timeout" in name:
                raise ProviderError(
                    "GeminiTimeout",
                    code="TIMEOUT",
                    status_code=504,
                    user_detail="Gemini request timed out.",
                    retryable=True,
                    provider=self.provider_name,
                ) from None
            raise ProviderError(
                str(exc),
                code="UNEXPECTED_ERROR",
                status_code=502,
                user_detail=f"Unexpected error calling Gemini: {exc}",
                retryable=False,
                provider=self.provider_name,
            ) from None

        latency_ms = int((time.monotonic() - start_time) * 1000)
        text = getattr(response, "text", "") or ""
        if not text.strip():
            raise ProviderError(
                "Empty Gemini Response",
                code="EMPTY_RESPONSE",
                status_code=502,
                user_detail="Gemini returned an empty text response.",
                retryable=True,
                provider=self.provider_name,
            )

        # Extract tokens from usage_metadata if present
        usage = getattr(response, "usage_metadata", None)
        in_tokens = getattr(usage, "prompt_token_count", 0) or 0
        out_tokens = getattr(usage, "candidates_token_count", 0) or 0

        return ProviderResult(
            text=text.strip(),
            model=model,
            provider=self.provider_name,
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            latency_ms=latency_ms,
        )

    async def generate_text(
        self,
        prompt: str,
        *,
        system_instruction: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        model_override: Optional[str] = None,
    ) -> ProviderResult:
        model = model_override or self.default_model
        return await asyncio.to_thread(
            self._execute_sync,
            prompt,
            model=model,
            system_instruction=system_instruction,
            max_tokens=max_tokens,
            temperature=temperature,
        )

    async def generate_json(
        self,
        prompt: str,
        *,
        response_schema: Optional[type[BaseModel]] = None,
        system_instruction: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.0,
        model_override: Optional[str] = None,
    ) -> ProviderResult:
        model = model_override or self.default_model
        return await asyncio.to_thread(
            self._execute_sync,
            prompt,
            model=model,
            system_instruction=system_instruction,
            response_schema=response_schema,
            max_tokens=max_tokens,
            temperature=temperature,
        )
