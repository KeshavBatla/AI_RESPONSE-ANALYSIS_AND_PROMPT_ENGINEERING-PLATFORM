"""Groq LLM provider implementation (OpenAI-compatible chat completion via httpx)."""

from __future__ import annotations

import json
import os
import time
from typing import Any, Optional
import httpx
from pydantic import BaseModel

from KeshavBatla.providers.base import LLMProvider, ProviderError, ProviderResult

DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"


class GroqProvider(LLMProvider):
    provider_name: str = "groq"

    def __init__(self, api_key: Optional[str] = None, default_model: Optional[str] = None) -> None:
        self.api_key = api_key or os.getenv("GROQ_API_KEY", "").strip()
        self.default_model = (
            default_model or os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL
        )
        self.base_url = "https://api.groq.com/openai/v1/chat/completions"

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _map_http_error(self, status_code: int, error_body: dict[str, Any]) -> ProviderError:
        msg = error_body.get("error", {}).get("message", "Groq API error")
        if status_code == 429:
            return ProviderError(
                f"Groq:429 {msg}",
                code="RATE_LIMIT_EXCEEDED",
                status_code=429,
                user_detail="Groq rate limit or quota exceeded.",
                retryable=True,
                provider=self.provider_name,
            )
        if status_code in (401, 403):
            return ProviderError(
                f"Groq:{status_code} {msg}",
                code="AUTHENTICATION_FAILED",
                status_code=502,
                user_detail="Groq authentication failed. Check GROQ_API_KEY.",
                retryable=False,
                provider=self.provider_name,
            )
        if status_code == 503 or status_code >= 500:
            return ProviderError(
                f"Groq:{status_code} {msg}",
                code="SERVICE_UNAVAILABLE",
                status_code=503,
                user_detail="Groq service is temporarily unavailable.",
                retryable=True,
                provider=self.provider_name,
            )
        return ProviderError(
            f"Groq:{status_code} {msg}",
            code="PROVIDER_ERROR",
            status_code=502,
            user_detail=f"Groq returned error: {msg}",
            retryable=False,
            provider=self.provider_name,
        )

    async def _request_chat(
        self,
        messages: list[dict[str, str]],
        *,
        model: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        json_mode: bool = False,
    ) -> ProviderResult:
        if not self.api_key:
            raise ProviderError(
                "Missing Groq API key",
                code="MISSING_CREDENTIALS",
                status_code=503,
                user_detail="GROQ_API_KEY is not configured.",
                retryable=False,
                provider=self.provider_name,
            )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens:
            payload["max_tokens"] = max_tokens
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        start_time = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                res = await client.post(self.base_url, headers=headers, json=payload)
        except (httpx.TimeoutException, TimeoutError):
            raise ProviderError(
                "GroqTimeout",
                code="TIMEOUT",
                status_code=504,
                user_detail="Groq request timed out.",
                retryable=True,
                provider=self.provider_name,
            ) from None
        except Exception as exc:
            raise ProviderError(
                str(exc),
                code="UNEXPECTED_ERROR",
                status_code=502,
                user_detail=f"Error connecting to Groq: {exc}",
                retryable=False,
                provider=self.provider_name,
            ) from None

        latency_ms = int((time.monotonic() - start_time) * 1000)

        if res.status_code != 200:
            try:
                err_json = res.json()
            except Exception:
                err_json = {"error": {"message": res.text}}
            raise self._map_http_error(res.status_code, err_json)

        data = res.json()
        choices = data.get("choices", [])
        if not choices:
            raise ProviderError(
                "Empty Groq choices",
                code="EMPTY_RESPONSE",
                status_code=502,
                user_detail="Groq returned no choices.",
                retryable=True,
                provider=self.provider_name,
            )

        text = choices[0].get("message", {}).get("content", "") or ""
        if not text.strip():
            raise ProviderError(
                "Empty Groq response text",
                code="EMPTY_RESPONSE",
                status_code=502,
                user_detail="Groq returned empty text.",
                retryable=True,
                provider=self.provider_name,
            )

        usage = data.get("usage", {})
        in_tokens = usage.get("prompt_tokens", 0) or 0
        out_tokens = usage.get("completion_tokens", 0) or 0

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
        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        return await self._request_chat(
            messages,
            model=model_override or self.default_model,
            max_tokens=max_tokens,
            temperature=temperature,
            json_mode=False,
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
        sys = system_instruction or "You are a helpful assistant."
        if response_schema is not None:
            schema_json = json.dumps(response_schema.model_json_schema())
            sys += f"\nYou MUST respond strictly with valid JSON conforming to this schema:\n{schema_json}"

        messages = [
            {"role": "system", "content": sys},
            {"role": "user", "content": prompt},
        ]

        return await self._request_chat(
            messages,
            model=model_override or self.default_model,
            max_tokens=max_tokens,
            temperature=temperature,
            json_mode=True,
        )
