"""
Self-test WebSocket (sans micro) : envoie du PCM16 synthetique au sidecar et
affiche les messages recus. Valide le cablage serveur + protocole, pas la qualite FR
(seul un vrai micro le fera).

Usage (serveur lance sur :8008) :
    .venv/Scripts/python.exe ws_selftest.py
"""
import asyncio
import json

import numpy as np
import websockets

URI = "ws://127.0.0.1:8008/ws/stt"
SR = 16000


async def main():
    async with websockets.connect(URI, max_size=None) as ws:
        # 2 s de signal (sinus) decoupe en trames de 100 ms, comme le ferait le worklet.
        t = np.arange(SR * 2) / SR
        sig = (0.12 * np.sin(2 * np.pi * 220 * t) * 32767).astype("<i2")
        frame = 1600
        for i in range(0, len(sig), frame):
            await ws.send(sig[i:i + frame].tobytes())
            await asyncio.sleep(0.02)
        await ws.send(json.dumps({"type": "stop"}))

        try:
            while True:
                msg = await asyncio.wait_for(ws.recv(), timeout=6)
                print("<-", msg)
        except asyncio.TimeoutError:
            print("(plus de messages — OK)")


asyncio.run(main())
