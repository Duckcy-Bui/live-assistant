// T5.41: hàm thuần, không browser/network/model. Không xem ACK giả là âm thanh đã tắt.
export function bargePlan() {
  return { status: 'PREPARED_NOT_RUN', paid_api_calls: 0,
    path: 'AUDIO_IN -> Silero VAD thật -> VoiceSession/SpeechStream -> tts_stop -> Player thật -> stopped',
    positive_trials: 12, foreground: 6, background: 6, silence_controls: 2,
    runtime_target_ms: 500, page_target_ms: 50, input_packet_ms: 20, requires_timing: 'T5.48',
    needs: 'GO GPU+Firefox riêng; soak_server real voice, fake brain/TTS, mạng ngoài bị chặn',
    acoustic_acceptance: 'UNRUN; Firefox muted không đo đuôi loa/độ trễ thiết bị' };
}

const number = (v) => typeof v === 'number' && Number.isFinite(v);

export function bargeSummary(rows) {
  const positives=rows.filter(r=>r.kind==='speech'),controls=rows.filter(r=>r.kind==='silence');
  const percentile=(values,p)=>{
    if(!values.length)return null;
    const sorted=[...values].sort((a,b)=>a-b),n=sorted.length;
    return p===.5&&n%2===0?(sorted[n/2-1]+sorted[n/2])/2:sorted[Math.ceil(n*p)-1];
  };
  const group=values=>{
    const eligible=values.filter(r=>r.assessment?.reasons?.length===0);
    const times=eligible.map(r=>r.assessment.runtime_ms).filter(number);
    const pages=eligible.map(r=>r.assessment.page_ms).filter(number);
    return {count:values.length,eligible:eligible.length,excluded_ids:values.filter(r=>!eligible.includes(r)).map(r=>r.id),
      runtime_estimated_ms:{p50:percentile(times,.5),p90:percentile(times,.9),max:times.length?Math.max(...times):null},
      page_ms:{p50:percentile(pages,.5),p90:percentile(pages,.9)},
      raw_over_500_ids:values.filter(r=>r.assessment?.runtime_ms>500).map(r=>r.id),
      uncertain_ids:eligible.filter(r=>r.assessment.runtime_within_500ms===null).map(r=>r.id)};
  };
  return {positive:group(positives),foreground:group(positives.filter(r=>r.visibility==='visible')),
    background:group(positives.filter(r=>r.visibility==='hidden')),
    controls:{count:controls.length,ok:controls.filter(r=>r.assessment?.control_ok===true).length},
    all_estimated_within_500ms:positives.length===12&&positives.every(r=>r.assessment?.runtime_within_500ms===true),
    quantile_method:'p50 median; p90 nearest-rank; excluded counted separately',acoustic_acceptance:'UNRUN'};
}

