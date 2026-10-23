// Player (web/player.js) với AudioContext giả: tái hiện lỗi soak 3 (L-34) — sau khi máy chủ khởi động lại, phiên mới
// đếm turn lại từ 1 nhưng Player còn giữ daDungDen của phiên cũ nên bỏ audio mọi lượt ≤ turn cũ.
import { test } from 'node:test';
import assert from 'node:assert/strict';

// --- Web Audio giả: đủ cho Player (thời gian chạy tay qua dongHo.t) ---
const dongHo = { t: 0 };
class GainNode { constructor() { this.gain = {}; } connect(x) { return x; } }
class AudioBuffer {
  constructor({ length, sampleRate }) { this.length = length; this.sampleRate = sampleRate; this.duration = length / sampleRate; this.k = new Float32Array(length); }
  getChannelData() { return this.k; }
}
const nguonDangChay = new Set();
const nguonDaStop = [];                 // T5.48: node đã bị stop(); test tự gọi onended như luồng audio thật
class AudioBufferSourceNode {
  constructor(_ctx, { buffer }) { this.buffer = buffer; this.onended = null; }
  connect(x) { return x; }
  start(luc) { this.het = luc + this.buffer.duration; nguonDangChay.add(this); }
  stop() { nguonDangChay.delete(this); nguonDaStop.push(this); }
}
class AudioContext {
  constructor() { this.state = 'running'; this.destination = {}; this.sampleRate = 48000; }
  get currentTime() { return dongHo.t; }
  resume() {}
}
Object.assign(globalThis, { AudioContext, GainNode, AudioBuffer, AudioBufferSourceNode });

const { Player } = await import('../player.js');

// Chạy thời gian tới t: kết thúc các nguồn đã hết, gọi onended (Player báo `end`).
function chayToi(t) {
  dongHo.t = t;
  for (const n of [...nguonDangChay]) if (n.het <= t) { nguonDangChay.delete(n); n.onended?.(); }
}

function phatLuot(p, turn) {
  p.batDauCau(turn, 0, 24000);
  p.goi({ turn, seg: 0, rate: 24000, pcm: new Int16Array(4800) });   // 0,2 s
  p.ketThucCau(turn, 0);
  chayToi(dongHo.t + 0.5);
}

test('L-34: sau khi phiên mới bắt đầu (máy chủ khởi động lại), turn 1..40 đều được phát', async () => {
  const bao = [];
  const p = new Player({ baoTrangThai: (m) => bao.push(m) });
  for (let t = 1; t <= 37; t++) phatLuot(p, t);
  p.dung();                    // mất kết nối: dừng hết (daDungDen = 37)
  p.datLai();                  // welcome của phiên mới (resumed=false, session_id khác)
  bao.length = 0;
  for (let t = 1; t <= 40; t++) phatLuot(p, t);
  await new Promise((ok) => setTimeout(ok, 20));   // các setTimeout báo `start`
  const daPhat = new Set(bao.filter((m) => m.state === 'end').map((m) => m.turn));
  const batDau = new Set(bao.filter((m) => m.state === 'start').map((m) => m.turn));
  const thieu = [...Array(40).keys()].map((i) => i + 1).filter((t) => !daPhat.has(t) || !batDau.has(t));
  assert.deepEqual(thieu, [], `lượt không phát: ${thieu}`);
});

test('cùng phiên: dừng lượt cũ vẫn bỏ gói đến muộn của lượt đó', () => {
  const bao = [];
  const p = new Player({ baoTrangThai: (m) => bao.push(m) });
  phatLuot(p, 5);
  p.dung(6);                   // hủy lượt 6 trở xuống
  p.goi({ turn: 6, seg: 1, rate: 24000, pcm: new Int16Array(4800) });   // gói muộn của lượt đã hủy
  assert.equal(p.cau.size, 0);
  phatLuot(p, 7);
  assert.ok(bao.some((m) => m.turn === 7 && m.state === 'end'));
});

// ---------- T5.48: mốc tiếng im khi đo nói chen (?do_noi_chen=1) ----------
import { mock } from 'node:test';

function batDauPhat(p, turn, giay = 1) {
  p.batDauCau(turn, 0, 24000);
  p.goi({ turn, seg: 0, rate: 24000, pcm: new Int16Array(24000 * giay) });
  p.ketThucCau(turn, 0);
}
const moc = (turn) => ({ turn, reason: 'barge_in', server_t_ms: 5000, rx_t_ms: 1000000, rx_perf_ms: performance.now() });

test('T5.48 không đo: dừng chỉ gửi tts_state stopped như cũ, không có tts_stop_timing', () => {
  for (const [baoDoDung, m] of [[null, moc(30)], [() => assert.fail('không được đo'), null]]) {
    const bao = [];
    const p = new Player({ baoTrangThai: (x) => bao.push(x), baoDoDung });
    batDauPhat(p, 30);
    chayToi(dongHo.t + 0.3);
    p.dung(30, m);
    assert.deepEqual(bao.map((x) => [x.state, x.turn]), [['stopped', 30]]);
    for (const n of nguonDaStop.splice(0)) n.onended?.();
    assert.deepEqual(bao.map((x) => x.state), ['stopped']);   // onended sau stop không sinh thêm tin
    p.datLai();
  }
});

