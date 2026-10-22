import test from 'node:test';
import assert from 'node:assert/strict';
import { makeClick, findClick } from './dsp.mjs';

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
