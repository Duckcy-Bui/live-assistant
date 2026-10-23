import test from 'node:test';
import assert from 'node:assert/strict';
import { makeClick, findClick, summarizeClicks } from './dsp.mjs';

for (const rate of [16000, 44100, 48000]) {
  test(`click ở ${rate} Hz: cùng frame clock, không gán thành output latency`, () => {
    const reference = makeClick(rate), samples = new Float32Array(rate);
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
  const reference = makeClick(16000), samples = new Float32Array(5000);
  samples.set(reference.map(x => -x * .5), 1300);
  const result = findClick(samples, reference, { sampleRate: 16000, captureStartFrame: 0, scheduledFrame: 500 });
  assert.equal(result.device_roundtrip_ms, 50);
});

test('click 40 ms, biên độ giữ nguyên và không vượt Nyquist ở sample rate thấp', () => {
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
