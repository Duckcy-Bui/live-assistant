import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { makePlan, readPcmWav, auditMoney, auditPass, memoryTrend, workerSocketPath } from '../soak_core.mjs';
import { parseArgs, dependenciesReady, preload } from '../soak_g2.mjs';
import { auditAudio, audioAuditPass } from '../soak_core.mjs';
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';

test('audio cùng turn1 của hai phiên không che lỗi mất âm sau restart', () => {
  const rows = [{session_id:'old',turn:1,sentences_total:2,sentences_played:2},
    {session_id:'new',turn:1,sentences_total:2,sentences_played:0}];
  const audit = auditAudio(rows,'new');
  assert.deepEqual(audit.incomplete,['new:1']);
  assert.equal(audioAuditPass(audit),false);
  rows[1].sentences_played=2;
  assert.equal(audioAuditPass(auditAudio(rows,'new')),true);
});
test('thiếu số, lượt không câu, hoặc thiếu phiên sau restart không được coi đạt', () => {
  for (const counts of [[null,null],[0,0],[2,1]]) {
    assert.equal(audioAuditPass(auditAudio([{session_id:'new',turn:1,
      sentences_total:counts[0],sentences_played:counts[1]}],'new')),false);
  }
  assert.equal(audioAuditPass(auditAudio([],'new')),false);
});
test('turn bị ngắt có chủ đích không che hoặc thay bằng chứng phiên sau restart', () => {
  const rows=[{session_id:'old',turn:4,interrupted:true,sentences_total:3,sentences_played:0},
    {session_id:'new',turn:1,sentences_total:1,sentences_played:1}];
  assert.equal(audioAuditPass(auditAudio(rows,'new')),true);
  assert.equal(audioAuditPass(auditAudio(rows.slice(0,1),'new')),false);
});
test('artifact soak3 bất biến trượt chốt audio mới với đủ37lượt không ACK', () => {
  const path=new URL('../results/t5.20-run3/final-report.json.gz',import.meta.url);
  const r=JSON.parse(gunzipSync(readFileSync(path)));
  const sid=r.actions.find((a)=>a.type==='server_restart').after_session;
  const audit=auditAudio(r.final_page.done,sid);
  assert.equal(r.status,'COMPLETED_REVIEW_REQUIRED'); // giữ nguyên bằng chứng cũ
  assert.equal(audit.incomplete.length,37);
  assert.equal(audioAuditPass(audit),false);
});

const hash = (b) => createHash('sha256').update(b).digest('hex');
function wav(rate = 16000) {
  const b = Buffer.alloc(48);
  b.write('RIFF'); b.writeUInt32LE(40, 4); b.write('WAVEfmt ', 8);
  b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22);
  b.writeUInt32LE(rate, 24); b.writeUInt32LE(rate * 2, 28); b.writeUInt16LE(2, 32);
  b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(4, 40); b.writeInt16LE(-1234, 44);
  return b;
}
const done = [{ session_id: 'a', turn: 1, at_ms: 1000 }, { session_id: 'b', turn: 1, at_ms: 2000 }];
const snapshot = () => ({ dom_rows: done.map((r) => ({ ...r })), money: { dongs: done.map((r) => ({ ...r,
  last: { llm_vnd: 0, tts_vnd: 0, total_vnd: 0, credit_usd: 0, completed: true } })) } });

