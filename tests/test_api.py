import asyncio
import base64
import httpx
from fastapi.testclient import TestClient
from app import main
from app.model_client import ModelNotConfiguredError, OpenAICompatibleProvider, Settings

client = TestClient(main.app)

def _auth_header(username: str, password: str = "test-password") -> dict[str, str]:
    token = base64.b64encode(f"{username}:{password}".encode()).decode("ascii")
    return {"Authorization": f"Basic {token}"}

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
    assert response.json() == {"reply": "Olá! Estou respondendo pelo adaptador.", "model": "modelo-de-teste"}

def test_chat_rejects_empty_message():
    assert client.post("/v1/chat", json={"message": ""}).status_code == 422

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
        def raise_for_status(self): return None
        def json(self): return {"choices": [{"message": {"content": "  Olá do modelo!  "}}]}
    class FakeAsyncClient:
        def __init__(self, **_kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *_args): return None
        async def post(self, url, headers, json):
            assert url == "https://model.example/v1/chat/completions"
            assert headers["Authorization"] == "Bearer test-secret"
            assert json["model"] == "modelo-teste"
            assert json["messages"] == [{"role": "user", "content": "Oi"}]
            return FakeResponse()
    monkeypatch.setattr("app.model_client.httpx.AsyncClient", FakeAsyncClient)
    provider = OpenAICompatibleProvider(settings=Settings(model_chat_completions_url="https://model.example/v1/chat/completions", model_name="modelo-teste", model_api_key="test-secret"))
    assert asyncio.run(provider.generate("Oi")) == {"reply": "Olá do modelo!", "model": "modelo-teste"}

def test_provider_includes_conversation_history(monkeypatch):
    class FakeResponse:
        def raise_for_status(self): return None
        def json(self): return {"choices": [{"message": {"content": "Lembro sim."}}]}
    class FakeAsyncClient:
        def __init__(self, **_kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *_args): return None
        async def post(self, _url, headers, json):
            assert json["messages"] == [
                {"role": "user", "content": "Meu nome é Fernando."},
                {"role": "assistant", "content": "Olá, Fernando!"},
                {"role": "user", "content": "Qual é meu nome?"},
            ]
            return FakeResponse()
    monkeypatch.setattr("app.model_client.httpx.AsyncClient", FakeAsyncClient)
    provider = OpenAICompatibleProvider(settings=Settings(model_chat_completions_url="https://model.example/v1/chat/completions", model_name="modelo-teste"))
    result = asyncio.run(provider.generate("Qual é meu nome?", history=[
        {"role": "user", "content": "Meu nome é Fernando."},
        {"role": "assistant", "content": "Olá, Fernando!"},
    ]))
    assert result["reply"] == "Lembro sim."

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
    assert client.post("/v1/chat", json={"message": "Teste"}).status_code == 502

def test_demo_page_is_served():
    response = client.get("/demo")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Nexus Intelligence" in response.text
    assert "Verificando configuração." in response.text
    assert "Modelo de IA configurado." in response.text
    assert "Ambiente de demonstração. As respostas são simuladas quando nenhum modelo real está conectado." not in response.text

def test_memory_requires_database_url(monkeypatch):
    monkeypatch.setenv("MEMORY_ENABLED", "true")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    response = client.post("/v1/chat", json={"message": "Teste"})
    assert response.status_code == 503
    assert "DATABASE_URL" in response.json()["detail"]

def test_memory_conversation_round_trip(monkeypatch, tmp_path):
    database_path = tmp_path / "nexus-memory.db"
    monkeypatch.setenv("MEMORY_ENABLED", "true")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_path.as_posix()}")
    monkeypatch.setenv("MEMORY_CONTEXT_MESSAGES", "12")
    monkeypatch.setenv("REQUIRE_AUTH", "false")
    main._memory_store_for_url.cache_clear()
    seen_histories = []
    async def fake_generate_reply(message: str, history=None):
        seen_histories.append(history or [])
        if message == "Meu nome é Fernando.":
            return {"reply": "Olá, Fernando!", "model": "modelo-teste"}
        return {"reply": "Seu nome é Fernando.", "model": "modelo-teste"}
    monkeypatch.setattr(main, "generate_reply", fake_generate_reply)
    first = client.post("/v1/chat", json={"message": "Meu nome é Fernando."})
    assert first.status_code == 200
    conversation_id = first.json()["conversation_id"]
    second = client.post("/v1/chat", json={"message": "Qual é meu nome?", "conversation_id": conversation_id})
    assert second.status_code == 200
    assert second.json()["reply"] == "Seu nome é Fernando."
    assert second.json()["conversation_id"] == conversation_id
    assert seen_histories[1] == [
        {"role": "user", "content": "Meu nome é Fernando."},
        {"role": "assistant", "content": "Olá, Fernando!"},
    ]
    listing = client.get("/v1/conversations")
    assert listing.status_code == 200
    assert listing.json()[0]["id"] == conversation_id
    messages = client.get(f"/v1/conversations/{conversation_id}/messages")
    assert messages.status_code == 200
    assert len(messages.json()["messages"]) == 4
    assert client.delete(f"/v1/conversations/{conversation_id}").json() == {"deleted": True}
    assert client.get(f"/v1/conversations/{conversation_id}/messages").status_code == 404
    main._memory_store_for_url.cache_clear()

