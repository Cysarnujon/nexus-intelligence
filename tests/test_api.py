import asyncio
import base64

import httpx

from fastapi.testclient import TestClient

from app import main
from app.model_client import (
    ModelNotConfiguredError,
    OpenAICompatibleProvider,
    Settings,
)


client = TestClient(main.app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_root_identifies_model_adapter():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["name"] == "Nexus Intelligence"


def test_chat_returns_model_reply(monkeypatch):
    async def fake_generate_reply(message: str):
        assert message == "Olá, Nexus"
        return {"reply": "Olá! Estou respondendo pelo adaptador.", "model": "modelo-de-teste"}

    monkeypatch.setattr(main, "generate_reply", fake_generate_reply)
    response = client.post("/v1/chat", json={"message": "Olá, Nexus"})

    assert response.status_code == 200
    assert response.json() == {
        "reply": "Olá! Estou respondendo pelo adaptador.",
        "model": "modelo-de-teste",
    }


def test_chat_rejects_empty_message():
    response = client.post("/v1/chat", json={"message": ""})
    assert response.status_code == 422


def test_chat_reports_missing_model_configuration(monkeypatch):
    async def missing_configuration(_message: str):
        raise main.ModelNotConfiguredError("Servidor de modelo não configurado.")

    monkeypatch.setattr(main, "generate_reply", missing_configuration)
    response = client.post("/v1/chat", json={"message": "Teste"})

    assert response.status_code == 503
    assert "não configurado" in response.json()["detail"].lower()


def test_provider_requires_endpoint_and_model():
    provider = OpenAICompatibleProvider(settings=Settings())

    try:
        asyncio.run(provider.generate("Teste"))
    except ModelNotConfiguredError as exc:
        assert "MODEL_CHAT_COMPLETIONS_URL" in str(exc)
    else:
        raise AssertionError("Provider deveria rejeitar configuração ausente.")


def test_provider_parses_openai_compatible_response(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": "  Olá do modelo!  "}}]}

    class FakeAsyncClient:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, url, headers, json):
            assert url == "https://model.example/v1/chat/completions"
            assert headers["Authorization"] == "Bearer test-secret"
            assert json["model"] == "modelo-teste"
            assert json["messages"][0]["content"] == "Oi"
            return FakeResponse()

    monkeypatch.setattr("app.model_client.httpx.AsyncClient", FakeAsyncClient)
    settings = Settings(
        model_chat_completions_url="https://model.example/v1/chat/completions",
        model_name="modelo-teste",
        model_api_key="test-secret",
    )
    provider = OpenAICompatibleProvider(settings=settings)

    result = asyncio.run(provider.generate("Oi"))

    assert result == {"reply": "Olá do modelo!", "model": "modelo-teste"}


def test_demo_mode_is_explicit_and_returns_simulated_reply(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.delenv("MODEL_CHAT_COMPLETIONS_URL", raising=False)
    monkeypatch.delenv("MODEL_NAME", raising=False)

    status = client.get("/v1/status")
    assert status.status_code == 200
    assert status.json()["mode"] == "demo"

    response = client.post("/v1/chat", json={"message": "Quero testar o Nexus"})
    assert response.status_code == 200
    assert response.json()["model"] == "nexus-demo (simulado)"
    assert "resposta é simulada" in response.json()["reply"]
    assert "Quero testar o Nexus" in response.json()["reply"]


def test_demo_mode_does_not_hide_real_model_service_errors(monkeypatch):
    async def failing_model(_message: str):
        raise main.ModelServiceError("Servidor indisponível.")

    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("MODEL_CHAT_COMPLETIONS_URL", "http://model.example/v1/chat/completions")
    monkeypatch.setenv("MODEL_NAME", "modelo-teste")
    monkeypatch.setattr(main, "generate_reply", failing_model)

    response = client.post("/v1/chat", json={"message": "Teste"})
    assert response.status_code == 502


def test_demo_page_is_served():
    response = client.get("/demo")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Nexus Intelligence" in response.text
    assert "Ambiente de demonstração." in response.text



def test_health_remains_public_when_auth_is_required(monkeypatch):
    monkeypatch.setenv("REQUIRE_AUTH", "true")
    monkeypatch.delenv("ACCESS_USERNAME", raising=False)
    monkeypatch.delenv("ACCESS_PASSWORD", raising=False)
    response = client.get("/health")
    assert response.status_code == 200


def test_auth_fails_closed_when_credentials_are_missing(monkeypatch):
    monkeypatch.setenv("REQUIRE_AUTH", "true")
    monkeypatch.delenv("ACCESS_USERNAME", raising=False)
    monkeypatch.delenv("ACCESS_PASSWORD", raising=False)
    response = client.get("/demo")
    assert response.status_code == 503


def test_auth_requires_valid_basic_credentials(monkeypatch):
    monkeypatch.setenv("REQUIRE_AUTH", "true")
    monkeypatch.setenv("ACCESS_USERNAME", "demo-user")
    monkeypatch.setenv("ACCESS_PASSWORD", "correct-horse")
    denied = client.get("/v1/status")
    assert denied.status_code == 401
    token = base64.b64encode(b"demo-user:correct-horse").decode("ascii")
    allowed = client.get("/v1/status", headers={"Authorization": f"Basic {token}"})
    assert allowed.status_code == 200


def test_chat_rate_limit_returns_retry_after(monkeypatch):
    from app import main as app_main

    app_main._chat_requests.clear()
    monkeypatch.setenv("REQUIRE_AUTH", "false")
    monkeypatch.setenv("DEMO_MODE", "true")
    recent = app_main._chat_requests.setdefault("testclient", __import__("collections").deque())
    recent.extend([__import__("time").monotonic()] * app_main._CHAT_MAX_REQUESTS)
    response = client.post("/v1/chat", json={"message": "Teste"})
    assert response.status_code == 429
    assert response.headers["retry-after"] == "60"
    app_main._chat_requests.clear()



def test_provider_exposes_safe_http_error_diagnostics(monkeypatch):
    class FakeAsyncClient:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, url, headers, json):
            request = httpx.Request("POST", url)
            response = httpx.Response(
                429,
                json={"error": {"status": "RESOURCE_EXHAUSTED", "message": "Quota exceeded"}},
                request=request,
            )
            raise httpx.HTTPStatusError(
                "provider error", request=request, response=response
            )

    monkeypatch.setattr("app.model_client.httpx.AsyncClient", FakeAsyncClient)
    provider = OpenAICompatibleProvider(
        settings=Settings(
            model_chat_completions_url="https://model.example/v1/chat/completions",
            model_name="modelo-teste",
            model_api_key="must-never-appear",
        )
    )

    try:
        asyncio.run(provider.generate("Teste"))
    except main.ModelServiceError as exc:
        message = str(exc)
        assert "HTTP 429" in message
        assert "RESOURCE_EXHAUSTED" in message
        assert "Quota exceeded" in message
        assert "must-never-appear" not in message
    else:
        raise AssertionError("Provider deveria expor o status HTTP com segurança.")
