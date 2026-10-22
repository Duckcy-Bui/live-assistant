import test from 'node:test';
import assert from 'node:assert/strict';
import { Resampler, sangInt16 } from '../resampler.js';

function sin(hz, rate, giay) {
  const a = new Float32Array(Math.round(rate * giay));
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * Math.sin((2 * Math.PI * hz * i) / rate);
  return a;
}

// Chạy theo khối 128 mẫu như AudioWorklet.
function chay(rate, tinHieu) {
  const r = new Resampler(rate, 16000);
  const ra = [];
  for (let i = 0; i < tinHieu.length; i += 128) ra.push(...r.push(tinHieu.subarray(i, i + 128)));
  return Float32Array.from(ra);
}

const rms = (a) => Math.sqrt(a.reduce((s, x) => s + x * x, 0) / a.length);
const giaoKhong = (a) => { let n = 0; for (let i = 1; i < a.length; i++) if ((a[i - 1] < 0) !== (a[i] < 0)) n++; return n; };

for (const rate of [48000, 44100]) {
  test(`${rate} → 16000: đủ số mẫu, giữ tần số 440 Hz`, () => {
    const ra = chay(rate, sin(440, rate, 1));
    assert.ok(Math.abs(ra.length - 16000) <= 2, `số mẫu ${ra.length}`);
    const g = giaoKhong(ra.subarray(100));
    assert.ok(Math.abs(g - 880 * (ra.length - 100) / 16000) <= 3, `giao không ${g}`);
    assert.ok(Math.abs(rms(ra.subarray(100)) - 0.5 / Math.SQRT2) < 0.02);
  });

  test(`${rate} → 16000: tần số 12 kHz bị lọc ≥ 30 dB (chống chồng phổ)`, () => {
    const ra = chay(rate, sin(12000, rate, 1));
    const db = 20 * Math.log10(rms(ra.subarray(100)) / (0.5 / Math.SQRT2));
    assert.ok(db < -30, `chỉ giảm ${db.toFixed(1)} dB`);
  });
}

test('16000 → 16000: đi thẳng', () => {
  const vao = sin(440, 16000, 0.1);
  const ra = chay(16000, vao);
  assert.ok(Math.abs(ra.length - vao.length) <= 1);
});

test('sangInt16 kẹp biên', () => {
  assert.deepEqual([...sangInt16(Float32Array.from([2, -2, 0]))], [32767, -32768, 0]);
});
