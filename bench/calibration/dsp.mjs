// Tín hiệu click và matched filter dùng chung cho trang đo và test offline.
export function makeClick(rate) {
  if (!Number.isFinite(rate) || rate < 8000 || rate > 192000) throw new Error('sample_rate');
  const duration = .04, n = Math.round(rate * duration), out = new Float32Array(n);
  const endHz = Math.min(6500, rate * .45), chirp = (endHz - 900) / (2 * duration);
  for (let i = 0; i < n; i++) {
    const t = i / rate;
    out[i] = .18 * Math.sin(2 * Math.PI * (900 * t + chirp * t * t)) * Math.sin(Math.PI * i / (n - 1)) ** 2;
  }
  return out;
}

export function summarizeClicks(clicks) {
  if (!Array.isArray(clicks) || clicks.length < 3 || clicks.length > 5) throw new Error('click_count');
  const values = clicks.filter(c => c?.status === 'click_detected' && Number.isFinite(c.device_roundtrip_ms)
    && c.device_roundtrip_ms >= 0).map(c => c.device_roundtrip_ms).sort((a, b) => a - b);
  const median = xs => xs.length % 2 ? xs[(xs.length - 1) / 2] : (xs[xs.length / 2 - 1] + xs[xs.length / 2]) / 2;
  const enough = values.length >= 3, center = enough ? median(values) : null;
  const mean = enough ? values.reduce((a, b) => a + b, 0) / values.length : null;
  return {
    status: enough ? 'click_detected' : 'unavailable',
    reason: enough ? null : clicks.some(c => c?.reason === 'weak_match') ? 'weak_match' : 'insufficient_clicks',
    device_roundtrip_ms: center, n_requested: clicks.length, n_detected: values.length,
    spread_ms: enough ? values.at(-1) - values[0] : null,
    stddev_ms: enough ? Math.sqrt(values.reduce((s, x) => s + (x - mean) ** 2, 0) / values.length) : null,
    median_absolute_deviation_ms: enough ? median(values.map(x => Math.abs(x - center)).sort((a, b) => a - b)) : null,
    method: 'median_of_at_least_3_template_matches', clicks,
  };
}

export function findClick(samples, reference, { sampleRate, captureStartFrame, scheduledFrame, minPsr = 8, minCorrelation = .15 }) {
  if (![sampleRate, captureStartFrame, scheduledFrame].every(Number.isFinite) || sampleRate <= 0 || captureStartFrame > scheduledFrame)
    throw new Error('clock_or_window');
  if (samples.length < reference.length || !reference.length) throw new Error('short_capture');
  let templateEnergy = 0, peak = 0;
  for (const value of reference) { if (!Number.isFinite(value)) throw new Error('invalid_sample'); templateEnergy += value * value; }
  for (const value of samples) { if (!Number.isFinite(value)) throw new Error('invalid_sample'); peak = Math.max(peak, Math.abs(value)); }
  if (templateEnergy === 0 || peak < .002) return { status: 'unavailable', reason: 'no_signal', device_roundtrip_ms: null };
  const start = Math.max(0, Math.ceil(scheduledFrame - captureStartFrame));
  if (start + reference.length > samples.length || !Number.isFinite(minPsr) || minPsr < 8
      || !Number.isFinite(minCorrelation) || minCorrelation < .15 || minCorrelation > 1)
    throw new Error('window_or_threshold');
  const stop = Math.min(samples.length - reference.length, start + Math.round(sampleRate * 1.5));
  let best = -1, bestCorrelation = 0, bestRaw = 0, rawBestAt = -1, rawBest = 0, rawBestCorrelation = 0;
  const cross = new Float64Array(stop - start + 1);
  cross.fill(NaN); // Cửa sổ thiếu năng lượng không phải nền có giá trị0.
  let energy = 0;
  for (let k = 0; k < reference.length; k++) energy += samples[start + k] ** 2;
  for (let at = start; at <= stop; at++) {
    if (at > start) energy += samples[at + reference.length - 1] ** 2 - samples[at - 1] ** 2;
    if (energy < 1e-8) continue;
    let dot = 0;
    for (let k = 0; k < reference.length; k++) dot += samples[at + k] * reference[k];
    cross[at - start] = dot;
    const correlation = Math.abs(dot) / Math.sqrt(templateEnergy * energy);
    if (Math.abs(dot) > rawBest) {
      rawBest = Math.abs(dot); rawBestAt = at; rawBestCorrelation = correlation;
    }
    if (correlation >= minCorrelation && Math.abs(dot) > bestRaw) {
      bestRaw = Math.abs(dot); best = at;
      bestCorrelation = correlation;
    }
  }
  let backgroundEnergy = 0, backgroundCount = 0;
  for (let i = 0; i < cross.length; i++) {
    if (Number.isFinite(cross[i]) && Math.abs(start + i - (best >= 0 ? best : rawBestAt)) > reference.length) {
      backgroundEnergy += cross[i] ** 2; backgroundCount++;
    }
  }
  const backgroundRms = backgroundCount ? Math.sqrt(backgroundEnergy / backgroundCount) : 0;
  const baseEvidence = { psr_threshold: minPsr, min_correlation: minCorrelation,
    correlation: best >= 0 ? bestCorrelation : rawBestCorrelation,
    background_rms: backgroundRms, background_count: backgroundCount };
  // Nền gần0 không đủ chứng cứ: không dùng EPSILON để tạo PSR khổng lồ.
  if (!backgroundCount || backgroundRms <= (bestRaw || rawBest) * 1e-6)
    return { status: 'unavailable', reason: 'no_noise_floor', device_roundtrip_ms: null, psr: null, ...baseEvidence };
  const psr = (best >= 0 ? bestRaw : rawBest) / backgroundRms;
  const evidence = { ...baseEvidence, psr };
  if (best < 0 || psr < minPsr) return { status: 'unavailable', reason: 'weak_match', device_roundtrip_ms: null, ...evidence };
  return { status: 'click_detected', device_roundtrip_ms: (captureStartFrame + best - scheduledFrame) / sampleRate * 1000,
    captured_onset_frame: captureStartFrame + best, scheduled_frame: scheduledFrame,
    ...evidence, peak, method: 'raw_template_peak_over_background_rms',
    analysis_resolution_ms: 1000 / sampleRate };
}
