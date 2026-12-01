"""HTTP API for Nexus Intelligence."""

import base64
import binascii
import hmac
import time
from collections import deque
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware

from app.model_client import (
    ModelNotConfiguredError,
    ModelServiceError,
    Settings,
    generate_reply,
)

app = FastAPI(
    title="Nexus Intelligence API",
    description="Backend independente para a plataforma Nexus Intelligence.",
    version="0.4.0",
)

# Best-effort per-process limit. For multi-instance production deployments,
# replace this with a shared store (for example Redis) before scaling out.
_CHAT_WINDOW_SECONDS = 60
_CHAT_MAX_REQUESTS = 20
_chat_requests: dict[str, deque[float]] = {}


class AccessAndRateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        settings = Settings()

        if settings.require_auth and request.url.path != "/health":
            if not settings.access_username or not settings.access_password:
                return JSONResponse(
                    status_code=503,
                    content={"detail": "A autenticação ainda não foi configurada pelo administrador."},
                )

            username, password = self._basic_credentials(
                request.headers.get("authorization", "")
            )
            valid_user = hmac.compare_digest(username, settings.access_username)
            valid_password = hmac.compare_digest(password, settings.access_password)
            if not (valid_user and valid_password):
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Autenticação necessária."},
                    headers={"WWW-Authenticate": 'Basic realm="Nexus Intelligence"'},
                )

        if request.method == "POST" and request.url.path == "/v1/chat":
            client_ip = request.client.host if request.client else "unknown"
            now = time.monotonic()
            recent = _chat_requests.setdefault(client_ip, deque())
            while recent and now - recent[0] >= _CHAT_WINDOW_SECONDS:
                recent.popleft()
            if len(recent) >= _CHAT_MAX_REQUESTS:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Limite temporário de mensagens atingido. Aguarde um minuto."},
                    headers={"Retry-After": str(_CHAT_WINDOW_SECONDS)},
                )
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


class ChatResponse(BaseModel):
    reply: str
    model: str


@app.get("/demo", include_in_schema=False)
async def demo_page() -> FileResponse:
    """Serve the browser-based demo chat from the same API origin."""
    page = Path(__file__).parent / "static" / "index.html"
    return FileResponse(page, media_type="text/html; charset=utf-8")


@app.get("/", tags=["system"])
async def root() -> dict[str, str]:
    return {
        "name": "Nexus Intelligence",
        "status": "demo-or-model-ready",
        "message": "API disponível. Consulte /v1/status para verificar o modo de execução.",
    }


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/v1/status", tags=["system"])
async def runtime_status() -> dict[str, str]:
    settings = Settings()
    if settings.model_chat_completions_url.strip() and settings.model_name.strip():
        mode = "real-model-configured"
        description = "Um endpoint de modelo está configurado."
    elif settings.demo_mode:
        mode = "demo"
        description = "Respostas simuladas estão habilitadas; nenhum modelo será executado."
    else:
        mode = "not-configured"
        description = "Configure um modelo ou habilite DEMO_MODE para testar a API."
    return {"mode": mode, "description": description}


@app.post("/v1/chat", response_model=ChatResponse, tags=["chat"])
async def chat(payload: ChatRequest) -> ChatResponse:
    try:
        result = await generate_reply(payload.message)
    except ModelNotConfiguredError as exc:
        if Settings().demo_mode:
            return ChatResponse(
                reply=(
                    "[MODO DE DEMONSTRAÇÃO] Recebi sua mensagem: "
                    f'"{payload.message}". Esta resposta é simulada para testar '
                    "o funcionamento do chat; ainda não foi gerada por um modelo de IA."
                ),
                model="nexus-demo (simulado)",
            )
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ModelServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return ChatResponse(reply=result["reply"], model=result["model"])
