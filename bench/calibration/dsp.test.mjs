import test from 'node:test';
import assert from 'node:assert/strict';
import { makeClick, findClick, summarizeClicks } from './dsp.mjs';
import { scene, psr, adverseCases } from '../../server/voice/spike/click_sim.mjs';

// Cùng LCG/Gauss với click_sim.mjs (la-voice, main91a9a9d); không mở thiết bị.
function noiseRng(seed) {
  let s = seed;
  const u = () => (s = (s * 1103515245 + 12345) % 2147483648) / 2147483648;
  return { u, gauss: () => Math.sqrt(-2 * Math.log(u() + 1e-12)) * Math.cos(2 * Math.PI * u()) };
}

function addBackground(samples) {
  const r = noiseRng(19);
  for (let i = 0; i < samples.length; i++) samples[i] = (r.u() - .5) * .0002;
  return samples;
}

for (const rate of [16000, 44100, 48000]) {
  test(`click ở ${rate} Hz: cùng frame clock, không gán thành output latency`, () => {
    const reference = makeClick(rate), samples = addBackground(new Float32Array(rate));
    const scheduledFrame = Math.round(rate * .1), delay = Math.round(rate * .12), startFrame = 100;
    samples.set(reference, scheduledFrame + delay - startFrame);
    const result = findClick(samples, reference, { sampleRate: rate, captureStartFrame: startFrame, scheduledFrame });
    assert.ok(Math.abs(result.device_roundtrip_ms - delay / rate * 1000) < .001);
    assert.equal(result.status, 'click_detected');
    assert.equal(result.output_latency_ms, undefined);
  });
}
test('im lặng không thành 0 ms', () => {
  const result = findClick(new Float32Array(5000), makeClick(16000), { sampleRate: 16000, captureStartFrame: 0, scheduledFrame: 500 });
  assert.equal(result.device_roundtrip_ms, null);
});
test('không so hai timeline khi cửa sổ thu bắt đầu quá muộn', () => {
  assert.throws(() => findClick(new Float32Array(5000), makeClick(16000), { sampleRate: 16000, captureStartFrame: 501, scheduledFrame: 500 }));
});
test('đảo pha đường loa/mic vẫn nhận được', () => {
  const reference = makeClick(16000), samples = addBackground(new Float32Array(5000));
  samples.set(reference.map(x => -x * .5), 1300);
  const result = findClick(samples, reference, { sampleRate: 16000, captureStartFrame: 0, scheduledFrame: 500 });
  assert.equal(result.device_roundtrip_ms, 50);
});

test('click 40 ms, biên độ giữ nguyên và mẫu hữu hạn ở các sample rate', () => {
  for (const rate of [8000, 16000, 48000, 192000]) {
    const click = makeClick(rate);
    assert.equal(click.length, Math.round(rate * .04));
    assert.ok(click.every(x => Number.isFinite(x) && Math.abs(x) <= .18));
    assert.equal(click[0], 0);
  }
});

test('3 click có jitter: trung vị, độ lệch chuẩn tổng thể, MAD và khoảng', () => {
  const click = ms => ({ status: 'click_detected', device_roundtrip_ms: ms });
  const result = summarizeClicks([click(98), click(100), click(102)]);
  assert.equal(result.device_roundtrip_ms, 100);
  assert.equal(result.spread_ms, 4);
  assert.equal(result.median_absolute_deviation_ms, 2);
  assert.ok(Math.abs(result.stddev_ms - Math.sqrt(8 / 3)) < 1e-10);
  assert.equal(result.n_detected, 3);
});

test('4–5 click: median chẵn và không dùng lần weak/NaN làm 0', () => {
  const click = ms => ({ status: 'click_detected', device_roundtrip_ms: ms });
  assert.equal(summarizeClicks([click(98), click(100), click(102), click(104)]).device_roundtrip_ms, 101);
  const result = summarizeClicks([click(98), click(100), click(102), click(NaN), { status: 'unavailable', reason: 'weak_match' }]);
  assert.equal(result.device_roundtrip_ms, 100);
  assert.equal(result.n_detected, 3);
  assert.equal(result.n_requested, 5);
});

test('chưa đủ 3 click hợp lệ thì null, giữ weak_match để nhắc người dùng', () => {
  const result = summarizeClicks([{ status: 'click_detected', device_roundtrip_ms: 100 },
    { status: 'unavailable', reason: 'weak_match' }, { status: 'unavailable', reason: 'no_signal' }]);
  assert.equal(result.device_roundtrip_ms, null);
  assert.equal(result.stddev_ms, null);
  assert.equal(result.reason, 'weak_match');
  assert.throws(() => summarizeClicks([]));
});

