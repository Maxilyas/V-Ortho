"""Moteur STT par défaut : faster-whisper (validé au spike, repli CPU automatique)."""
import asyncio
import json
import os

import numpy as np

SR = 16000
MODEL_SIZE = os.environ.get("WHISPER_MODEL", "small")
DEVICE = os.environ.get("WHISPER_DEVICE", "auto")
LANG = os.environ.get("WHISPER_LANG", "fr")

SILENCE_RMS = float(os.environ.get("VAD_RMS", "0.012"))
SILENCE_HANG = 0.7
PARTIAL_EVERY = 1.0
MAX_UTTER = 20.0
MIN_AUDIO = 0.3

_model = None
_model_desc = ""


def _register_cuda_dll_dirs():
    """Windows : rend visibles les DLL CUDA des wheels pip nvidia-*-cu12 si présentes."""
    if os.name != "nt":
        return
    try:
        import importlib.util
        import pathlib
        for pkg in ("nvidia.cublas", "nvidia.cudnn"):
            spec = importlib.util.find_spec(pkg)
            if not spec or not spec.submodule_search_locations:
                continue
            for base in spec.submodule_search_locations:
                bin_dir = pathlib.Path(base) / "bin"
                if bin_dir.is_dir():
                    os.add_dll_directory(str(bin_dir))
    except Exception:
        pass


def _build(dev: str, ct: str):
    from faster_whisper import WhisperModel
    m = WhisperModel(MODEL_SIZE, device=dev, compute_type=ct)
    list(m.transcribe(np.zeros(SR, dtype=np.float32), language=LANG,
                      beam_size=1, vad_filter=False)[0])  # sonde réelle
    return m


def get_model():
    global _model, _model_desc
    if _model is not None:
        return _model
    _register_cuda_dll_dirs()
    attempts = []
    if DEVICE in ("auto", "cuda"):
        attempts.append(("cuda", "float16"))
    attempts.append(("cpu", "int8"))
    errors = []
    for dev, ct in attempts:
        try:
            _model = _build(dev, ct)
            _model_desc = f"{MODEL_SIZE} / {dev} / {ct}"
            return _model
        except Exception as e:
            errors.append(f"{dev}/{ct}: {type(e).__name__}: {e}")
            _model = None
    raise RuntimeError("Chargement de Whisper impossible — " + " | ".join(errors))


def transcribe_file_bytes(data: bytes) -> str:
    """Transcrit un fichier audio complet (mp3/m4a/wav/ogg…) — décodage via PyAV (faster-whisper)."""
    import tempfile
    model = get_model()
    with tempfile.NamedTemporaryFile(suffix=".audio", delete=False) as f:
        f.write(data)
        path = f.name
    try:
        segments, _ = model.transcribe(path, language=LANG, beam_size=1, vad_filter=True)
        return "".join(s.text for s in segments).strip()
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


class WhisperEngine:
    def __init__(self):
        self.buf = np.zeros(0, dtype=np.float32)
        self.silence = 0.0
        self.since_partial = 0.0
        self.has_speech = False
        self.busy = False

    def _transcribe(self, audio: np.ndarray) -> str:
        model = get_model()
        segments, _ = model.transcribe(
            audio, language=LANG, beam_size=1,
            vad_filter=False, condition_on_previous_text=False,
        )
        return "".join(s.text for s in segments).strip()

    async def _emit(self, ws, kind: str):
        if self.busy or len(self.buf) < int(MIN_AUDIO * SR):
            return
        self.busy = True
        audio = self.buf.copy()
        try:
            text = await asyncio.to_thread(self._transcribe, audio)
            if text:
                await ws.send_json({"type": kind, "text": text})
        finally:
            self.busy = False
            self.since_partial = 0.0

    def _reset(self):
        self.buf = np.zeros(0, dtype=np.float32)
        self.silence = 0.0
        self.has_speech = False

    async def run(self, ws):
        try:
            get_model()
        except Exception as e:
            await ws.send_json({"type": "error", "text": str(e)})
            return
        await ws.send_json({"type": "info", "text": f"Moteur : faster-whisper ({_model_desc})"})

        while True:
            msg = await ws.receive()
            if msg.get("type") == "websocket.disconnect":
                break
            data = msg.get("bytes")
            if data is not None:
                chunk = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
                if len(chunk) == 0:
                    continue
                dur = len(chunk) / SR
                rms = float(np.sqrt(np.mean(chunk ** 2)))
                if rms > SILENCE_RMS:
                    self.silence = 0.0
                    self.has_speech = True
                else:
                    self.silence += dur
                self.buf = np.concatenate([self.buf, chunk])
                self.since_partial += dur
                utter = len(self.buf) / SR
                if self.has_speech and (self.silence >= SILENCE_HANG or utter >= MAX_UTTER):
                    await self._emit(ws, "final")
                    self._reset()
                elif self.has_speech and self.since_partial >= PARTIAL_EVERY:
                    await self._emit(ws, "partial")
                continue
            text = msg.get("text")
            if text:
                try:
                    ctrl = json.loads(text)
                except Exception:
                    ctrl = {}
                if ctrl.get("type") == "stop":
                    if self.has_speech:
                        await self._emit(ws, "final")
                    self._reset()
                    await ws.send_json({"type": "info", "text": "Session terminée."})
