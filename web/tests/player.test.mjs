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
class AudioBufferSourceNode {
  constructor(_ctx, { buffer }) { this.buffer = buffer; this.onended = null; }
  connect(x) { return x; }
  start(luc) { this.het = luc + this.buffer.duration; nguonDangChay.add(this); }
  stop() { nguonDangChay.delete(this); }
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
