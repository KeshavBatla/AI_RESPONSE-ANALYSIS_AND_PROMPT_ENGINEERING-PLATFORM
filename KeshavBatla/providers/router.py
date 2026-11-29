"""Provider router with fallback, circuit breaker, and retry logic."""

from __future__ import annotations

import logging
import os
import time
from typing import Any, Optional
from pydantic import BaseModel

from KeshavBatla.providers.base import LLMProvider, ProviderError, ProviderResult
from KeshavBatla.providers.gemini_provider import GeminiProvider
from KeshavBatla.providers.groq_provider import GroqProvider

logger = logging.getLogger(__name__)


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, reset_timeout_seconds: float = 60.0) -> None:
        self.failure_threshold = failure_threshold
        self.reset_timeout_seconds = reset_timeout_seconds
        self.failure_count = 0
        self.last_failure_time = 0.0

    def is_open(self) -> bool:
        if self.failure_count >= self.failure_threshold:
            if time.monotonic() - self.last_failure_time < self.reset_timeout_seconds:
                return True
            # Timeout elapsed, allow half-open trial
            self.failure_count = 0
        return False

    def record_success(self) -> None:
        self.failure_count = 0

    def record_failure(self) -> None:
        self.failure_count += 1
        self.last_failure_time = time.monotonic()


class ProviderRouter:
    def __init__(
        self,
        providers: Optional[dict[str, LLMProvider]] = None,
        provider_order: Optional[list[str]] = None,
    ) -> None:
        self.providers: dict[str, LLMProvider] = providers or {
            "gemini": GeminiProvider(),
            "groq": GroqProvider(),
        }
        if provider_order:
            self.provider_order = provider_order
        else:
            raw_order = os.getenv("PROVIDER_ORDER", "gemini,groq")
            self.provider_order = [p.strip().lower() for p in raw_order.split(",") if p.strip()]

        self.circuit_breakers: dict[str, CircuitBreaker] = {
            name: CircuitBreaker() for name in self.providers
        }

    def get_provider(self, name: str) -> Optional[LLMProvider]:
        return self.providers.get(name)

    async def execute(
        self,
        call_type: str,
        prompt: str,
        *,
        system_instruction: Optional[str] = None,
        response_schema: Optional[type[BaseModel]] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        locked_provider: Optional[str] = None,
        model_override: Optional[str] = None,
    ) -> ProviderResult:
        """Route call across providers based on order, circuit breaker, and retryability."""
        targets = [locked_provider] if locked_provider and locked_provider in self.providers else self.provider_order

        errors: list[tuple[str, Exception]] = []

        for p_name in targets:
            provider = self.providers.get(p_name)
            if not provider:
                continue

            if not provider.is_configured():
                logger.debug("Provider %s is not configured, skipping", p_name)
                continue

            cb = self.circuit_breakers.setdefault(p_name, CircuitBreaker())
            if cb.is_open():
                logger.warning("Circuit breaker OPEN for provider %s, skipping", p_name)
                continue

            # Attempt at most 1 quick retry for retryable errors before failing over
            for attempt in range(2):
                try:
                    if call_type == "json":
                        res = await provider.generate_json(
                            prompt,
                            response_schema=response_schema,
                            system_instruction=system_instruction,
                            max_tokens=max_tokens,
                            temperature=temperature,
                            model_override=model_override,
                        )
                    else:
                        res = await provider.generate_text(
                            prompt,
                            system_instruction=system_instruction,
                            max_tokens=max_tokens,
                            temperature=temperature,
                            model_override=model_override,
                        )
                    cb.record_success()
                    return res
                except ProviderError as exc:
                    logger.warning(
                        "Provider %s attempt %d failed: code=%s retryable=%s msg=%s",
                        p_name,
                        attempt,
                        exc.code,
                        exc.retryable,
                        str(exc),
                    )
                    if exc.retryable and attempt == 0:
                        continue  # 1 quick retry
                    cb.record_failure()
                    errors.append((p_name, exc))
                    break  # Fail over to next provider
                except Exception as exc:
                    logger.warning("Unexpected error in provider %s: %s", p_name, exc)
                    cb.record_failure()
                    errors.append((p_name, exc))
                    break

        # If locked or all targets failed
        if errors:
            last_prov, last_err = errors[-1]
            if isinstance(last_err, ProviderError):
                raise last_err
            raise ProviderError(
                str(last_err),
                code="ALL_PROVIDERS_FAILED",
                status_code=502,
                user_detail=f"All configured providers failed. Last error from {last_prov}: {last_err}",
                retryable=True,
                provider=last_prov,
            )

        raise ProviderError(
            "No LLM provider available",
            code="NO_PROVIDERS_AVAILABLE",
            status_code=503,
            user_detail="No AI providers are configured or available. Please check API keys (GEMINI_API_KEY, GROQ_API_KEY).",
            retryable=False,
            provider="router",
        )
