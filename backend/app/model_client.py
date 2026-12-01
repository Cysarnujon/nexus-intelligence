"""OpenAI-compatible HTTP provider for chat-completions servers."""

from typing import Any

import httpx
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.provider import ChatModelProvider


class ModelNotConfiguredError(Exception):
    """Raised when no model server has been configured."""


class ModelServiceError(Exception):
    """Raised when the configured model server cannot produce a reply."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="", case_sensitive=False)

    model_chat_completions_url: str = ""
    model_name: str = ""
    model_api_key: str = ""
    model_timeout_seconds: float = Field(default=60, gt=0, le=300)
    demo_mode: bool = False
    require_auth: bool = False
    access_username: str = ""
    access_password: str = ""


class OpenAICompatibleProvider:
    """Provider implementation for OpenAI-compatible chat-completions APIs."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()

    async def generate(self, message: str) -> dict[str, str]:
        settings = self.settings
        if not settings.model_chat_completions_url.strip() or not settings.model_name.strip():
            raise ModelNotConfiguredError(
                "Servidor de modelo não configurado. Defina MODEL_CHAT_COMPLETIONS_URL e MODEL_NAME no backend."
            )

        headers = {"Content-Type": "application/json"}
        if settings.model_api_key:
            headers["Authorization"] = f"Bearer {settings.model_api_key}"

        payload: dict[str, Any] = {
            "model": settings.model_name,
            "messages": [{"role": "user", "content": message}],
            "temperature": 0.7,
        }

        try:
            async with httpx.AsyncClient(timeout=settings.model_timeout_seconds) as client:
                response = await client.post(
                    settings.model_chat_completions_url,
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                reply = data["choices"][0]["message"]["content"]
                if not isinstance(reply, str) or not reply.strip():
                    raise ModelServiceError("O servidor de modelo retornou uma resposta vazia ou inválida.")
                return {"reply": reply.strip(), "model": settings.model_name}
        except ModelServiceError:
            raise
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
            raise ModelServiceError(
                "Não foi possível obter uma resposta do servidor de modelo. Verifique o endpoint e os logs do servidor."
            ) from exc


async def generate_reply(message: str) -> dict[str, str]:
    """Keep the existing API stable while using the provider interface."""
    provider: ChatModelProvider = OpenAICompatibleProvider()
    return await provider.generate(message)
