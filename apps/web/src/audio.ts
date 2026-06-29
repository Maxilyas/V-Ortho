// Enregistreur micro -> WebSocket /ws/stt. Émet partial/final via callbacks.
export class Recorder {
  private ac?: AudioContext;
  private node?: AudioWorkletNode;
  private stream?: MediaStream;
  private ws?: WebSocket;

  constructor(
    private onPartial: (t: string) => void,
    private onFinal: (t: string) => void,
    private onInfo?: (t: string) => void,
    private onError?: (t: string) => void,
  ) {}

  async start() {
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
    });
    this.ac = new AudioContext({ sampleRate: 16000 });
    await this.ac.audioWorklet.addModule("/pcm-worklet.js");
    const src = this.ac.createMediaStreamSource(this.stream);
    this.node = new AudioWorkletNode(this.ac, "pcm-worklet");

    const proto = location.protocol === "https:" ? "wss" : "ws";
    this.ws = new WebSocket(`${proto}://${location.host}/ws/stt`);
    this.ws.binaryType = "arraybuffer";
    this.ws.onopen = () => src.connect(this.node!);
    this.ws.onerror = () => this.onError?.("Erreur WebSocket (moteur lancé ?)");
    this.ws.onmessage = (e) => {
      const m = JSON.parse(e.data);
      if (m.type === "partial") this.onPartial(m.text);
      else if (m.type === "final") this.onFinal(m.text);
      else if (m.type === "info") this.onInfo?.(m.text);
      else if (m.type === "error") this.onError?.(m.text);
    };
    this.node.port.onmessage = (e) => {
      if (this.ws?.readyState === 1) this.ws.send(e.data as ArrayBuffer);
    };
  }

  async stop() {
    try { this.ws?.send(JSON.stringify({ type: "stop" })); } catch {}
    try { this.node?.disconnect(); } catch {}
    try { this.stream?.getTracks().forEach((t) => t.stop()); } catch {}
    try { await this.ac?.close(); } catch {}
    setTimeout(() => { try { this.ws?.close(); } catch {} }, 600);
  }
}
