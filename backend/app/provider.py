"""Provider contract shared by interchangeable chat model backends."""

from typing import Protocol


class ChatModelProvider(Protocol):
    """Minimal async interface required by the chat API."""

    async def generate(self, message: str, history: list[dict[str, str]] | None = None) -> dict[str, str]:
        """Return a non-empty reply and the model identifier."""