export function assessBarge(row) {
  const result = { id: row.id, kind: row.kind, mode: 'real_path_controlled_fixture',
    runtime_ms: null, page_ms: null, runtime_within_500ms: null, page_within_50ms: null,
    acoustic_stop_ms: null, acoustic_acceptance: 'UNRUN', reasons: [] };
  if (row.kind === 'silence') {
    result.control_ok = !row.error && row.audio_playing_at_arm === true && row.barge_in_enabled === true &&
      !row.first_voice_packet && !row.stop && !row.stopped && !row.vad && row.audio_still_playing === true;
    return result;
  }
  const { first_voice_packet: first, stop, stopped, vad, timing } = row;
  for (const [name, ok] of Object.entries({ full_duplex: row.barge_in_enabled === true,
    no_runner_error: !row.error,
    audio_playing_at_arm: row.audio_playing_at_arm === true, first_voice_packet: !!first,
    matching_turn: stop?.turn === row.target_turn && stopped?.turn === row.target_turn,
    barge_reason: stop?.reason === 'barge_in', real_vad: vad?.barge_in === true && vad.prev_state === 'speaking',
    source_stop: Array.isArray(row.source_stops) && row.source_stops.some((s) =>
      s.at_perf_ms >= stop?.received_perf_ms && s.at_perf_ms <= stopped?.send_perf_ms),
    was_audible: number(stopped?.played_ms) && stopped.played_ms > 0,
    timing_turn: timing?.turn === row.target_turn && timing?.reason === 'barge_in',
    playing_nodes: Number.isInteger(timing?.playing_nodes_at_stop) && timing.playing_nodes_at_stop > 0,
    graph_silent: timing?.silent_method === 'onended' })) {
    if (!ok) result.reasons.push(name);
  }
  if (!first || !stop || !stopped || ![first.send_perf_ms, first.packet_ms, first.sample_offset_ms,
      stop.received_perf_ms, stopped.send_perf_ms].every(number) ||
      first.packet_ms !== 20 || first.sample_offset_ms < 0 || first.sample_offset_ms >= 20) {
    result.reasons.push('missing_or_invalid_clock'); return result;
  }
  const onset = first.send_perf_ms-first.packet_ms+first.sample_offset_ms;
  result.ack_ms = stopped.send_perf_ms-onset;
  result.page_ack_ms = stopped.send_perf_ms-stop.received_perf_ms;
  if (result.ack_ms < 0 || result.page_ack_ms < 0) result.reasons.push('inverted_clock');
  if (timing?.silent_method === 'onended' && [timing.rx_perf_ms, timing.silent_perf_ms].every(number)) {
    result.page_ms = timing.silent_perf_ms-timing.rx_perf_ms;
    result.graph_stop_ms = timing.silent_perf_ms-onset;
    if (result.page_ms < 0 || result.graph_stop_ms < 0 ||
        Math.abs(timing.rx_perf_ms-stop.received_perf_ms)>10) result.reasons.push('inconsistent_timing');
  } else result.reasons.push('missing_silent_clock');
  if (number(timing?.output_latency_ms) && timing.output_latency_ms >= 0 && number(result.graph_stop_ms)) {
    result.runtime_ms = result.graph_stop_ms+timing.output_latency_ms;
    result.runtime_basis = 'ESTIMATED: onended + outputLatency, cùng performance clock';
  } else result.reasons.push('missing_output_latency');
  result.uncertainty_ms = 22; // gói20ms + làm tròn clock trang2ms, không trừ để ép đạt
  if (!result.reasons.length) {
    const runtime = result.runtime_ms, page = result.page_ms;
    result.runtime_within_500ms = runtime+22 <= 500 ? true : runtime-22 > 500 ? false : null;
    result.page_within_50ms = page+2 <= 50 ? true : page-2 > 50 ? false : null;
  }
  if ([vad?.detected_server_ms, stop.server_ms].every(number))
    result.vad_to_stop_server_ms = stop.server_ms-vad.detected_server_ms;
  if ([first.header_t_ms, row.server_offset_ms, vad?.detected_server_ms].every(number))
    result.input_to_vad_ms = vad.detected_server_ms-(first.header_t_ms-first.packet_ms+first.sample_offset_ms+row.server_offset_ms);
  if ([first.header_t_ms, row.server_offset_ms, timing?.audible_silent_t_ms].every(number)) {
    // timing là tin trang thô; server log đã quy đổi thì KHÔNG cộng offset lần hai.
    result.onset_server_ms = first.header_t_ms-first.packet_ms+first.sample_offset_ms+row.server_offset_ms;
    result.audible_silent_server_ms = timing.audible_silent_t_ms+row.server_offset_ms;
    result.runtime_epoch_estimated_ms = result.audible_silent_server_ms-result.onset_server_ms;
  }
  return result;
}

