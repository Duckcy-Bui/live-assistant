// Q12: hàm UI nguồn thật, DOM/đồng hồ giả; nhận wire từ VoiceBridge qua stdin.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const app = readFileSync(new URL('../../../web/app.js', import.meta.url), 'utf8');
function part(start, end) {
  const i = app.indexOf(start), j = app.indexOf(end, i);
  assert.ok(i >= 0 && j > i, `Thiếu mốc nguồn ${start}`);
  return app.slice(i, j);
}
const { pending, final } = JSON.parse(readFileSync(0, 'utf8'));
assert.equal(pending.type, 'turn_pending');
assert.equal(pending.remaining_ms, 2550);
assert.equal(final.type, 'user_text');
assert.equal(final.final, true);
const source = part('function veXuLy()', '// Câu chữ cho notice')
  + part('function hienDemNguoc(', '// Chỉ gửi khi')
  + '\nfunction nhan(m) { switch(m.type) {'
  + part("case 'turn_pending':", "case 'controls':")
  + part("case 'user_text':", "case 'assistant_text':") + '} }';

function rig(offset) {
  let now = 10000, next = 0;
  const timers = new Map(), nodes = new Map();
  const node = id => {
    if (!nodes.has(id)) nodes.set(id, { hidden: true, textContent: '' });
    return nodes.get(id);
  };
  const c = vm.createContext({
    cho: { turn: null, commitAtTrang: 0, hen: null },
    phien: 'active', mc: { soGoi: 1, tamNghe: false }, tamThoi: '',
    thongTinLuot: new Map(), luotHienTai: null, trangThaiXuLy: 'idle',
    tinhNang: { barge_in: false }, qs: { available: false }, nguonNho: null,
    theG2: null, phienMayChuId: 'q12-fake',
    dongHoiThoai: () => ({ textContent: '', classList: { toggle() {} } }),
    mucTranHienTai: () => null, veTranTien() {}, veDai() {}, docChoTrinhDoc() {},
    $: node, Date: { now: () => now },
    ketNoi: { dongHo: offset ? {} : null, sangGioTrang: ms => ms - offset },
    setInterval(fn, ms) { assert.equal(ms, 200); timers.set(++next, fn); return next; },
    clearInterval(id) { timers.delete(id); },
  });
  vm.runInContext(source, c);
  return { c, node, timers, advance(ms) { now += ms; for (const f of timers.values()) f(); } };
}

// Chưa đồng bộ đồng hồ: dùng remaining_ms; không gán cố định 5000.
const a = rig(0);
a.c.nhan(pending);
assert.equal(a.c.cho.commitAtTrang, 12550);
for (const [advance, seconds] of [[0, 3], [1000, 2], [1000, 1], [550, 0], [1000, 0]]) {
  a.advance(advance);
  assert.match(a.node('dem-nguoc-chu').textContent, new RegExp(`còn ${seconds} giây`));
}
// UI không tự chốt khi về 0: vẫn chờ máy chủ; resume/final phải dọn countdown.
assert.equal(a.c.cho.turn, pending.turn);
a.c.nhan({ type: 'turn_pending', turn: pending.turn, remaining_ms: null, deadline_ms: null });
assert.equal(a.c.cho.turn, null);
assert.equal(a.node('dem-nguoc').hidden, true);
assert.equal(a.timers.size, 0);

// Có offset: deadline là nguồn chính, bao gồm độ trễ nhận gói 200ms.
const offset = pending.deadline_ms - 12350;
const b = rig(offset);
b.c.nhan(pending);
assert.equal(b.c.cho.commitAtTrang, 12350);
assert.match(b.node('dem-nguoc-chu').textContent, /còn 3 giây/);
b.advance(2350);
assert.match(b.node('dem-nguoc-chu').textContent, /còn 0 giây/);
// Pending mới thay timer cũ, không giữ hai countdown.
b.c.nhan({ ...pending, turn: pending.turn + 1 });
assert.equal(b.timers.size, 1);
b.c.anDemNguoc();
assert.equal(b.timers.size, 0);
assert.equal(b.node('dem-nguoc').hidden, true);

// Final của lượt khác không dọn nhầm; final thật của lượt đang chờ dọn timer.
const c = rig(0);
c.c.nhan(pending);
c.c.nhan({ ...final, turn: final.turn + 1 });
assert.equal(c.node('dem-nguoc').hidden, false);
c.c.nhan(final);
assert.equal(c.c.cho.turn, null);
assert.equal(c.node('dem-nguoc').hidden, true);
assert.equal(c.timers.size, 0);
console.log('Q12 UI PASS: remaining/deadline 3→2→1→0, resume/final clear, timer replacement');
