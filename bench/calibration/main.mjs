import { makeClick, findClick, summarizeClicks } from './dsp.mjs';

const status = document.querySelector('#status'), output = document.querySelector('#result');
const buttons = [...document.querySelectorAll('button')];
const setBusy = on => buttons.forEach(b => b.disabled = on);
function show(report) { output.value = JSON.stringify(report, null, 2); }
const ms = seconds => Number.isFinite(seconds) && seconds >= 0 ? seconds * 1000 : null;

document.querySelector('#simulate').onclick = () => {
  const rate = 48000, reference = makeClick(rate), samples = new Float32Array(rate * 2);
  const scheduled = 12000, delay = 4800;
  let seed = 19;
  for (let i = 0; i < samples.length; i++) {
    seed = (1664525 * seed + 1013904223) >>> 0;
    samples[i] = (seed / 2 ** 32 - .5) * .0002;
  }
  samples.set(reference, scheduled + delay);
  const click = findClick(samples, reference, { sampleRate: rate, captureStartFrame: 0, scheduledFrame: scheduled });
  const result = summarizeClicks(Array.from({ length: 5 }, () => ({ ...click })));
  show({ ...result, mode: 'mock', device_id: 'synthetic-only', expected_roundtrip_ms: 100, output_latency_ms: null });
  status.textContent = 'Tín hiệu giả: 100 ms. Không phải số đo thiết bị.';
};

document.querySelector('#measure').onclick = async () => {
  if (location.hostname !== '127.0.0.1') { status.textContent = 'Mở công cụ qua 127.0.0.1 để đo.'; return; }
  setBusy(true); output.value = ''; status.textContent = 'Đang xin quyền micro, sau đó đo 5 click ngắn…';
  let stream, context, mic, worklet, mute, timer;
  const sources = [];
  try {
    // Không deviceId/setSinkId: giữ thiết bị mặc định hiện tại, không đổi cấu hình hệ thống.
    stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false }, video: false });
    context = new AudioContext(); await context.resume();
    await context.audioWorklet.addModule('./capture-worklet.js');
    const rate = context.sampleRate, reference = makeClick(rate);
    mic = context.createMediaStreamSource(stream);
    worklet = new AudioWorkletNode(context, 'click-capture');
    mute = context.createGain(); mute.gain.value = 0;
    mic.connect(worklet).connect(mute).connect(context.destination);
    const buffer = context.createBuffer(1, reference.length, rate); buffer.copyToChannel(reference, 0);
    const clicks = [];
    for (let i = 0; i < 5; i++) {
      status.textContent = `Đang đo click ${i + 1}/5. Giữ yên vị trí loa và micro…`;
      const when = context.currentTime + .5, scheduledFrame = Math.round(when * rate);
      const startFrame = scheduledFrame - Math.round(.2 * rate), endFrame = scheduledFrame + Math.round(1.6 * rate);
      const captured = new Promise((resolve, reject) => {
        timer = setTimeout(() => reject(new Error('capture_timeout')), 6000);
        worklet.port.onmessage = ({ data }) => { if (data.type === 'capture') resolve(data); };
      });
      worklet.port.postMessage({ type: 'arm', startFrame, endFrame });
      const source = context.createBufferSource(); sources.push(source);
      source.buffer = buffer; source.connect(context.destination); source.start(when);
      const capture = await captured; clearTimeout(timer);
      if (capture.copied !== capture.samples.length) throw new Error('capture_gap');
      clicks.push(findClick(capture.samples, reference, { sampleRate: rate, captureStartFrame: capture.startFrame, scheduledFrame }));
      source.disconnect();
    }
    const result = summarizeClicks(clicks);
    const settings = stream.getAudioTracks()[0].getSettings();
    show({ ...result, schema_version: 1, mode: 'device_calibration', device_id: document.querySelector('#device').value.trim() || 'anonymous-device',
      measured_at: new Date().toISOString(), sample_rate: rate, clock: 'single_AudioContext_currentFrame',
      roundtrip_ms: result.device_roundtrip_ms, output_latency_ms: null, input_latency_ms: null,
      browser_output_latency_ms: ms(context.outputLatency), browser_base_latency_ms: ms(context.baseLatency),
      requested_processing: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
      actual_processing: { echoCancellation: settings.echoCancellation ?? null, noiseSuppression: settings.noiseSuppression ?? null, autoGainControl: settings.autoGainControl ?? null },
      conditions_match_session: null, acceptance: 'unassessed',
      click_duration_ms: 40,
      note: 'Trung vị ít nhất 3 trong 5 click có PSR≥8 và tương quan≥0,15; nền gần0 không hợp lệ. Yêu cầu AEC/NS/AGC tắt; stddev tổng thể, spread max−min. Cần đối chiếu processing phiên. Không suy inputLatency từ baseLatency.' });
    status.textContent = result.device_roundtrip_ms === null
      ? result.reason === 'weak_match' ? 'Click khớp yếu: tăng loa một nấc rồi đo lại (bạn tự chỉnh). Chưa có số đo hợp lệ.'
        : 'Chưa nhận ra đủ 3 click rõ. Không có số đo hợp lệ.'
      : `Đã đo roundtrip trung vị ${result.device_roundtrip_ms.toFixed(2)} ms; độ lệch chuẩn ${result.stddev_ms.toFixed(2)} ms, khoảng min–max ${result.spread_ms.toFixed(2)} ms. Kiểm tra processing trước khi dùng.`;
  } catch {
    status.textContent = 'Chưa đo được: kiểm tra quyền micro hoặc tín hiệu. Không ghi số 0 thay cho dữ liệu thiếu.';
    show({ mode: 'device_calibration', device_roundtrip_ms: null, output_latency_ms: null, status: 'unavailable' });
  } finally {
    clearTimeout(timer);
    for (const source of sources) { try { source.stop(); } catch {} }
    for (const node of [...sources, mic, worklet, mute]) { try { node?.disconnect(); } catch {} }
    stream?.getTracks().forEach(t => t.stop());
    if (context) { try { await context.close(); } catch {} }
    setBusy(false);
  }
};