test('T5.48 đang kêu: stopped gửi ngay; tts_stop_timing gửi sau onended của node bị stop, kèm ước tính loa im', () => {
  const bao = [], doDung = [];
  const p = new Player({ baoTrangThai: (x) => bao.push(x), baoDoDung: (x) => doDung.push(x) });
  p.chuanBi();
  p.ctx.outputLatency = 0.025;
  batDauPhat(p, 31);
  chayToi(dongHo.t + 0.3);
  const m = moc(31);
  p.dung(31, m);
  assert.equal(bao.at(-1).state, 'stopped');               // ACK tức thì không đổi
  assert.equal(doDung.length, 0);                          // chưa im thật cho tới onended
  const daStop = nguonDaStop.splice(0);
  assert.equal(daStop.length, 1);
  daStop[0].onended();
  assert.equal(doDung.length, 1);
  const d = doDung[0];
  assert.equal(d.type, 'tts_stop_timing');
  assert.deepEqual([d.turn, d.seg, d.reason, d.server_t_ms, d.silent_method, d.playing_nodes_at_stop], [31, 0, 'barge_in', 5000, 'onended', 1]);
  assert.ok(d.silent_perf_ms >= d.rx_perf_ms && d.stopped_sent_perf_ms >= d.rx_perf_ms && d.silent_t_ms >= d.rx_t_ms);
  assert.equal(d.audible_silent_t_ms, Math.round((d.silent_t_ms + 25) * 10) / 10);
  assert.equal(d.output_latency_ms, 25);
  daStop[0].onended();                                     // gọi lặp không gửi thêm
  assert.equal(doDung.length, 1);
  p.datLai();
});

test('T5.48 lượt chưa kêu (chỉ xoá hàng đợi): not_playing, 0 node, mốc im = lúc nhận', () => {
  const doDung = [];
  const p = new Player({ baoTrangThai: () => {}, baoDoDung: (x) => doDung.push(x) });
  batDauPhat(p, 32);                                       // lịch phát bắt đầu sau currentTime + 0,02 s
  const m = moc(32);
  p.dung(32, m);
  nguonDaStop.splice(0);
  assert.equal(doDung.length, 1);
  const d = doDung[0];
  assert.deepEqual([d.silent_method, d.playing_nodes_at_stop, d.seg, d.silent_t_ms, d.audible_silent_t_ms],
    ['not_playing', 0, null, 1000000, null]);              // fake không có outputLatency → null, không coi là 0
  p.datLai();
});

test('T5.48 không thấy onended trong 500 ms: timeout, mọi mốc im = null', () => {
  mock.timers.enable({ apis: ['setTimeout'] });
  try {
    const doDung = [];
    const p = new Player({ baoTrangThai: () => {}, baoDoDung: (x) => doDung.push(x) });
    p.chuanBi();
    p.ctx.outputLatency = 0.025;
    batDauPhat(p, 33);
    chayToi(dongHo.t + 0.3);
    p.dung(33, moc(33));
    const daStop = nguonDaStop.splice(0);
    mock.timers.tick(499);
    assert.equal(doDung.length, 0);
    mock.timers.tick(1);
    assert.equal(doDung.length, 1);
    const d = doDung[0];
    assert.deepEqual([d.silent_method, d.playing_nodes_at_stop, d.silent_t_ms, d.silent_perf_ms, d.audible_silent_t_ms],
      ['timeout', 1, null, null, null]);
    daStop[0].onended();                                   // onended muộn không gửi lần hai
    assert.equal(doDung.length, 1);
    p.datLai();
  } finally {
    mock.timers.reset();
  }
});

test('T5.48 tts_stop đến khi chưa có AudioContext (chưa phát gì, ctx null): không ném lỗi, ra not_playing', () => {
  const bao = [], doDung = [];
  const p = new Player({ baoTrangThai: (x) => bao.push(x), baoDoDung: (x) => doDung.push(x) });
  assert.equal(p.ctx, null);
  assert.doesNotThrow(() => p.dung(40, moc(40)));
  assert.equal(p.ctx, null);                               // đo không tự mở AudioContext
  assert.deepEqual(bao, []);                               // không có câu nào để báo stopped
  assert.equal(doDung.length, 1);
  const d = doDung[0];
  assert.deepEqual([d.turn, d.seg, d.silent_method, d.playing_nodes_at_stop, d.silent_t_ms, d.ac_stop_s,
    d.output_latency_ms, d.base_latency_ms, d.audible_silent_t_ms], [40, null, 'not_playing', 0, 1000000, 0, null, null, null]);
});
