"""Opt-in end-to-end checks for a running Nexus API backed by Ollama.

Set OLLAMA_BASE_URL, NEXUS_INTEGRATION_BASE_URL and OLLAMA_MODEL to run.
No model weights are downloaded by this test or by GitHub Actions.
"""
import os

import httpx
import pytest


OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "").rstrip("/")
NEXUS_BASE_URL = os.getenv("NEXUS_INTEGRATION_BASE_URL", "").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:0.6b")

pytestmark = pytest.mark.skipif(
    not (OLLAMA_BASE_URL and NEXUS_BASE_URL),
    reason="Live Ollama integration is opt-in; configure both service URLs to run.",
)


def test_ollama_is_reachable_and_model_is_installed():
    response = httpx.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=10)
    response.raise_for_status()

    models = response.json().get("models", [])
    installed_names = {
        name
        for model in models
        for name in (model.get("name", ""), model.get("model", ""))
        if name
    }
    assert OLLAMA_MODEL in installed_names, (
        f"Model {OLLAMA_MODEL!r} is not installed in Ollama. "
        "Run the documented model-setup command first."
    )


def test_nexus_api_returns_a_real_model_reply():
    health = httpx.get(f"{NEXUS_BASE_URL}/health", timeout=10)
    health.raise_for_status()
    assert health.json().get("status") == "ok"

    response = httpx.post(
        f"{NEXUS_BASE_URL}/v1/chat",
        json={"message": "Responda somente com a palavra: funcionando"},
        timeout=240,
    )
    response.raise_for_status()

    payload = response.json()
    assert isinstance(payload.get("reply"), str) and payload["reply"].strip()
    assert payload.get("model") == OLLAMA_MODEL
