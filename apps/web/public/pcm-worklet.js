// Capture micro -> PCM16, envoyé par trames de ~100 ms. AudioContext déjà à 16 kHz.
class PCMWorklet extends AudioWorkletProcessor {
  constructor() {
    super();
    this._frame = new Int16Array(1600); // 100 ms @ 16 kHz
    this._n = 0;
  }
  process(inputs) {
    const ch = inputs[0] && inputs[0][0];
    if (!ch) return true;
    for (let i = 0; i < ch.length; i++) {
      let s = Math.max(-1, Math.min(1, ch[i]));
      this._frame[this._n++] = s < 0 ? s * 0x8000 : s * 0x7fff;
      if (this._n === this._frame.length) {
        this.port.postMessage(this._frame.buffer.slice(0));
        this._n = 0;
      }
    }
    return true;
  }
}
registerProcessor("pcm-worklet", PCMWorklet);