test('40 ms cũng không biến tín hiệu yếu/nhiễu thành số đo hợp lệ', () => {
  const rate = 16000, reference = makeClick(rate), samples = new Float32Array(6000);
  let seed = 123;
  for (let i = 0; i < samples.length; i++) {
    seed = (1664525 * seed + 1013904223) >>> 0;
    samples[i] = (seed / 2 ** 32 - .5) * .04;
  }
  for (let i = 0; i < reference.length; i++) samples[1600 + i] += reference[i] * .02;
  const result = findClick(samples, reference, { sampleRate: rate, captureStartFrame: 0, scheduledFrame: 500 });
  assert.equal(result.reason, 'weak_match');
  assert.equal(result.device_roundtrip_ms, null);
});

for (const parameters of [
  { gain: .02, noiseDb: -50 },
  { gain: .02, noiseDb: -50, rt60: .4 },
  { gain: .05, noiseDb: -50, rt60: .4 },
  { gain: .02, noiseDb: -45, rt60: .4 },
  { gain: .05, noiseDb: -45, rt60: .4 },
]) {
  test(`PSR nhận click nhỏ, trễ120ms±0,1: ${JSON.stringify(parameters)}`, () => {
    const rate = 48000, reference = makeClick(rate);
    const { samples, scheduled } = scene(reference, parameters, noiseRng(11));
    const result = findClick(samples, reference, { sampleRate: rate, captureStartFrame: 0, scheduledFrame: scheduled });
    assert.equal(result.status, 'click_detected');
    assert.ok(Math.abs(result.device_roundtrip_ms - 120) <= .1);
    assert.ok(result.psr >= 8);
    if (parameters.gain === .02) assert.ok(result.correlation < .65); // không còn gate theo correlation.
  });
}

test('5 seed chỉ nhiễu−50dBFS không được báo click', () => {
  const rate = 48000, reference = makeClick(rate);
  for (let seed = 11; seed <= 15; seed++) {
    const { samples, scheduled } = scene(reference, { gain: 0, noiseDb: -50 }, noiseRng(seed));
    const result = findClick(samples, reference, { sampleRate: rate, captureStartFrame: 0, scheduledFrame: scheduled });
    assert.equal(result.device_roundtrip_ms, null);
    assert.equal(result.reason, 'weak_match');
    assert.ok(result.psr < 8);
  }
});

test('PSR khớp công thức độc lập của la-voice, không hạ ngưỡng dưới8', () => {
  const rate = 48000, reference = makeClick(rate);
  const { samples, scheduled } = scene(reference, { gain: .02, noiseDb: -50, rt60: .4 }, noiseRng(11));
  const options = { sampleRate: rate, captureStartFrame: 0, scheduledFrame: scheduled };
  const result = findClick(samples, reference, options);
  const expected = psr(samples, reference, scheduled, Math.min(samples.length - reference.length, scheduled + 1.5 * rate));
  assert.ok(Math.abs(result.psr - expected.psr) < 1e-9);
  assert.equal(result.captured_onset_frame, expected.at);
  assert.throws(() => findClick(samples, reference, { ...options, minPsr: 7.99 }));
  assert.throws(() => findClick(samples, reference, { ...options, minCorrelation: .149 }));
});

for (const c of adverseCases(makeClick(48000))) {
  test(`Không nhận nhầm tiếng gõ: ${c.name}`, () => {
    const result = findClick(c.samples, makeClick(48000), { sampleRate: 48000, captureStartFrame: 0, scheduledFrame: c.scheduled });
    if (c.expect === 'click_120') {
      if (c.name.includes('gõ 1 ') && result.device_roundtrip_ms === null) {
        // Lead14:52 chấp nhận null ở full-scale, không nới PSR≥8.
        assert.equal(result.reason, 'weak_match');
        assert.ok(result.psr < 8);
        return;
      }
      assert.equal(result.status, 'click_detected');
      assert.ok(Math.abs(result.device_roundtrip_ms - 120) <= .1);
    } else {
      assert.equal(result.device_roundtrip_ms, null);
      if (c.name.startsWith('(c)')) assert.equal(result.reason, 'no_noise_floor');
    }
  });
}

test('click trên nền im lặng số không tạo PSR khổng lồ', () => {
  const reference = makeClick(16000), samples = new Float32Array(5000);
  samples.set(reference, 1300);
  const result = findClick(samples, reference, { sampleRate: 16000, captureStartFrame: 0, scheduledFrame: 500 });
  assert.equal(result.reason, 'no_noise_floor');
  assert.equal(result.device_roundtrip_ms, null);
  assert.equal(result.psr, null);
});

test('5 click trong đó2yếu: vẫn dùng đúng3mẫu rõ, không cộnglần yếu0ms', () => {
  const good = ms => ({ status: 'click_detected', device_roundtrip_ms: ms, psr: 12 });
  const result = summarizeClicks([good(120), { status: 'unavailable', reason: 'weak_match' },
    good(121), { status: 'unavailable', reason: 'weak_match' }, good(122)]);
  assert.equal(result.device_roundtrip_ms, 121);
  assert.equal(result.n_detected, 3);
  assert.equal(result.n_requested, 5);
});
