"""HTTP API for Nexus Intelligence."""

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
from pydantic import BaseModel, Field

from app.model_client import (
    ModelNotConfiguredError,
    ModelServiceError,
    Settings,
    generate_reply,
)

app = FastAPI(
    title="Nexus Intelligence API",
    description="Backend independente para a plataforma Nexus Intelligence.",
    version="0.3.0",
)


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
                    " [MODO DE DEMONSTRAÇÃO] Recebi sua mensagem: "
                    f"\"{payload.message}\". Esta resposta é simulada para testar "
                    "o funcionamento do chat; ainda não foi gerada por um modelo de IA."
                ).strip(),
                model="nexus-demo (simulado)",
            )
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ModelServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return ChatResponse(reply=result["reply"], model=result["model"])
