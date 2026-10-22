// AudioWorklet: micro (tần số của AudioContext) → PCM 16 kHz Int16 mono, mỗi gói 20 ms (320 mẫu).
import { Resampler, sangInt16 } from './resampler.js';

const MAU_MOI_GOI = 320;
// Input không hoạt động (vd nguồn im lặng hẳn) thì Web Audio đưa vào 0 kênh. Vẫn phải ra gói im lặng đều 50 gói/s,
// nếu không VAD phía máy chủ không bao giờ thấy "im lặng 700 ms" để chốt lượt.
const IM_LANG = new Float32Array(128);

class Pcm16kProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.resampler = new Resampler(sampleRate, 16000);
    this.dem = new Float32Array(MAU_MOI_GOI);
    this.daCo = 0;
    this.nghe = true;
    this.port.onmessage = (e) => {
      if (e.data?.loai === 'nghe') this.nghe = !!e.data.bat;
    };
  }

  process(inputs) {
    if (!this.nghe) return true;
    const kenh = inputs[0]?.[0] ?? IM_LANG;
    const ra = this.resampler.push(kenh);
    let i = 0;
    while (i < ra.length) {
      const lay = Math.min(MAU_MOI_GOI - this.daCo, ra.length - i);
      this.dem.set(ra.subarray(i, i + lay), this.daCo);
      this.daCo += lay;
      i += lay;
      if (this.daCo === MAU_MOI_GOI) {
        const goi = sangInt16(this.dem);
        this.port.postMessage({ loai: 'pcm', goi }, [goi.buffer]);
        this.daCo = 0;
      }
    }
    return true;
  }
}

registerProcessor('pcm-16k', Pcm16kProcessor);
