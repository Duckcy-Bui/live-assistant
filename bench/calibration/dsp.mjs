// Tín hiệu click và matched filter dùng chung cho trang đo và test offline.
export function makeClick(rate) {
  if (!Number.isFinite(rate) || rate < 8000 || rate > 192000) throw new Error('sample_rate');
  const n = Math.round(rate * .008), out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const t = i / rate;
    out[i] = .18 * Math.sin(2 * Math.PI * (900 * t + 70000 * t * t)) * Math.sin(Math.PI * i / (n - 1)) ** 2;
  }
  return out;
}

export function findClick(samples, reference, { sampleRate, captureStartFrame, scheduledFrame, minCorrelation = .65 }) {
  if (![sampleRate, captureStartFrame, scheduledFrame].every(Number.isFinite) || sampleRate <= 0 || captureStartFrame > scheduledFrame)
    throw new Error('clock_or_window');
  if (samples.length < reference.length || !reference.length) throw new Error('short_capture');
  let templateEnergy = 0, peak = 0;
  for (const value of reference) { if (!Number.isFinite(value)) throw new Error('invalid_sample'); templateEnergy += value * value; }
  for (const value of samples) { if (!Number.isFinite(value)) throw new Error('invalid_sample'); peak = Math.max(peak, Math.abs(value)); }
  if (templateEnergy === 0 || peak < .002) return { status: 'unavailable', reason: 'no_signal', device_roundtrip_ms: null };
  const start = Math.max(0, Math.ceil(scheduledFrame - captureStartFrame));
  if (start + reference.length > samples.length || !Number.isFinite(minCorrelation) || minCorrelation <= 0 || minCorrelation > 1)
    throw new Error('window_or_threshold');
  const stop = Math.min(samples.length - reference.length, start + Math.round(sampleRate * 1.5));
  let best = -1, bestCorrelation = 0;
  let energy = 0;
  for (let k = 0; k < reference.length; k++) energy += samples[start + k] ** 2;
  for (let at = start; at <= stop; at++) {
    if (at > start) energy += samples[at + reference.length - 1] ** 2 - samples[at - 1] ** 2;
    if (energy < 1e-8) continue;
    let dot = 0;
    for (let k = 0; k < reference.length; k++) dot += samples[at + k] * reference[k];
    const score = Math.abs(dot) / Math.sqrt(templateEnergy * energy);
    if (score > bestCorrelation) { bestCorrelation = score; best = at; }
  }
  if (best < 0 || bestCorrelation < minCorrelation) return { status: 'unavailable', reason: 'weak_match', device_roundtrip_ms: null, correlation: bestCorrelation };
  return { status: 'click_detected', device_roundtrip_ms: (captureStartFrame + best - scheduledFrame) / sampleRate * 1000,
    captured_onset_frame: captureStartFrame + best, scheduled_frame: scheduledFrame,
    correlation: bestCorrelation, peak, method: 'absolute_normalized_template_peak',
    analysis_resolution_ms: 1000 / sampleRate };
}
