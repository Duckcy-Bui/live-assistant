// Giữ một cửa sổ click ngắn trong RAM. Không gửi âm thanh lên server.
class ClickCapture extends AudioWorkletProcessor {
  constructor() {
    super(); this.capture = null;
    this.port.onmessage = ({ data }) => {
      if (data.type === 'arm') {
        const { startFrame, endFrame } = data;
        if (Number.isSafeInteger(startFrame) && Number.isSafeInteger(endFrame) && endFrame > startFrame && endFrame - startFrame <= sampleRate * 3)
          this.capture = { startFrame, endFrame, samples: new Float32Array(endFrame - startFrame), copied: 0 };
      }
    };
  }
  process(inputs) {
    const data = inputs[0]?.[0], c = this.capture;
    if (!data || !c) return true;
    const from = Math.max(currentFrame, c.startFrame), to = Math.min(currentFrame + data.length, c.endFrame);
    if (to > from) { c.samples.set(data.subarray(from - currentFrame, to - currentFrame), from - c.startFrame); c.copied += to - from; }
    if (currentFrame + data.length >= c.endFrame) {
      this.capture = null;
      this.port.postMessage({ type: 'capture', startFrame: c.startFrame, copied: c.copied, samples: c.samples }, [c.samples.buffer]);
    }
    return true;
  }
}
registerProcessor('click-capture', ClickCapture);
