"""A transcript must not leave the machine when the caller asks for demo mode."""
import pytest

from app.core.config import settings
from app.services import generator, streaming

TRANSCRIPT = (
    "Doctor: What brings you in today?\n"
    "Patient: I have had a synthetic cough for three days with mild fever."
)

PROVIDERS = [
    ("openai_api_key", "_generate_openai", "stream_soap_openai"),
    ("anthropic_api_key", "_generate_anthropic", "stream_soap_anthropic"),
]


@pytest.fixture(params=PROVIDERS, ids=["openai", "anthropic"])
def provider_calls(request, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Configure one fake provider key and record any attempt to use the provider."""
    key_name, generate_name, stream_name = request.param
    calls: list[str] = []

    async def fake_generate(transcript: str):
        calls.append("generate")
        return {"subjective": "stubbed provider output"}, "stub-model"

    async def fake_stream(transcript: str):
        calls.append("stream")
        yield "stubbed token"

    monkeypatch.setattr(settings, "openai_api_key", "")
    monkeypatch.setattr(settings, "anthropic_api_key", "")
    monkeypatch.setattr(settings, key_name, "placeholder-not-a-real-key")
    monkeypatch.setattr(settings, "generation_mode", "demo")
    monkeypatch.setattr(generator, generate_name, fake_generate)
    monkeypatch.setattr(streaming, stream_name, fake_stream)
    return calls


def test_explicit_demo_generation_stays_local(client, provider_calls) -> None:
    response = client.post("/api/v1/generate", json={"transcript": TRANSCRIPT, "mode": "demo"})

    assert response.status_code == 200
    assert response.json()["metadata"]["mode"] == "demo"
    assert provider_calls == []


def test_explicit_demo_stream_stays_local(client, provider_calls, monkeypatch) -> None:
    async def no_delay(_seconds: float) -> None:
        return None

    monkeypatch.setattr(streaming.asyncio, "sleep", no_delay)

    response = client.get("/api/v1/stream", params={"transcript": TRANSCRIPT, "mode": "demo"})

    assert response.status_code == 200
    assert '"type": "done"' in response.text
    assert provider_calls == []


def test_server_default_still_uses_a_configured_provider(client, provider_calls) -> None:
    client.post("/api/v1/generate", json={"transcript": TRANSCRIPT})
    client.get("/api/v1/stream", params={"transcript": TRANSCRIPT})

    assert provider_calls == ["generate", "stream"]
