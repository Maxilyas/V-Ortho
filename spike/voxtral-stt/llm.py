"""
Client LLM local via Ollama (étape B).

Appelle /api/chat en non-streaming. Gère les modèles "à raisonnement" (qwen3.x) :
on désactive le mode think et on retire défensivement tout bloc <think>...</think>.
"""
import os
import re

import httpx

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3.5:9b")

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def _clean(text: str) -> str:
    return _THINK_RE.sub("", text).strip()


async def format_note(system: str, user: str, temperature: float = 0.2) -> str:
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "stream": False,
        "think": False,       # ignoré par les modèles non-raisonnement
        "keep_alive": "30m",  # garde le modèle chaud entre deux notes (1er appel ~60s, suivants ~5s)
        "options": {"temperature": temperature},
    }
    async with httpx.AsyncClient(timeout=600) as client:
        r = await client.post(f"{OLLAMA_URL}/api/chat", json=payload)
        r.raise_for_status()
        data = r.json()
    return _clean(data.get("message", {}).get("content", ""))
