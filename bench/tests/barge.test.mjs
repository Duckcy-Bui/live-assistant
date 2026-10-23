import test from 'node:test';
import assert from 'node:assert/strict';
import { assessBarge, bargePlan } from '../barge_core.mjs';
import { parseArgs, validateProbe } from '../barge_runner.mjs';
const row=()=>({id:'fixture',kind:'speech',barge_in_enabled:true,audio_playing_at_arm:true,target_turn:13,
  first_voice_packet:{send_perf_ms:1000,packet_ms:20,sample_offset_ms:5,header_t_ms:10000},
  stop:{turn:13,reason:'barge_in',received_perf_ms:1300,server_ms:10301},
  stopped:{turn:13,send_perf_ms:1301,played_ms:250},source_stops:[{at_perf_ms:1300.5}],
  vad:{barge_in:true,prev_state:'speaking',detected_server_ms:10290},server_offset_ms:20,
  timing:{turn:13,reason:'barge_in',playing_nodes_at_stop:1,rx_perf_ms:1300,silent_perf_ms:1310,
    silent_t_ms:10310,audible_silent_t_ms:10340,silent_method:'onended',output_latency_ms:30}});
test('dùng onended + outputLatency, không coi ACK là lúc im',()=>{
  const r=assessBarge(row());assert.equal(r.ack_ms,316);assert.equal(r.graph_stop_ms,325);
  assert.equal(r.runtime_ms,355);assert.equal(r.page_ms,10);assert.equal(r.runtime_within_500ms,true);
  assert.equal(r.acoustic_acceptance,'UNRUN');assert.equal(r.acoustic_stop_ms,null);
  assert.equal(r.runtime_epoch_estimated_ms,355);
});
test('thiếu outputLatency giữ null, không dùng baseLatency thế chỗ',()=>{
  const x=row();x.timing.output_latency_ms=null;x.timing.base_latency_ms=1;
  const r=assessBarge(x);assert.equal(r.runtime_ms,null);assert.equal(r.runtime_within_500ms,null);
});
test('timeout và chỉ xoá hàng đợi không đạt',()=>{
  for(const method of ['timeout','not_playing']){const x=row();x.timing.silent_method=method;
    if(method==='not_playing')x.timing.playing_nodes_at_stop=0;
    const r=assessBarge(x);assert.equal(r.runtime_within_500ms,null);assert.equal(r.runtime_ms,null);}
});
test('không bỏ các ca quá500ms hoặc biên không chắc',()=>{
  const x=row();x.timing.silent_perf_ms=1475;assert.equal(assessBarge(x).runtime_within_500ms,null);
  x.timing.silent_perf_ms=1550;assert.equal(assessBarge(x).runtime_within_500ms,false);
});
test('nhầm lượt, stop do button, không có VAD thật, half-duplex không được đánh đạt',()=>{
  for(const mutate of [x=>x.stop.turn=14,x=>x.stop.reason='button',x=>x.vad=null,
    x=>x.barge_in_enabled=false,x=>x.error='fixture_error',x=>x.stopped.played_ms=0,x=>x.source_stops=[]]){
    const x=row();mutate(x);assert.equal(assessBarge(x).runtime_within_500ms,null);
  }
});
test('mốc đảo hoặc L30 packet sai không nhận',()=>{
  const x=row();x.first_voice_packet.packet_ms=0;assert.equal(assessBarge(x).runtime_ms,null);
  const y=row();y.timing.silent_perf_ms=1290;assert.equal(assessBarge(y).runtime_within_500ms,null);
});
test('background callback muộn giữ số thô, không ép đạt bằng ACK nhanh',()=>{
  const x=row();x.visibility='hidden';x.timing.silent_perf_ms=2000;
  const r=assessBarge(x);assert.equal(r.page_ack_ms,1);assert.equal(r.page_ms,700);
  assert.equal(r.runtime_within_500ms,false);
});
test('control im lặng phải còn phát và không VAD/stop',()=>{
  const x={kind:'silence',audio_still_playing:true,audio_playing_at_arm:true,barge_in_enabled:true};assert.equal(assessBarge(x).control_ok,true);
  x.vad={barge_in:true};assert.equal(assessBarge(x).control_ok,false);
});
test('plan/import không spawn, execute cần grant mới và cổng hợp lệ',()=>{
  assert.equal(bargePlan().positive_trials,12);assert.equal(parseArgs([]).execute,false);
  assert.throws(()=>parseArgs(['--execute']));assert.throws(()=>parseArgs(['--port','0']));
  assert.throws(()=>parseArgs(['--api-real']));
});
test('từ chối server có brain/TTS thật, sai pin hoặc shopguard đã gọi',()=>{
  const m={probe:{brain:'fake',voice:'real',vad:'silero_onnx_cpu',tts_mode:'fake',source_revision:'pin'},guard:{calls:0},tts:{nonzero_cost:0}};
  validateProbe(m,'pin');assert.throws(()=>validateProbe(m,'other'));
  m.probe.brain='real';assert.throws(()=>validateProbe(m,'pin'));m.probe.brain='fake';
  m.guard.calls=1;assert.throws(()=>validateProbe(m,'pin'));
});

