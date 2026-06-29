// AudioWorklet : convertit l'audio du micro en PCM16 et l'envoie par paquets de ~100 ms.
// L'AudioContext est créé à 16 kHz côté page, donc pas de rééchantillonnage ici.
class PCMWorklet extends AudioWorkletProcessor {
  constructor() {
    super();
    this._frame = new Int16Array(1600); // 100 ms @ 16 kHz
    this._n = 0;
  }

  process(inputs) {
    const input = inputs[0];
    if (!input || !input[0]) return true;
    const ch = input[0];
    for (let i = 0; i < ch.length; i++) {
      let s = Math.max(-1, Math.min(1, ch[i]));
      this._frame[this._n++] = s < 0 ? s * 0x8000 : s * 0x7fff;
      if (this._n === this._frame.length) {
        // copie transférée (zéro-copie) vers le thread principal
        this.port.postMessage(this._frame.buffer.slice(0));
        this._n = 0;
      }
    }
    return true;
  }
}

registerProcessor('pcm-worklet', PCMWorklet);
