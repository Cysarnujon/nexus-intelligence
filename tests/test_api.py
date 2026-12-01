from fastapi.testclient import TestClient

from app import main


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