test('plan không cho rút ngắn 60 phút, chưa phải số đo runtime', () => {
  for (const duration of [0, 3599, NaN, Infinity]) assert.throws(() => makePlan(duration));
  const p = makePlan(); assert.equal(p.duration_s, 3600); assert.equal(p.acceptance, 'UNRUN');
  assert.equal(p.shop_usage_gets, 0); assert.equal(p.paid_api_calls, 0);
  assert.deepEqual(p.faults.map((x) => x.at_s), [600, 1200, 1800, 2400]);
});
test('execute cần grant và revision, plan không spawn khi import', () => {
  assert.equal(parseArgs([]).execute, false);
  assert.throws(() => parseArgs(['--execute']));
  assert.throws(() => parseArgs(['--duration-s', '1']));
  assert.throws(() => parseArgs(['--port', '0']));
  assert.throws(() => parseArgs(['--brain', 'real']));
  assert.equal(parseArgs(['--execute', '--gpu-grant', 'fresh', '--run-dir', 'out', '--server-revision', 'rev']).execute, true);
});
test('tất cả dependency phải done; chỉ có chữ trong mô tả chưa đủ', () => {
  const rows = makePlan().dependencies.map((id) => `| ${id} | done trong mô tả | qa | test | done (hash) |`);
  assert.equal(dependenciesReady(rows.join('\n')), true);
  assert.equal(dependenciesReady(rows.slice(0, -1).join('\n')), false);
  assert.equal(dependenciesReady(rows.join('\n').replace('done (hash)', 'review')), false);
});
test('WAV trả PCM đã bỏ header, giữ dấu s16le', () => {
  const b = wav(); const pcm = readPcmWav(b, hash(b));
  assert.equal(pcm.length, 4); assert.equal(pcm.readInt16LE(0), -1234);
});
for (const variant of ['hash', 'rate', 'truncated', 'stereo']) test(`WAV fail closed: ${variant}`, () => {
  const b = variant === 'rate' ? wav(24000) : wav();
  if (variant === 'truncated') b.writeUInt32LE(100, 40);
  if (variant === 'stereo') b.writeUInt16LE(2, 22);
  assert.throws(() => readPcmWav(b, variant === 'hash' ? '0'.repeat(64) : hash(b)));
});
test('turn=1 hai phiên là hai dòng riêng, done lặp không nhân số dòng', () => {
  const a = auditMoney(snapshot(), [...done, done[0]], 6000);
  assert.equal(a.expected, 2); assert.equal(auditPass(a), true);
});
test('tiền muộn có grace, sau đó thiếu DOM/hook phải bị bắt', () => {
  assert.equal(auditPass(auditMoney({}, done, 2100)), true);
  const a = auditMoney({}, done, 6000);
  assert.deepEqual(a.missing_dom, ['a:1', 'b:1']); assert.equal(auditPass(a), false);
});
for (const kind of ['dom', 'hook']) test(`bắt dòng trùng ${kind}`, () => {
  const s = snapshot(); const rows = kind === 'dom' ? s.dom_rows : s.money.dongs;
  rows.push(rows[0]); assert.equal(auditPass(auditMoney(s, done, 6000)), false);
});
for (const [name, mutate] of [
  ['pending', (r) => { r.last = null; }],
  ['unfinished', (r) => { r.last.completed = false; }],
  ['missing', (r) => { delete r.last.total_vnd; }],
  ['nan', (r) => { r.last.llm_vnd = NaN; }],
  ['nonzero', (r) => { r.last.tts_vnd = 0.01; }],
]) test(`bảng tiền không được đạt với ${name}`, () => {
  const s = snapshot(); mutate(s.money.dongs[0]); assert.equal(auditPass(auditMoney(s, done, 6000)), false);
});
test('trend bỏ warmup, không biến thiếu mẫu thành zero', () => {
  assert.equal(memoryTrend([], 'rss').status, 'UNMEASURED');
  assert.deepEqual(memoryTrend([{ elapsed_s: 0, rss: 999 }, { elapsed_s: 600, rss: 100 },
    { elapsed_s: 700, rss: 105 }], 'rss'), { status: 'MEASURED', count: 2, first: 100, last: 105, min: 100, max: 105, delta: 5 });
});
test('preload ghi đúng session từ welcome, không lưu chữ hội thoại', async () => {
  class Socket {
    listeners = {}; readyState = 1;
    addEventListener(k, f) { this.listeners[k] = f; }
    emit(m) { this.listeners.message({ data: JSON.stringify(m) }); }
    close(code) { this.code = code; }
  }
  globalThis.window = { WebSocket: Socket, MediaStreamAudioDestinationNode: class {} };
  globalThis.document = { visibilityState: 'hidden' };
  try {
    preload(); const ws = new window.WebSocket('ws://127.0.0.1');
    ws.emit({ type: 'welcome', session_id: 'a', resumed: true });
    ws.emit({ type: 'assistant_done', turn: 7, text: 'không lưu chữ' });
    assert.equal(window.__qaSoak.done[0].session_id, 'a');
    assert.equal(window.__qaSoak.done[0].visibility, 'hidden');
    assert.equal(JSON.stringify(window.__qaSoak.done).includes('không lưu chữ'), false);
    assert.equal(window.__qaSoak.cutWs(), true); assert.equal(ws.code, 4008);
  } finally { delete globalThis.window; delete globalThis.document; }
});


