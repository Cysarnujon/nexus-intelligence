"""HTTP API for Nexus Intelligence."""
import base64
import binascii
import hmac
import time
from collections import deque
from functools import lru_cache
from pathlib import Path
from uuid import UUID
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware
from app.memory_store import MemoryStore
from app.model_client import ModelNotConfiguredError, ModelServiceError, Settings, generate_reply

app = FastAPI(title="Nexus Intelligence API", description="Backend independente para a plataforma Nexus Intelligence.", version="0.5.0")
_CHAT_WINDOW_SECONDS = 60
_CHAT_MAX_REQUESTS = 20
_chat_requests: dict[str, deque[float]] = {}

@lru_cache(maxsize=4)
def _memory_store_for_url(database_url: str) -> MemoryStore:
    return MemoryStore(database_url)

def _require_memory(settings: Settings) -> MemoryStore:
    if not settings.memory_enabled:
        raise HTTPException(status_code=503, detail="A memória de conversas está desativada.")
    if not settings.database_url.strip():
        raise HTTPException(status_code=503, detail="A memória está habilitada, mas falta configurar DATABASE_URL no servidor.")
    try:
        store = _memory_store_for_url(settings.database_url)
        store.initialize()
        return store
    except Exception:
        raise HTTPException(status_code=503, detail="Não foi possível acessar o banco da memória. Verifique DATABASE_URL e a disponibilidade do banco.") from None

class AccessAndRateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        settings = Settings()
        request.state.user_id = "local"
        if settings.require_auth and request.url.path != "/health":
            if not settings.access_username or not settings.access_password:
                return JSONResponse(status_code=503, content={"detail": "A autenticação ainda não foi configurada pelo administrador."})
            username, password = self._basic_credentials(request.headers.get("authorization", ""))
            valid_user = hmac.compare_digest(username, settings.access_username)
            valid_password = hmac.compare_digest(password, settings.access_password)
            if not (valid_user and valid_password):
                return JSONResponse(status_code=401, content={"detail": "Autenticação necessária."}, headers={"WWW-Authenticate": 'Basic realm="Nexus Intelligence"'})
            request.state.user_id = username
        if request.method == "POST" and request.url.path == "/v1/chat":
            client_ip = request.client.host if request.client else "unknown"
            now = time.monotonic()
            recent = _chat_requests.setdefault(client_ip, deque())
            while recent and now - recent[0] >= _CHAT_WINDOW_SECONDS:
                recent.popleft()
            if len(recent) >= _CHAT_MAX_REQUESTS:
                return JSONResponse(status_code=429, content={"detail": "Limite temporário de mensagens atingido. Aguarde um minuto."}, headers={"Retry-After": str(_CHAT_WINDOW_SECONDS)})
            recent.append(now)
        return await call_next(request)

    @staticmethod
    def _basic_credentials(header: str) -> tuple[str, str]:
        if not header.startswith("Basic "):
            return "", ""
        try:
            decoded = base64.b64decode(header[6:], validate=True).decode("utf-8")
            username, password = decoded.split(":", 1)
            return username, password
        except (binascii.Error, UnicodeDecodeError, ValueError):
            return "", ""

app.add_middleware(AccessAndRateLimitMiddleware)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: UUID | None = None

class ChatResponse(BaseModel):
    reply: str
    model: str
    conversation_id: str | None = None

@app.get("/demo", include_in_schema=False)
async def demo_page() -> FileResponse:
    page = Path(__file__).parent / "static" / "index.html"
    return FileResponse(page, media_type="text/html; charset=utf-8")

@app.get("/", tags=["system"])
async def root() -> dict[str, str]:
    return {"name": "Nexus Intelligence", "status": "demo-or-model-ready", "message": "API disponível. Consulte /v1/status para verificar o modo de execução."}

@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok"}

@app.get("/v1/status", tags=["system"])
async def runtime_status() -> dict[str, str]:
    settings = Settings()
    if settings.model_chat_completions_url.strip() and settings.model_name.strip():
        mode, description = "real-model-configured", "Um endpoint de modelo está configurado."
    elif settings.demo_mode:
        mode, description = "demo", "Respostas simuladas estão habilitadas; nenhum modelo será executado."
    else:
        mode, description = "not-configured", "Configure um modelo ou habilite DEMO_MODE para testar a API."
    if not settings.memory_enabled:
        memory = "disabled"
    elif not settings.database_url.strip():
        memory = "needs-database"
    else:
        memory = "configured"
    return {"mode": mode, "description": description, "memory": memory}

@app.get("/v1/conversations", tags=["memory"])
async def list_conversations(request: Request) -> list[dict[str, str]]:
    store = _require_memory(Settings())
    return store.list_conversations(request.state.user_id)

@app.get("/v1/conversations/{conversation_id}/messages", tags=["memory"])
async def get_conversation_messages(conversation_id: UUID, request: Request) -> dict[str, object]:
    store = _require_memory(Settings())
    identifier = str(conversation_id)
    if not store.owns_conversation(request.state.user_id, identifier):
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")
    return {"conversation_id": identifier, "messages": store.get_messages(request.state.user_id, identifier)}

@app.delete("/v1/conversations/{conversation_id}", tags=["memory"])
async def delete_conversation(conversation_id: UUID, request: Request) -> dict[str, bool]:
    store = _require_memory(Settings())
    if not store.delete_conversation(request.state.user_id, str(conversation_id)):
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")
    return {"deleted": True}

@app.post("/v1/chat", response_model=ChatResponse, response_model_exclude_none=True, tags=["chat"])
async def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    settings = Settings()
    store = None
    owner_id = request.state.user_id
    conversation_id = None
    history: list[dict[str, str]] = []
    if settings.memory_enabled:
        store = _require_memory(settings)
        if payload.conversation_id:
            conversation_id = str(payload.conversation_id)
            if not store.owns_conversation(owner_id, conversation_id):
                raise HTTPException(status_code=404, detail="Conversa não encontrada.")
        history = store.get_context(owner_id, conversation_id, settings.memory_context_messages) if conversation_id else []
    try:
        result = await generate_reply(payload.message, history=history) if store is not None else await generate_reply(payload.message)
    except ModelNotConfiguredError as exc:
        if settings.demo_mode:
            reply = f'[MODO DE DEMONSTRAÇÃO] Recebi sua mensagem: "{payload.message}". Esta resposta é simulada para testar o funcionamento do chat; ainda não foi gerada por um modelo de IA.'
            model = "nexus-demo (simulado)"
        else:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ModelServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    else:
        reply, model = result["reply"], result["model"]
    if store is not None:
        try:
            if conversation_id is None:
                conversation_id = store.create_conversation(owner_id, payload.message)
            store.append_turn(owner_id, conversation_id, payload.message, reply, model)
        except Exception:
            raise HTTPException(status_code=503, detail="A resposta foi gerada, mas não foi possível salvar a conversa. Tente novamente.") from None
    return ChatResponse(reply=reply, model=model, conversation_id=conversation_id)