def test_memory_model_failure_does_not_create_empty_conversation(monkeypatch, tmp_path):
    database_path = tmp_path / "nexus-memory-failure.db"
    monkeypatch.setenv("MEMORY_ENABLED", "true")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_path.as_posix()}")
    monkeypatch.setenv("REQUIRE_AUTH", "false")
    main._memory_store_for_url.cache_clear()

    async def failing_model(message: str, history=None):
        raise main.ModelServiceError("Modelo temporariamente indisponível.")

    monkeypatch.setattr(main, "generate_reply", failing_model)
    response = client.post("/v1/chat", json={"message": "Não salve esta conversa vazia."})
    assert response.status_code == 502
    assert client.get("/v1/conversations").json() == []
    main._memory_store_for_url.cache_clear()


def test_memory_conversations_are_isolated_by_authenticated_user(monkeypatch, tmp_path):
    database_path = tmp_path / "nexus-isolation.db"
    monkeypatch.setenv("MEMORY_ENABLED", "true")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_path.as_posix()}")
    monkeypatch.setenv("REQUIRE_AUTH", "true")
    monkeypatch.setenv("ACCESS_USERNAME", "account-a")
    monkeypatch.setenv("ACCESS_PASSWORD", "test-password")
    main._memory_store_for_url.cache_clear()
    async def fake_generate_reply(message: str, history=None):
        return {"reply": "Resposta salva.", "model": "modelo-teste"}
    monkeypatch.setattr(main, "generate_reply", fake_generate_reply)
    created = client.post("/v1/chat", json={"message": "Conversa privada."}, headers=_auth_header("account-a"))
    assert created.status_code == 200
    conversation_id = created.json()["conversation_id"]
    assert client.get("/v1/conversations", headers=_auth_header("account-b")).status_code == 401
    monkeypatch.setenv("ACCESS_USERNAME", "account-b")
    other_user = client.get("/v1/conversations", headers=_auth_header("account-b"))
    assert other_user.status_code == 200
    assert other_user.json() == []
    inaccessible = client.get(f"/v1/conversations/{conversation_id}/messages", headers=_auth_header("account-b"))
    assert inaccessible.status_code == 404
    main._memory_store_for_url.cache_clear()

def test_health_remains_public_when_auth_is_required(monkeypatch):
    monkeypatch.setenv("REQUIRE_AUTH", "true")
    monkeypatch.delenv("ACCESS_USERNAME", raising=False)
    monkeypatch.delenv("ACCESS_PASSWORD", raising=False)
    assert client.get("/health").status_code == 200

def test_auth_fails_closed_when_credentials_are_missing(monkeypatch):
    monkeypatch.setenv("REQUIRE_AUTH", "true")
    monkeypatch.delenv("ACCESS_USERNAME", raising=False)
    monkeypatch.delenv("ACCESS_PASSWORD", raising=False)
    assert client.get("/demo").status_code == 503

def test_auth_requires_valid_basic_credentials(monkeypatch):
    monkeypatch.setenv("REQUIRE_AUTH", "true")
    monkeypatch.setenv("ACCESS_USERNAME", "demo-user")
    monkeypatch.setenv("ACCESS_PASSWORD", "correct-horse")
    assert client.get("/v1/status").status_code == 401
    token = base64.b64encode(b"demo-user:correct-horse").decode("ascii")
    assert client.get("/v1/status", headers={"Authorization": f"Basic {token}"}).status_code == 200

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
        def __init__(self, **_kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *_args): return None
        async def post(self, url, headers, json):
            request = httpx.Request("POST", url)
            response = httpx.Response(429, json={"error": {"status": "RESOURCE_EXHAUSTED", "message": "Quota exceeded"}}, request=request)
            raise httpx.HTTPStatusError("provider error", request=request, response=response)
    monkeypatch.setattr("app.model_client.httpx.AsyncClient", FakeAsyncClient)
    provider = OpenAICompatibleProvider(settings=Settings(model_chat_completions_url="https://model.example/v1/chat/completions", model_name="modelo-teste", model_api_key="must-never-appear"))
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
