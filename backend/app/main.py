"""HTTP API for Nexus Intelligence."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.model_client import ModelNotConfiguredError, ModelServiceError, generate_reply

app = FastAPI(
    title="Nexus Intelligence API",
    description="Backend independente para a plataforma Nexus Intelligence.",
    version="0.2.0",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)


class ChatResponse(BaseModel):
    reply: str
    model: str


@app.get("/", tags=["system"])
async def root() -> dict[str, str]:
    return {
        "name": "Nexus Intelligence",
        "status": "model-adapter-ready",
        "message": "API disponível. Configure um servidor compatível para habilitar respostas.",
    }


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/chat", response_model=ChatResponse, tags=["chat"])
async def chat(payload: ChatRequest) -> ChatResponse:
    try:
        result = await generate_reply(payload.message)
    except ModelNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ModelServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return ChatResponse(reply=result["reply"], model=result["model"])
