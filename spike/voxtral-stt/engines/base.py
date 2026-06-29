from abc import ABC, abstractmethod

from fastapi import WebSocket


class STTEngine(ABC):
    """Contrat commun : consommer le flux audio du WebSocket et renvoyer la transcription."""

    @abstractmethod
    async def run(self, ws: WebSocket) -> None:
        ...