// Cài trước app.js; chỉ metadata/đếm mẫu, không lưu PCM hoặc text hội thoại.
export function preloadBarge() {
  const q = window.__qaBarge = { sockets: [], events: [], source_stops: [], sink: null, trial: null };
  const NativeSocket = window.WebSocket;
  window.WebSocket = class extends NativeSocket {
    constructor(...args) {
      super(...args); q.sockets.push(this);
      this.addEventListener('message', ({ data }) => {
        if (typeof data !== 'string') return;
        let m; try { m = JSON.parse(data); } catch { return; }
        if (m.type === 'welcome') { q.session_id = m.session_id;q.barge_in=m.features?.barge_in===true; }
        if (m.type === 'audio_device') q.barge_in=m.barge_in===true;
        if (['tts_stop','state','audio_device'].includes(m.type)) {
          const event = { type:m.type,turn:m.turn,state:m.state,reason:m.reason,server_ms:m.t_ms,
            barge_in:m.barge_in,half_duplex:m.half_duplex,received_perf_ms:performance.now() };
          q.events.push(event);
          if (q.trial && m.type === 'tts_stop' && m.turn === q.trial.target_turn) q.trial.stop = event;
        }
      });
    }
    send(data) {
      const at = performance.now();
      if (typeof data === 'string') {
        let m; try { m = JSON.parse(data); } catch { return super.send(data); }
        if (m.type === 'tts_state') {
          const event = { ...m, send_perf_ms:at };
          q.events.push(event);
          if (m.state === 'start') q.last_start = event;
          if (q.trial && m.state === 'stopped' && m.turn === q.trial.target_turn) {
            (q.trial.stopped_events??=[]).push(event);
            // Một stop có thể ACK nhiều seg; seg chỉ xếp hàng không được đè seg đã kêu.
            if (!q.trial.stopped || (!(q.trial.stopped.played_ms>0) && m.played_ms>0)) q.trial.stopped = event;
          }
        }
        if (m.type === 'tts_stop_timing' && q.trial && m.turn === q.trial.target_turn)
          q.trial.timing = { ...m };
      } else if (q.trial && !q.trial.first_voice_packet && data instanceof ArrayBuffer) {
        const dv = new DataView(data);
        if (data.byteLength === 656 && dv.getUint8(0) === 1) {
          let energy=0, first=-1;
          for (let i=0;i<320;i++) { const v=dv.getInt16(16+2*i,true)/32768; energy+=v*v; if(first<0&&Math.abs(v)>.01)first=i; }
          if (first>=0 && Math.sqrt(energy/320)>.006)
            q.trial.first_voice_packet={send_perf_ms:at,packet_ms:20,sample_offset_ms:first/16,
              seq:dv.getUint32(4,true),header_t_ms:dv.getFloat64(8,true)};
        }
      }
      return super.send(data);
    }
  };
  const NativeSource=window.AudioBufferSourceNode;
  window.AudioBufferSourceNode=class extends NativeSource {
    stop(...args) { const at=performance.now(),result=super.stop(...args);
      if(q.trial)q.source_stops.push({at_perf_ms:at}); return result; }
  };
  const NativeDestination=window.MediaStreamAudioDestinationNode;
  window.MediaStreamAudioDestinationNode=class extends NativeDestination {
    constructor(ctx,opts) { super(ctx,opts);q.sink={ctx,node:this}; }
  };
  q.play=async(base64,silence=false)=>{
    if(!q.sink)throw new Error('Chưa có nguồn fixture');
    const {ctx,node}=q.sink,raw=Uint8Array.from(atob(base64),c=>c.charCodeAt(0)),dv=new DataView(raw.buffer);
    const n=Math.min(raw.length/2,16000),buffer=ctx.createBuffer(1,n,16000),values=buffer.getChannelData(0);
    for(let i=0;i<n;i++)values[i]=silence?0:dv.getInt16(i*2,true)/32768;
    const source=ctx.createBufferSource();source.buffer=buffer;source.connect(node);
    await ctx.resume();source.start();q.input_source=source;
  };
}