test('preload ghi timing nguyên tên, giữ ACK đã kêu khi có seg queued, node stop lỗi không tính',async()=>{
  const {runInNewContext}=await import('node:vm');
  const {preloadBarge}=await import('../barge_core.mjs');
  class Socket {
    constructor(){this.listeners={};this.sent=[];}
    addEventListener(type,fn){this.listeners[type]=fn;}
    send(data){this.sent.push(data);}
  }
  class Source {stop(fail){if(fail)throw Error('fixture stop fails');}}
  const window={WebSocket:Socket,AudioBufferSourceNode:Source,MediaStreamAudioDestinationNode:class{}};
  runInNewContext(`(${preloadBarge.toString()})()`,{window,performance:{now:()=>100},ArrayBuffer,DataView});
  const ws=new window.WebSocket();ws.listeners.message({data:JSON.stringify({type:'welcome',session_id:'fixture',features:{barge_in:true}})});
  const q=window.__qaBarge;assert.equal(q.barge_in,true);q.trial={target_turn:13};
  ws.send(JSON.stringify({type:'tts_state',turn:13,seg:0,state:'stopped',played_ms:100}));
  ws.send(JSON.stringify({type:'tts_state',turn:13,seg:1,state:'stopped',played_ms:0}));
  assert.equal(q.trial.stopped.played_ms,100);assert.equal(q.trial.stopped_events.length,2);
  const message={type:'tts_stop_timing',turn:13,seg:0,playing_nodes_at_stop:1,silent_method:'onended',silent_perf_ms:120};
  ws.send(JSON.stringify(message));assert.equal(q.trial.timing.silent_perf_ms,120);assert.equal(ws.sent.length,3);
  const node=new window.AudioBufferSourceNode();assert.throws(()=>node.stop(true));assert.equal(q.source_stops.length,0);
  node.stop();assert.equal(q.source_stops.length,1);
  const packet=new ArrayBuffer(656),dv=new DataView(packet);dv.setUint8(0,1);dv.setUint32(4,42,true);dv.setFloat64(8,9999,true);
  ws.send(packet);assert.equal(q.trial.first_voice_packet,undefined); // silence
  dv.setInt16(16+10*2,30000,true);ws.send(packet);
  assert.equal(q.trial.first_voice_packet.header_t_ms,9999);
  assert.equal(q.trial.first_voice_packet.sample_offset_ms,10/16);
});

test('summary giữ ca thiếu/âm quá ngưỡng, p90 nearest rank, tách background và control',async()=>{
  const {bargeSummary}=await import('../barge_core.mjs');
  const a=row();a.visibility='visible';a.assessment=assessBarge(a);
  const b=row();b.id='slow';b.visibility='hidden';b.timing.silent_perf_ms=1800;b.assessment=assessBarge(b);
  const c=row();c.id='missing';c.visibility='hidden';c.timing.output_latency_ms=null;c.assessment=assessBarge(c);
  const r=bargeSummary([a,b,c,{kind:'silence',assessment:{control_ok:true}}]);
  assert.equal(r.positive.count,3);assert.equal(r.positive.eligible,2);
  assert.equal(r.positive.runtime_estimated_ms.p90,845);
  assert.deepEqual(r.positive.raw_over_500_ids,['slow']);assert.deepEqual(r.positive.excluded_ids,['missing']);
  assert.equal(r.controls.ok,1);assert.equal(r.all_estimated_within_500ms,false);
  assert.equal(r.acoustic_acceptance,'UNRUN');
});
