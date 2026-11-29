import json
import pytest
from KeshavBatla.providers.base import LLMProvider, ProviderError, ProviderResult
from KeshavBatla.providers.router import CircuitBreaker, ProviderRouter


class DummyProvider(LLMProvider):
    def __init__(self, name: str, fail_count: int = 0, retryable: bool = False, configured: bool = True):
        self.provider_name = name
        self.fail_count = fail_count
        self.retryable = retryable
        self._configured = configured
        self.calls = 0

    def is_configured(self) -> bool:
        return self._configured

    async def generate_text(self, prompt: str, **kwargs) -> ProviderResult:
        self.calls += 1
        if self.fail_count > 0:
            self.fail_count -= 1
            raise ProviderError(
                f"{self.provider_name} failed",
                code="SERVICE_UNAVAILABLE" if self.retryable else "FAIL",
                status_code=503 if self.retryable else 500,
                retryable=self.retryable,
                provider=self.provider_name,
            )
        return ProviderResult(
            text=f"Response from {self.provider_name}",
            model=f"{self.provider_name}-model",
            provider=self.provider_name,
            input_tokens=10,
            output_tokens=20,
            latency_ms=50,
        )

    async def generate_json(self, prompt: str, **kwargs) -> ProviderResult:
        res = await self.generate_text(prompt, **kwargs)
        res.text = json.dumps({"optimized_prompt": res.text, "improvements": ["dummy"]})
        return res


@pytest.mark.anyio
async def test_router_successful_primary():
    p1 = DummyProvider("gemini")
    p2 = DummyProvider("groq")
    router = ProviderRouter(providers={"gemini": p1, "groq": p2}, provider_order=["gemini", "groq"])

    res = await router.execute("text", "hello")
    assert res.provider == "gemini"
    assert res.text == "Response from gemini"
    assert p1.calls == 1
    assert p2.calls == 0


@pytest.mark.anyio
async def test_router_failover_to_fallback():
    # p1 fails non-retryable (or after retries), router fails over to p2
    p1 = DummyProvider("gemini", fail_count=5, retryable=False)
    p2 = DummyProvider("groq")
    router = ProviderRouter(providers={"gemini": p1, "groq": p2}, provider_order=["gemini", "groq"])

    res = await router.execute("text", "hello")
    assert res.provider == "groq"
    assert res.text == "Response from groq"
    assert p1.calls == 1
    assert p2.calls == 1


@pytest.mark.anyio
async def test_router_retryable_recovers():
    # p1 fails once retryably, then succeeds on its quick retry
    p1 = DummyProvider("gemini", fail_count=1, retryable=True)
    p2 = DummyProvider("groq")
    router = ProviderRouter(providers={"gemini": p1, "groq": p2}, provider_order=["gemini", "groq"])

    res = await router.execute("text", "hello")
    assert res.provider == "gemini"
    assert p1.calls == 2
    assert p2.calls == 0


@pytest.mark.anyio
async def test_router_circuit_breaker():
    p1 = DummyProvider("gemini", fail_count=10, retryable=False)
    p2 = DummyProvider("groq")
    router = ProviderRouter(providers={"gemini": p1, "groq": p2}, provider_order=["gemini", "groq"])
    cb = router.circuit_breakers["gemini"]
    cb.failure_threshold = 2

    # Call 1 -> p1 fails
    await router.execute("text", "call 1")
    assert cb.failure_count == 1
    assert not cb.is_open()

    # Call 2 -> p1 fails, threshold reached
    await router.execute("text", "call 2")
    assert cb.failure_count == 2
    assert cb.is_open()

    # Call 3 -> p1 skipped entirely by circuit breaker!
    p1_calls_before = p1.calls
    await router.execute("text", "call 3")
    assert p1.calls == p1_calls_before


@pytest.mark.anyio
async def test_router_locked_provider():
    p1 = DummyProvider("gemini")
    p2 = DummyProvider("groq")
    router = ProviderRouter(providers={"gemini": p1, "groq": p2}, provider_order=["gemini", "groq"])

    res = await router.execute("text", "hello", locked_provider="groq")
    assert res.provider == "groq"
    assert p1.calls == 0
    assert p2.calls == 1


@pytest.mark.anyio
async def test_router_missing_credentials():
    p1 = DummyProvider("gemini", configured=False)
    p2 = DummyProvider("groq", configured=False)
    router = ProviderRouter(providers={"gemini": p1, "groq": p2}, provider_order=["gemini", "groq"])

    with pytest.raises(ProviderError) as exc_info:
        await router.execute("text", "hello")
    assert exc_info.value.code == "NO_PROVIDERS_AVAILABLE"
