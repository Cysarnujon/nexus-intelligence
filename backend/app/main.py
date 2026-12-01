"""Initial HTTP API for Nexus Intelligence."""

from fastapi import FastAPI

app = FastAPI(
    title="Nexus Intelligence API",
    description="Backend independente para a plataforma Nexus Intelligence.",
    version="0.1.0",
)


@app.get("/", tags=["system"])
async def root() -> dict[str, str]:
    return {
        "name": "Nexus Intelligence",
        "status": "foundation",
        "message": "API inicial disponível. Nenhum modelo de IA está conectado ainda.",
    }


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