test('biến thể VieNeu cần T4.40, không cho TTS shop thật', () => {
  const plan = makePlan(3600, 'vieneu');
  assert.equal(plan.tts, 'vieneu_local+shop_guard+piper');
  assert.equal(plan.dependencies.includes('T4.40'), true);
  assert.throws(() => makePlan(3600, 'openai'));
  assert.equal(parseArgs(['--tts-mode', 'vieneu']).ttsMode, 'vieneu');
  assert.throws(() => parseArgs(['--tts-mode', 'openai']));
  const rows = makePlan().dependencies.map((id) => `| ${id} | qa | test | done |`).join('\n');
  assert.equal(dependenciesReady(rows, 'vieneu'), false);
  assert.equal(dependenciesReady(rows + '\n| T4.40 | qa | test | done |', 'vieneu'), true);
});


test('socket giới hạn107byte, tính UTF8 thay vì số ký tự', () => {
  assert.equal(Buffer.byteLength(workerSocketPath('/' + 'x'.repeat(99))), 107);
  assert.throws(() => workerSocketPath('/' + 'x'.repeat(100)));
  assert.throws(() => workerSocketPath('/' + 'é'.repeat(50)));
});

test('Player thật ở chế độ tắt tiếng vẫn chờ hết audio mới ACK end', async () => {
  const { Player } = await import('../../web/player.js');
  const names = ['AudioContext', 'GainNode', 'AudioBuffer', 'AudioBufferSourceNode', 'setTimeout'];
  const original = Object.fromEntries(names.map((name) => [name, globalThis[name]]));
  const timers = [], sources = [], events = [];
  class Context { currentTime = 0; state = 'running'; destination = {}; }
  globalThis.AudioContext = Context;
  globalThis.GainNode = class { constructor(_c, opts) { assert.equal(opts.gain, 0); } connect() {} };
  globalThis.AudioBuffer = class {
    constructor(opts) { this.duration = opts.length / opts.sampleRate; this.samples = new Float32Array(opts.length); }
    getChannelData() { return this.samples; }
  };
  globalThis.AudioBufferSourceNode = class { constructor() { sources.push(this); } connect() {} start() {} };
  globalThis.setTimeout = (fn) => { timers.push(fn); return 1; };
  try {
    const player = new Player({ tatTieng: true, baoTrangThai: (msg) => events.push(msg) });
    player.batDauCau(1, 0, 24000);
    player.goi({ turn: 1, seg: 0, rate: 24000, pcm: new Int16Array(24000) });
    player.ketThucCau(1, 0); // nhận tts_end trong khi clock AudioContext chưa chạy hết.
    assert.equal(events.length, 0);
    player.ctx.currentTime = 0.02; timers.forEach((fn) => fn());
    assert.deepEqual(events.map((e) => e.state), ['start']);
    player.ctx.currentTime = 1.0; sources[0].onended();
    assert.deepEqual(events.map((e) => e.state), ['start']);
    player.ctx.currentTime = 1.02; sources[0].onended();
    assert.deepEqual(events.map((e) => e.state), ['start', 'end']);
    assert.equal(events.at(-1).played_ms, 1000);
  } finally {
    for (const name of names) {
      if (original[name] === undefined) delete globalThis[name]; else globalThis[name] = original[name];
    }
  }
});
