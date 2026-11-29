"""Base class and common models for LLM providers."""

from __future__ import annotations

import abc
import time
from typing import Any, Optional
from pydantic import BaseModel, Field


class ProviderResult(BaseModel):
    text: str
    model: str
    provider: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    raw_json: Optional[dict[str, Any]] = None


class ProviderError(Exception):
    def __init__(
        self,
        message: str,
        *,
        code: str = "PROVIDER_ERROR",
        status_code: int = 502,
        user_detail: str = "The AI provider encountered an error. Please try again.",
        retryable: bool = False,
        provider: str = "unknown",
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


class LLMProvider(abc.ABC):
    provider_name: str = "base"

    @abc.abstractmethod
    def is_configured(self) -> bool:
        """Return True if credentials and configuration are present."""
        pass

    @abc.abstractmethod
    async def generate_text(
        self,
        prompt: str,
        *,
        system_instruction: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        model_override: Optional[str] = None,
    ) -> ProviderResult:
        """Generate text from a prompt."""
        pass

    @abc.abstractmethod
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
        """Generate structured JSON conforming to a Pydantic schema or JSON format."""
        pass
