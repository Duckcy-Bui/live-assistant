// T5.82 (review la-voice cho trang đo click của la-qa): mô phỏng thu click qua micro để thử bench/calibration/dsp.mjs.
// Không phát tiếng, không mở micro: tín hiệu thu = click × biên độ + vang (40 phản xạ ngẫu nhiên giảm theo RT60) + nhiễu
// trắng Gauss (dBFS) + ù 50 Hz tuỳ chọn; seed cố định nên kết quả lặp lại được.
//
// In hai bảng:
//   1. findClick của dsp.mjs (độ khớp chuẩn hoá, ngưỡng minCorrelation) trên 3 click, gộp bằng summarizeClicks nếu có;
//   2. PSR = |tương quan thô| đỉnh / RMS tương quan thô ngoài vùng ±(độ dài click) quanh đỉnh, cho click 8 ms cũ và
//      click của dsp.mjs. PSR hưởng lợi từ click dài; độ khớp chuẩn hoá thì không (nhiễu trong cửa sổ tăng cùng độ dài).
//   3. Ca bất lợi (review d165fe5): tiếng gõ phím (nhiễu rộng dải 5 ms) ở +600 ms, và cửa sổ thu toàn số 0. KỲ VỌNG:
//      (a) click 0,02 + gõ 0,3: 120 ms hoặc null, không được ra vị trí tiếng gõ; (b) không click, chỉ gõ: null;
//      (c) im lặng số + gõ: null.
//
//   node server/voice/spike/click_sim.mjs [đường dẫn dsp.mjs]   # mặc định bench/calibration/dsp.mjs của repo
import { pathToFileURL } from 'node:url';
import path from 'node:path';

const dspPath = process.argv[2] ?? path.resolve(import.meta.dirname, '../../../bench/calibration/dsp.mjs');
const dsp = await import(pathToFileURL(path.resolve(dspPath)).href);
const RATE = 48000;

function rng(seed) {
  let s = seed;
  const u = () => (s = (s * 1103515245 + 12345) % 2147483648) / 2147483648;
  return { u, gauss: () => Math.sqrt(-2 * Math.log(u() + 1e-12)) * Math.cos(2 * Math.PI * u()) };
}

// Click 8 ms của bản đầu (trước b9d968c), để so.
export function click8ms(rate) {
  const n = Math.round(rate * .008), out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const t = i / rate;
    out[i] = .18 * Math.sin(2 * Math.PI * (900 * t + 70000 * t * t)) * Math.sin(Math.PI * i / (n - 1)) ** 2;
  }
  return out;
}

// Cửa sổ thu như main.mjs: bắt đầu 0,2 s trước lúc phát (scheduledFrame), dài 1,8 s.
export function scene(ref, { gain, noiseDb, rt60 = 0, delayMs = 120, humAmp = 0 }, r) {
  const scheduled = Math.round(.2 * RATE), n = Math.round(1.8 * RATE), s = new Float32Array(n);
  const d = scheduled + Math.round(delayMs / 1000 * RATE);
  if (gain) {
    for (let i = 0; i < ref.length; i++) s[d + i] += gain * ref[i];
    if (rt60) {
      const tail = Math.round(rt60 * RATE);
      for (let k = 0; k < 40; k++) {
        const lag = Math.round(r.u() * tail) + 48, g = gain * .5 * Math.exp(-6.9 * lag / tail) * (r.u() < .5 ? -1 : 1);
        for (let i = 0; i < ref.length && d + lag + i < n; i++) s[d + lag + i] += g * ref[i];
      }
    }
  }
  const sigma = 10 ** (noiseDb / 20);
  for (let i = 0; i < n; i++) s[i] += sigma * r.gauss() + humAmp * Math.sin(2 * Math.PI * 50 * i / RATE);
  return { samples: s, scheduled };
}

// Tiếng gõ phím: nhiễu Gauss rộng dải `ms` ms, tắt dần, đặt ở `atMs` sau lúc phát (cửa sổ bắt đầu 0,2 s trước đó).
export function keyBurst(samples, atMs, amp, r, ms = 5) {
  const a = Math.round(.2 * RATE + atMs / 1000 * RATE), n = Math.round(ms / 1000 * RATE);
  for (let i = 0; i < n && a + i < samples.length; i++) samples[a + i] += amp * r.gauss() * Math.exp(-i / (n / 3));
  return samples;
}

// Ba ca bất lợi; mỗi ca trả {name, samples, scheduled, expect}: expect 'click_120' (120 ms ±0,1 hoặc null) hay 'null'.
export function adverseCases(ref) {
  const out = [];
  for (const amp of [.05, .1, .3, .6, 1]) {
    const r = rng(5);
    const { samples, scheduled } = scene(ref, { gain: .02, noiseDb: -50, rt60: .4 }, r);
    out.push({ name: `(a) click 0,02 vang 0,4 −50 dBFS + gõ ${amp} ở +600 ms`, samples: keyBurst(samples, 600, amp, r),
               scheduled, expect: 'click_120' });
  }
  for (const amp of [.05, .3]) {
    const r = rng(6);
    const { samples, scheduled } = scene(ref, { gain: 0, noiseDb: -50 }, r);
    out.push({ name: `(b) không click, nhiễu −50 dBFS + gõ ${amp}`, samples: keyBurst(samples, 600, amp, r), scheduled,
               expect: 'null' });
  }
  const zeros = new Float32Array(Math.round(1.8 * RATE));
  out.push({ name: '(c) im lặng số (toàn 0) + gõ 0,05', samples: keyBurst(zeros, 600, .05, rng(8)),
             scheduled: Math.round(.2 * RATE), expect: 'null' });
  return out;
}

