"""Moteur STT premium : Voxtral-Mini-4B-Realtime via proxy vLLM /v1/realtime (option GPU)."""
import asyncio
import base64
import json
import os

import websockets

VLLM_URL = os.environ.get("VLLM_REALTIME_URL", "ws://localhost:8000/v1/realtime")
MODEL = os.environ.get("VOXTRAL_MODEL", "mistralai/Voxtral-Mini-4B-Realtime-2602")


class VoxtralEngine:
    async def run(self, ws):
        await ws.send_json({"type": "info", "text": f"Moteur : Voxtral (proxy vLLM {VLLM_URL})"})
        try:
            async with websockets.connect(VLLM_URL, max_size=None) as up:
                await up.send(json.dumps({
                    "type": "session.update",
                    "session": {"model": MODEL, "temperature": 0.0},
                }))

                async def upstream_to_client():
                    async for raw in up:
                        try:
                            evt = json.loads(raw)
                        except Exception:
                            continue
                        t = evt.get("type", "")
                        if t == "transcription.delta":
                            await ws.send_json({"type": "partial", "text": evt.get("delta", "")})
                        elif t == "transcription.done":
                            await ws.send_json({"type": "final", "text": evt.get("text", "")})
                        elif t == "error":
                            await ws.send_json({"type": "error", "text": str(evt.get("error"))})

                relay = asyncio.create_task(upstream_to_client())
                try:
                    while True:
                        msg = await ws.receive()
                        if msg.get("type") == "websocket.disconnect":
                            break
                        data = msg.get("bytes")
                        if data is not None:
                            b64 = base64.b64encode(data).decode("ascii")
                            await up.send(json.dumps({
                                "type": "input_audio_buffer.append", "audio": b64,
                            }))
                        else:
                            text = msg.get("text")
                            if text and json.loads(text).get("type") == "stop":
                                await up.send(json.dumps({
                                    "type": "input_audio_buffer.commit", "final": True,
                                }))
                finally:
                    relay.cancel()
        except Exception as e:
            await ws.send_json({
                "type": "error",
                "text": f"vLLM/Voxtral injoignable sur {VLLM_URL} ({e}).",
            })