export function psr(samples, ref, start, stop) {
  const xc = new Float64Array(stop - start + 1);
  let best = 0, at = -1;
  for (let a = start; a <= stop; a++) {
    let dot = 0;
    for (let k = 0; k < ref.length; k++) dot += samples[a + k] * ref[k];
    xc[a - start] = dot;
    if (Math.abs(dot) > best) { best = Math.abs(dot); at = a; }
  }
  let e = 0, m = 0;
  for (let i = 0; i < xc.length; i++) if (Math.abs(i + start - at) > ref.length) { e += xc[i] ** 2; m++; }
  return { psr: best / Math.sqrt(e / m), at };
}

const CASES = [
  { gain: .2, noiseDb: -50 }, { gain: .2, noiseDb: -45, rt60: .4 },
  { gain: .1, noiseDb: -50, rt60: .4 }, { gain: .1, noiseDb: -45, rt60: .4 },
  { gain: .05, noiseDb: -50 }, { gain: .05, noiseDb: -50, rt60: .4 }, { gain: .05, noiseDb: -45 },
  { gain: .02, noiseDb: -60 }, { gain: .02, noiseDb: -50 }, { gain: .02, noiseDb: -50, rt60: .4 },
  { gain: .02, noiseDb: -45, rt60: .4 }, { gain: .01, noiseDb: -50, rt60: .4 }, { gain: .005, noiseDb: -50 },
];

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const ref = dsp.makeClick(RATE);
  console.log(`dsp: ${dspPath}; click ${(ref.length / RATE * 1000).toFixed(1)} ms; trễ thật 120 ms\n`);
  console.log('1. findClick (độ khớp chuẩn hoá), 3 click mỗi ca:');
  for (const c of CASES) {
    const r = rng(7);
    const clicks = [0, 1, 2].map(() => {
      const { samples, scheduled } = scene(ref, c, r);
      return dsp.findClick(samples, ref, { sampleRate: RATE, captureStartFrame: 0, scheduledFrame: scheduled });
    });
    const s = dsp.summarizeClicks ? dsp.summarizeClicks(clicks) : clicks[0];
    const ms = s.device_roundtrip_ms === null ? 'null' : `${s.device_roundtrip_ms.toFixed(2)} ms`;
    console.log(`  ${JSON.stringify(c)} -> ${s.status} ${ms} (corr ${clicks.map((k) => (k.correlation ?? 0).toFixed(2)).join('/')})`);
  }
  console.log('\n2. PSR (đỉnh / nền của tương quan thô), một lần mỗi ca:');
  for (const [name, r0] of [['8 ms cũ', click8ms(RATE)], ['dsp.mjs', ref]]) {
    let noiseMax = 0;
    for (let k = 0; k < 5; k++) {
      const { samples, scheduled } = scene(r0, { gain: 0, noiseDb: -50 }, rng(11 + k));
      noiseMax = Math.max(noiseMax, psr(samples, r0, scheduled, Math.min(samples.length - r0.length, scheduled + 1.5 * RATE)).psr);
    }
    console.log(`  ${name}: chỉ nhiễu −50 dBFS, PSR lớn nhất 5 lần = ${noiseMax.toFixed(1)}`);
    for (const c of CASES) {
      const { samples, scheduled } = scene(r0, c, rng(11));
      const p = psr(samples, r0, scheduled, Math.min(samples.length - r0.length, scheduled + 1.5 * RATE));
      console.log(`    ${JSON.stringify(c)} -> PSR ${p.psr.toFixed(1)}, ${((p.at - scheduled) / RATE * 1000).toFixed(2)} ms`);
    }
  }
  console.log('\n3. Ca bất lợi (findClick của dsp.mjs):');
  for (const c of adverseCases(ref)) {
    const k = dsp.findClick(c.samples, ref, { sampleRate: RATE, captureStartFrame: 0, scheduledFrame: c.scheduled });
    const ms = k.device_roundtrip_ms;
    const ok = c.expect === 'null' ? ms === null : ms === null || Math.abs(ms - 120) <= .1;
    console.log(`  ${c.name} -> ${k.status} ${ms === null ? 'null' : ms.toFixed(2) + ' ms'} psr ${(k.psr ?? 0).toExponential(2)} `
                + `corr ${(k.correlation ?? 0).toFixed(2)} | kỳ vọng ${c.expect}: ${ok ? 'ĐÚNG' : 'SAI'}`);
  }
}
