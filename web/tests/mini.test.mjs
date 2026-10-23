// T5.94 cửa sổ "Thu gọn nổi": cầu nối BroadcastChannel (kênh giả đồng bộ + một lần kênh thật của node), chữ theo
// ui-copy mục 26, mất trang chính, và trang mini.html (id, cỡ chữ, nhãn).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import {
  tenKenh, cauDau, catCau, tieuDe, chuTien, chuHoSo, sacThai, chuanTrangThai, taoNguon, taoDich, moCuaSoNho,
  CHU, CAU_TOI_DA, MAT_SAU_MS, NHIP_MS, PHIEN_BAN, moThuGon, KICH_THUOC, napVaoPip,
} from '../mini-bridge.js';
import { moTa } from '../mini.js';

// Kênh giả: cùng tên thì thấy nhau, không nhận tin của chính mình (như BroadcastChannel), giao tin ở microtask.
function taoBus() {
  const kenh = new Map();
  const log = [];
  class Kenh {
    constructor(ten) { this.ten = ten; this.onmessage = null; this.dong = false; (kenh.get(ten) ?? kenh.set(ten, new Set()).get(ten)).add(this); }
    postMessage(data) {
      log.push({ ten: this.ten, data });
      for (const k of kenh.get(this.ten)) if (k !== this) queueMicrotask(() => { if (!k.dong) k.onmessage?.({ data: structuredClone(data) }); });
    }
    close() { this.dong = true; kenh.get(this.ten).delete(this); }
  }
  return { Kenh, log };
}
const xa = () => new Promise((r) => setImmediate(r));
function dongHo() {
  const c = { t: 1000, hen: [] };
  c.bayGio = () => c.t;
  c.henGio = (fn, ms) => { c.hen.push({ fn, ms }); return c.hen.length; };
  c.huyHen = (id) => { c.hen[id - 1] = null; };
  return c;
}
const ST = { phien: 'dang_chay', nghe: 'dang_nghe', luot: 'noi', tai_nghe: false, nhin: 'on', ho_so: 'Chung',
  model: 'Haiku 5.5', cau: { text: 'Bạn bấm nút Lưu ở góc phải.', interrupted: false }, tien: { vnd: 12.5, uoc_tinh: true } };

test('tên kênh có session id, bỏ ký tự lạ', () => {
  assert.equal(tenKenh('ab-12_c'), 'la-mini-ab-12_c');
  assert.equal(tenKenh('a/b?c=d e'), 'la-mini-abcde');
  assert.notEqual(tenKenh('s1'), tenKenh('s2'));
});

test('trích câu ≤ 160 ký tự, cắt ở ranh giới từ, thêm …; giữ (bị ngắt); trống thì "Chưa có câu trả lời."', () => {
  assert.equal(catCau(null), 'Chưa có câu trả lời.');
  assert.equal(catCau({ text: '  ' }), CHU.chuaCoCau);
  assert.equal(catCau({ text: 'Bấm Lưu.' }), 'Bấm Lưu.');
  const dai = `${'Bạn mở menu Tệp, chọn Xuất, rồi chọn định dạng PDF và bấm Lưu ở góc phải, '.repeat(4)}xong.`;
  const c = catCau({ text: dai });
  assert.ok(c.length <= CAU_TOI_DA && c.endsWith('…'), c);
  assert.ok(dai.startsWith(c.slice(0, -1)), 'là đoạn đầu của câu thật');
  assert.match(c, /\S…$/);
  const cn = catCau({ text: dai, interrupted: true });
  assert.ok(cn.endsWith('… (bị ngắt)'));
  assert.equal(catCau({ text: 'Bạn bấm', interrupted: true }), 'Bạn bấm (bị ngắt)');
  const khongCach = catCau({ text: 'x'.repeat(400) });
  assert.equal(khongCach.length, CAU_TOI_DA);
});

test('câu đầu (la-lead 17:38): chỉ câu đầu tiên, cắt ở dấu kết câu đầu tiên; số thập phân không bị cắt', () => {
  assert.equal(cauDau('Bấm Lưu. Rồi bấm Đóng.'), 'Bấm Lưu.');
  assert.equal(catCau({ text: 'A. B.' }), 'A.');
  assert.equal(cauDau('Chờ 3.5 giây nhé! Sau đó bấm tiếp.'), 'Chờ 3.5 giây nhé!');
  assert.equal(cauDau('Bạn muốn lưu à? Mình chỉ cho.'), 'Bạn muốn lưu à?');
  assert.equal(cauDau('Ừm… để mình xem.'), 'Ừm…');
  assert.equal(cauDau('Chưa có dấu kết câu'), 'Chưa có dấu kết câu');
  assert.equal(cauDau('  Dòng 1.\nDòng 2.  '), 'Dòng 1.');
  // R07 (la-po): dấu kết câu trước dấu đóng nháy/ngoặc
  assert.equal(cauDau('“Đã lưu.” Bạn có thể đóng hộp thoại.'), '“Đã lưu.”');
  assert.equal(cauDau('Bấm "Lưu." Rồi đóng.'), 'Bấm "Lưu."');
  assert.equal(cauDau('(Xong rồi!) Tiếp nhé.'), '(Xong rồi!)');
  assert.equal(catCau({ text: 'Bấm Lưu. Rồi bấm Đóng.', interrupted: true }), 'Bấm Lưu. (bị ngắt)');
  // trang chính chỉ gửi câu đầu qua kênh
  assert.equal(chuanTrangThai({ cau: { text: 'Câu một. Câu hai dài hơn nhiều.' } }).cau.text, 'Câu một.');
});

test('tiêu đề theo ưu tiên ui-copy 26: mất kết nối / dừng / trần tiền / tạm dừng nghe hơn trạng thái lượt', () => {
  assert.equal(tieuDe(null), 'Mất kết nối với cửa sổ chính');
  assert.equal(tieuDe({ ...ST, ket_noi: false, het_tien: true, nghe: 'tam_dung' }), CHU.matKetNoi);
  assert.equal(tieuDe({ ...ST, phien: 'da_dung' }), CHU.daDung);
  // R03 (la-po): mất kết nối khi phiên đã dừng / chưa bắt đầu không nói "Phiên vẫn bật"
  for (const phien of ['da_dung', 'chua_bat_dau']) {
    const t = tieuDe({ ...ST, phien, ket_noi: false });
    assert.equal(t, 'Mất kết nối. Đang thử kết nối lại…');
    assert.doesNotMatch(t, /vẫn bật/);
    assert.ok(moTa({ st: chuanTrangThai({ ...ST, phien, ket_noi: false }), mat: false }).nghe.tat);
  }
  assert.equal(tieuDe({ ...ST, ket_noi: false }), 'Mất kết nối. Phiên vẫn bật, đang tự kết nối lại…');
  assert.equal(tieuDe({ ...ST, phien: 'chua_bat_dau' }), 'Chưa bắt đầu');
  assert.equal(tieuDe({ ...ST, het_tien: true, nghe: 'tam_dung' }), CHU.hetTien);
  assert.equal(tieuDe({ ...ST, nghe: 'tam_dung' }), 'Đã tạm dừng nghe');
  assert.equal(tieuDe(ST), 'Đang nói');
  assert.equal(tieuDe({ ...ST, luot: 'nghe' }), 'Đang nghe');
  assert.equal(tieuDe({ ...ST, luot: 'cho_noi_tiep' }), CHU.choNoiTiep);
  assert.equal(tieuDe({ ...ST, luot: 'chuan_bi' }), CHU.chuanBi);
  // nói chen chỉ khi dùng tai nghe; dùng loa (half-duplex) không bao giờ hiện
  assert.equal(tieuDe({ ...ST, luot: 'noi_chen', tai_nghe: true }), 'Bạn vừa nói chen');
  assert.notEqual(tieuDe({ ...ST, luot: 'noi_chen', tai_nghe: false }), 'Bạn vừa nói chen');
  assert.equal(sacThai({ ...ST, luot: 'noi_chen', tai_nghe: false }), 'nghe');
  assert.equal(sacThai({ ...ST, luot: 'noi_chen', tai_nghe: true }), 'noi-chen');
  assert.equal(sacThai(ST), 'noi');
  assert.equal(sacThai({ ...ST, het_tien: true }), 'canh-bao');
  assert.equal(sacThai({ ...ST, nghe: 'tam_dung' }), 'tam-dung');
});

test('tiền phiên giữ nhãn ước tính / chưa xác định; hồ sơ · model thật', () => {
  assert.equal(chuTien({ vnd: 12.5, uoc_tinh: true }), 'Phiên 12,5đ (ước tính)');
  assert.equal(chuTien({ vnd: 1234, chua_xac_dinh: true }), 'Phiên 1.234đ + chưa xác định');
  assert.equal(chuTien({ vnd: 0 }), 'Phiên 0đ');
  assert.equal(chuTien(null), 'Phiên —');
  assert.equal(chuTien({ vnd: NaN }), 'Phiên —');
  assert.equal(chuHoSo(ST), 'Chung · Haiku 5.5');
  assert.equal(chuHoSo({ ho_so: 'Chung' }), 'Chung');
});

test('chuanTrangThai chỉ giữ trường đã biết, đúng kiểu; câu cắt sẵn ≤ 160', () => {
  const s = chuanTrangThai({ ...ST, cau: { text: 'a '.repeat(300), interrupted: 'yes' }, key: 'bí mật', luot: 'la' });
  assert.deepEqual(Object.keys(s).sort(), ['cau', 'het_tien', 'ho_so', 'ket_noi', 'luot', 'model', 'nghe', 'nhin',
    'phien', 'tai_nghe', 'tien'].sort());
  assert.ok(s.cau.text.length <= CAU_TOI_DA);
  assert.equal(s.cau.interrupted, false);
  assert.equal(s.luot, 'nghe');
  const rong = chuanTrangThai(undefined);
  assert.equal(rong.phien, 'chua_bat_dau');
  assert.equal(rong.cau, null);
  assert.equal(rong.tien, null);
});

test('khứ hồi: hello → state; lệnh gọi đúng hàm của trang chính rồi ack + state mới', async () => {
  const { Kenh, log } = taoBus();
  const c = dongHo();
  let st = { ...ST };
  const goi = [];
  const lenh = {
    listen_toggle: () => { goi.push('listen_toggle'); st = { ...st, nghe: st.nghe === 'tam_dung' ? 'dang_nghe' : 'tam_dung' }; },
    vision_toggle: () => { goi.push('vision_toggle'); },
    interrupt: async () => { goi.push('interrupt'); st = { ...st, luot: 'nghe' }; },
    expand: () => { throw new Error('không có cửa sổ'); },
  };
  const nguon = taoNguon({ sid: 'S1', layTrangThai: () => st, lenh, Kenh, ...c });
  const ve = [];
  const dich = taoDich({ sid: 'S1', ve: (x) => ve.push(x), Kenh, ...c });
  assert.deepEqual(ve.at(-1), { st: null, mat: true, cho: [] }, 'chưa nghe gì: báo mất trang chính');
  assert.equal(dich.gui('interrupt'), null, 'chưa nối thì không gửi lệnh');
  await xa();
  assert.equal(ve.at(-1).mat, false);
  assert.equal(ve.at(-1).st.luot, 'noi');
  assert.equal(c.hen.find((h) => h?.ms === NHIP_MS) !== undefined, true, 'trang chính có nhịp 1 s');

  const id = dich.gui('listen_toggle');
  assert.match(id, /^m/);
  await xa(); await xa();
  assert.deepEqual(goi, ['listen_toggle']);
  const ack = log.find((m) => m.data.type === 'ack' && m.data.id === id);
  assert.deepEqual(ack.data, { type: 'ack', v: PHIEN_BAN, sid: 'S1', client: dich.client, id, cmd: 'listen_toggle', ok: true });
  assert.equal(ve.at(-1).st.nghe, 'tam_dung');
  assert.equal(moTa(ve.at(-1)).tieuDe, 'Đã tạm dừng nghe');

  dich.gui('interrupt'); await xa(); await xa();
  assert.equal(ve.at(-1).st.luot, 'nghe');
  const idE = dich.gui('expand'); await xa(); await xa();
  assert.equal(log.find((m) => m.data.id === idE && m.data.type === 'ack').data.ok, false, 'hàm lỗi: ack ok=false');
  assert.equal(dich.gui('xoa_het'), null, 'lệnh lạ không gửi');
  assert.deepEqual(goi, ['listen_toggle', 'interrupt']);
  // lệnh lạ đến từ ngoài cũng bị từ chối, không gọi hàm nào
  const ngoai = new Kenh(tenKenh('S1'));
  ngoai.postMessage({ type: 'cmd', v: PHIEN_BAN, sid: 'S1', client: 'c9', id: 'x1', cmd: 'eval' }); await xa();
  assert.equal(log.find((m) => m.data.id === 'x1' && m.data.type === 'ack').data.code, 'unsupported');
  nguon.dong(); dich.dong();
});

test('SID bắt buộc khớp ở cả hai chiều: lệnh/hello sai hoặc thiếu sid bị bỏ; state thiếu sid không mở khoá nút', async () => {
  const { Kenh, log } = taoBus();
  const c = dongHo();
  const goi = [];
  taoNguon({ sid: 'S1', layTrangThai: () => ST, lenh: { interrupt: () => goi.push('S1') }, Kenh, ...c });
  const ngoai = new Kenh(tenKenh('S1'));
  const daGuiState = () => log.filter((m) => m.data.type === 'state').length;
  for (const sid of ['S2', undefined, '']) {
    ngoai.postMessage({ type: 'cmd', v: PHIEN_BAN, sid, client: 'c', id: `i${sid}`, cmd: 'interrupt' });
    ngoai.postMessage({ type: 'hello', v: PHIEN_BAN, sid });
  }
  await xa();
  assert.deepEqual(goi, [], 'lệnh của S2 / thiếu sid trên kênh S1 không gọi interrupt của S1');
  assert.equal(log.filter((m) => m.data.type === 'ack').length, 0);
  assert.equal(daGuiState(), 0, 'hello sai sid không làm trang chính phát state');
  // lệnh thiếu client hoặc id cũng bị bỏ
  ngoai.postMessage({ type: 'cmd', v: PHIEN_BAN, sid: 'S1', id: 'i', cmd: 'interrupt' });
  ngoai.postMessage({ type: 'cmd', v: PHIEN_BAN, sid: 'S1', client: 'c', cmd: 'interrupt' });
  await xa();
  assert.deepEqual(goi, []);

  // chiều ngược: cửa sổ nhỏ S1 bỏ state thiếu/sai sid
  const { Kenh: K2 } = taoBus();
  const ve = [];
  taoDich({ sid: 'S1', ve: (x) => ve.push(x), Kenh: K2, ...c });
  const gia = new K2(tenKenh('S1'));
  gia.postMessage({ type: 'state', v: PHIEN_BAN, state: ST });
  gia.postMessage({ type: 'state', v: PHIEN_BAN, sid: 'S2', state: ST });
  await xa();
  assert.equal(ve.at(-1).mat, true, 'state thiếu/sai sid không mở khoá nút');
  assert.ok(moTa(ve.at(-1)).huy.tat);
  gia.postMessage({ type: 'state', v: PHIEN_BAN, sid: 'S1', state: ST });
  await xa();
  assert.equal(ve.at(-1).mat, false);
  // sid không hợp lệ
  assert.throws(() => taoNguon({ sid: '', layTrangThai: () => ST, lenh: {}, Kenh, ...c }));
  assert.throws(() => taoNguon({ sid: 'a b', layTrangThai: () => ST, lenh: {}, Kenh, ...c }));
  const ve3 = [];
  const d3 = taoDich({ sid: '', ve: (x) => ve3.push(x), Kenh, ...c });
  assert.equal(ve3.at(-1).mat, true);
  assert.equal(d3.gui('interrupt'), null);
});

test('hai cửa sổ nhỏ: client id riêng, cùng id lệnh vẫn chạy đủ; ack chỉ về đúng client; gửi lại cùng (client, id) không toggle hai lần', async () => {
  const { Kenh, log } = taoBus();
  const c = dongHo();
  let nghe = 0;
  taoNguon({ sid: 'S1', layTrangThai: () => ST, lenh: { listen_toggle: () => { nghe++; } }, Kenh, ...c });
  const ack1 = [];
  const ack2 = [];
  const d1 = taoDich({ sid: 'S1', ve: () => {}, Kenh, ...c, khiAck: (a) => ack1.push(a) });
  const d2 = taoDich({ sid: 'S1', ve: () => {}, Kenh, ...c, khiAck: (a) => ack2.push(a) });
  assert.notEqual(d1.client, d2.client);
  await xa();
  const i1 = d1.gui('listen_toggle');
  const i2 = d2.gui('listen_toggle');
  assert.equal(i1, i2, 'id đếm riêng nên trùng; khoá chống lặp gồm cả client');
  await xa(); await xa();
  assert.equal(nghe, 2);
  assert.deepEqual(ack1, [{ id: i1, cmd: 'listen_toggle', ok: true, code: null }]);
  assert.deepEqual(ack2, [{ id: i2, cmd: 'listen_toggle', ok: true, code: null }]);
  // gửi lại đúng (client, id): trả ack cũ, không gọi hàm lần nữa
  const ngoai = new Kenh(tenKenh('S1'));
  const lai = { type: 'cmd', v: PHIEN_BAN, sid: 'S1', client: d1.client, id: i1, cmd: 'listen_toggle' };
  ngoai.postMessage(lai); ngoai.postMessage(lai);
  await xa(); await xa();
  assert.equal(nghe, 2, 'không toggle lần nữa');
  const acks = log.filter((m) => m.data.type === 'ack' && m.data.client === d1.client && m.data.id === i1);
  assert.equal(acks.length, 3);
  assert.ok(acks.every((m) => m.data.ok === true && m.data.cmd === 'listen_toggle' && m.data.sid === 'S1'));
  assert.equal(ack1.length, 1, 'ack lặp không gọi khiAck lần nữa');
});

test('lệnh đang chờ ack khoá nút của lệnh đó; quá 3,5 s không ack thì mở lại', async () => {
  const { Kenh } = taoBus();
  const c = dongHo();
  let tha;
  taoNguon({ sid: 'S1', layTrangThai: () => ST, lenh: { interrupt: () => new Promise((r) => { tha = r; }) }, Kenh, ...c });
  const ve = [];
  const d = taoDich({ sid: 'S1', ve: (x) => ve.push(x), Kenh, ...c });
  await xa();
  d.gui('interrupt');
  assert.deepEqual(ve.at(-1).cho, ['interrupt']);
  assert.equal(moTa(ve.at(-1)).huy.tat, true, 'bấm hai lần không gửi hai lệnh');
  assert.equal(moTa(ve.at(-1)).nghe.tat, false);
  await xa();
  tha(); await xa(); await xa();
  assert.deepEqual(ve.at(-1).cho, []);
  // không có ack
  const { Kenh: K2 } = taoBus();
  const d2 = taoDich({ sid: 'S2', ve: (x) => ve.push(x), Kenh: K2, ...c });
  const gia = new K2(tenKenh('S2'));
  gia.postMessage({ type: 'state', v: PHIEN_BAN, sid: 'S2', state: ST }); await xa();
  d2.gui('vision_toggle');
  assert.deepEqual(ve.at(-1).cho, ['vision_toggle']);
  c.t += MAT_SAU_MS + 1;
  gia.postMessage({ type: 'state', v: PHIEN_BAN, sid: 'S2', state: ST }); await xa();
  d2.kiem();
  assert.deepEqual(ve.at(-1).cho, []);
});

test('ack sai cmd (đúng sid/client/id) không xoá lệnh chờ, không gọi khiAck', async () => {
  const { Kenh } = taoBus();
  const c = dongHo();
  const ve = [];
  const acks = [];
  const d = taoDich({ sid: 'S1', ve: (x) => ve.push(x), Kenh, ...c, khiAck: (a) => acks.push(a) });
  const gia = new Kenh(tenKenh('S1'));
  gia.postMessage({ type: 'state', v: PHIEN_BAN, sid: 'S1', state: ST }); await xa();
  const id = d.gui('listen_toggle');
  gia.postMessage({ type: 'ack', v: PHIEN_BAN, sid: 'S1', client: d.client, id, cmd: 'interrupt', ok: true }); await xa();
  assert.deepEqual(acks, []);
  assert.deepEqual(ve.at(-1).cho, ['listen_toggle'], 'vẫn chờ');
  gia.postMessage({ type: 'ack', v: PHIEN_BAN, sid: 'S1', client: d.client, id, ok: true }); await xa();
  assert.deepEqual(acks, [], 'ack thiếu cmd cũng không nhận');
  gia.postMessage({ type: 'ack', v: PHIEN_BAN, sid: 'S1', client: d.client, id, cmd: 'listen_toggle', ok: true }); await xa();
  assert.deepEqual(acks, [{ id, cmd: 'listen_toggle', ok: true, code: null }]);
  assert.deepEqual(ve.at(-1).cho, []);
});

test('câu bị ngắt: "(bị ngắt)" là nhãn riêng ngoài vùng cắt hai dòng, không nối vào câu', () => {
  const dai = `${'Bạn mở menu Tệp, chọn Xuất, rồi chọn định dạng PDF '.repeat(5)}xong.`;
  const m = moTa({ st: chuanTrangThai({ ...ST, cau: { text: dai, interrupted: true } }), mat: false });
  assert.equal(m.biNgat, true);
  assert.doesNotMatch(m.cau, /bị ngắt/);
  assert.ok(m.cau.length <= CAU_TOI_DA && m.cau.endsWith('…'));
  assert.equal(moTa({ st: chuanTrangThai(ST), mat: false }).biNgat, false);
  assert.equal(moTa({ st: null, mat: true }).biNgat, false);
  const trang = readFileSync(new URL('../mini.html', import.meta.url), 'utf8');
  const css = readFileSync(new URL('../mini.css', import.meta.url), 'utf8');
  assert.match(trang, /<p id="mn-cau"><\/p>\s*<p id="mn-bi-ngat" hidden>\(bị ngắt\)<\/p>/, 'nhãn nằm ngoài #mn-cau');
  const khoiBiNgat = css.match(/#mn-bi-ngat\s*\{[^}]*\}/)[0];
  assert.doesNotMatch(khoiBiNgat, /line-clamp|overflow:\s*hidden/);
});

test('gui() kiểm hạn trực tiếp: quá 3,5 s không có state thì không gửi dù nhịp kiểm chưa chạy', async () => {
  const { Kenh, log } = taoBus();
  const c = dongHo();
  const nguon = taoNguon({ sid: 'S1', layTrangThai: () => ST, lenh: { interrupt: () => {} }, Kenh, ...c });
  const ve = [];
  const d = taoDich({ sid: 'S1', ve: (x) => ve.push(x), Kenh, ...c });
  await xa();
  c.t += MAT_SAU_MS + 1;                     // 3501 ms, chưa gọi kiem()
  assert.equal(d.gui('interrupt'), null);
  assert.equal(log.filter((m) => m.data.type === 'cmd').length, 0);
  assert.equal(ve.at(-1).mat, true);
  nguon.phat(); await xa();
  assert.ok(d.gui('interrupt'));
});

test('kênh khác phiên không lẫn: cửa sổ nhỏ của S2 không nhận trạng thái S1', async () => {
  const { Kenh } = taoBus();
  const c = dongHo();
  taoNguon({ sid: 'S1', layTrangThai: () => ST, lenh: {}, Kenh, ...c });
  const ve = [];
  taoDich({ sid: 'S2', ve: (x) => ve.push(x), Kenh, ...c });
  await xa();
  assert.equal(ve.at(-1).mat, true);
});

test('mất trang chính: im quá 3,5 s hoặc nhận bye thì hiện "Mất kết nối với cửa sổ chính", khoá nút', async () => {
  const { Kenh } = taoBus();
  const c = dongHo();
  const nguon = taoNguon({ sid: 'S', layTrangThai: () => ST, lenh: {}, Kenh, ...c });
  const ve = [];
  const dich = taoDich({ sid: 'S', ve: (x) => ve.push(x), Kenh, ...c });
  await xa();
  assert.equal(ve.at(-1).mat, false);
  c.t += MAT_SAU_MS; dich.kiem();
  assert.equal(ve.at(-1).mat, false, 'đúng 3,5 s chưa tính là mất');
  nguon.phat(); await xa();
  c.t += MAT_SAU_MS + 1; dich.kiem();
  assert.equal(ve.at(-1).mat, true);
  const m = moTa(ve.at(-1));
  assert.equal(m.tieuDe, 'Mất kết nối với cửa sổ chính');
  assert.ok(m.nghe.tat && m.nhin.tat && m.huy.tat && m.moRong.tat);
  assert.equal(dich.gui('interrupt'), null);
  // trang chính phát lại thì hồi phục
  nguon.phat(); await xa();
  assert.equal(ve.at(-1).mat, false);
  // đóng trang chính: bye
  nguon.dong(); await xa();
  assert.equal(ve.at(-1).mat, true);
  assert.equal(c.hen.filter(Boolean).length, 1, 'nguồn đã huỷ nhịp, còn nhịp kiểm của cửa sổ nhỏ');
});

test('moTa: Hủy chỉ bật khi đang nói / chuẩn bị; Tạm dừng nhìn tắt khi không chia sẻ; nhãn đổi theo trạng thái', () => {
  assert.equal(moTa({ st: ST, mat: false }).huy.tat, false);
  assert.equal(moTa({ st: { ...ST, luot: 'nghe' }, mat: false }).huy.tat, true);
  assert.equal(moTa({ st: { ...ST, luot: 'chuan_bi' }, mat: false }).huy.tat, false);
  assert.equal(moTa({ st: { ...ST, nhin: 'off' }, mat: false }).nhin.tat, true);
  assert.equal(moTa({ st: { ...ST, nhin: 'paused' }, mat: false }).nhin.chu, 'Tiếp tục nhìn');
  assert.equal(moTa({ st: { ...ST, nghe: 'tam_dung' }, mat: false }).nghe.chu, 'Tiếp tục nghe');
  const dung = moTa({ st: { ...ST, phien: 'da_dung' }, mat: false });
  assert.ok(dung.nghe.tat && dung.nhin.tat && dung.huy.tat && !dung.moRong.tat);
  const m = moTa({ st: chuanTrangThai(ST), mat: false });
  assert.equal(m.hoSo, 'Chung · Haiku 5.5');
  assert.equal(m.tien, 'Phiên 12,5đ (ước tính)');
  assert.equal(m.cau, 'Bạn bấm nút Lưu ở góc phải.');
});

test('BroadcastChannel thật của node: khứ hồi một lệnh', async () => {
  const sid = `that-${process.pid}`;
  const goi = [];
  const nguon = taoNguon({ sid, layTrangThai: () => ST, lenh: { interrupt: () => goi.push('interrupt') } });
  const ve = [];
  const dich = taoDich({ sid, ve: (x) => ve.push(x) });
  const doi = async (dk) => { for (let i = 0; i < 100 && !dk(); i++) await new Promise((r) => setTimeout(r, 10)); };
  await doi(() => ve.at(-1)?.mat === false);
  assert.equal(ve.at(-1).st.luot, 'noi');
  dich.gui('interrupt');
  await doi(() => goi.length === 1);
  assert.deepEqual(goi, ['interrupt']);
  nguon.dong(); dich.dong();
});

test('moCuaSoNho dùng window.open dạng popup, tên theo kênh; không gọi documentPictureInPicture', () => {
  // Firefox 153 có Document PiP (smoke-mini-firefox, docs/spike/t5.94-mini.md) nhưng bản này cố ý chưa dùng.
  const goi = [];
  const w = {
    open: (...a) => { goi.push(a); return { closed: false }; },
    get documentPictureInPicture() { throw new Error('không được chạm'); },
  };
  assert.deepEqual(moCuaSoNho('S-1', { w }), { closed: false });
  assert.deepEqual(goi, [['mini.html?sid=S-1', 'la-mini-S-1', 'popup,width=380,height=260']]);
  assert.equal(moCuaSoNho('S 1', { w }), null, 'sid không hợp lệ thì không mở');
  assert.equal(goi.length, 1);
  assert.equal(moCuaSoNho('S', { w: {} }), null, 'không có window.open thì trả null');
  assert.match(CHU.khongMoDuoc, /^Chưa mở được cửa sổ thu gọn\./);
  assert.doesNotMatch(CHU.khongMoDuoc, /bị chặn/, 'null chưa chứng minh bị chặn');
});

test('mini.html + mini.css: không CSS/JS nội tuyến (CSP style-src/script-src \'self\'), đủ id, chữ ≥ 14px, màu qua biến, Hủy có tên, nút ≥ 44px', () => {
  const trang = readFileSync(new URL('../mini.html', import.meta.url), 'utf8');
  const css = readFileSync(new URL('../mini.css', import.meta.url), 'utf8');
  assert.doesNotMatch(trang, /<style|\sstyle=/i, 'CSP style-src \'self\' chặn CSS nội tuyến');
  assert.doesNotMatch(trang, /<script(?![^>]*\ssrc=)/i, 'không script nội tuyến');
  assert.doesNotMatch(trang, /\son[a-z]+=/i, 'không gắn sự kiện nội tuyến');
  assert.match(trang, /<link rel="stylesheet" href="mini\.css">/);
  const html = `${trang}\n${css}`;
  for (const id of ['mn-tieu-de', 'mn-cau', 'mn-nghe', 'mn-nhin', 'mn-huy', 'mn-mo-rong', 'mn-ho-so', 'mn-tien']) {
    assert.match(html, new RegExp(`id="${id}"`), id);
  }
  assert.match(html, /<html lang="vi">/);
  assert.match(html, /id="mn-huy"[^>]*aria-label="Hủy câu trả lời"/);
  assert.match(html, /role="status" aria-live="polite"/);
  assert.match(html, /min-height:\s*44px/);
  assert.match(html, /:focus-visible\s*\{\s*outline:\s*3px solid/);
  for (const m of html.matchAll(/font-size:\s*([0-9.]+)px/g)) assert.ok(Number(m[1]) >= 14, `font-size ${m[1]}px`);
  assert.doesNotMatch(html.replace(/:root\s*\{[^}]*\}/, ''), /[^-]color:\s*#[0-9a-f]{3,6}/i);
  assert.doesNotMatch(html, /luôn nằm trên|always on top/i, 'không hứa luôn nằm trên mọi ứng dụng');
  assert.match(html, /src="mini\.js"/);
});

// ---------- T5.97: moThuGon (Document PiP chính, window.open dự phòng) ----------
function giaCuaSo({ pip = 'ok' } = {}) {
  const goi = { request: [], open: [], nap: [], dongPip: 0 };
  const nghe = {};
  const cuaSoPip = { closed: false, close() { goi.dongPip++; this.closed = true; },
    addEventListener: (ev, fn) => { nghe[ev] = fn; } };
  const w = {
    open: (...a) => { goi.open.push(a); return { closed: false, close() { this.closed = true; } }; },
  };
  if (pip !== 'khong') {
    w.documentPictureInPicture = {
      requestWindow: (opt) => {
        goi.request.push(opt);
        return pip === 'tu_choi' ? Promise.reject(Object.assign(new Error('x'), { name: 'NotAllowedError' }))
          : Promise.resolve(cuaSoPip);
      },
    };
  }
  return { w, goi, cuaSoPip, nghe };
}

test('moThuGon: có PiP thì mở PiP 380x260, nạp mini vào đó, không window.open; requestWindow gọi đồng bộ', async () => {
  const { w, goi, cuaSoPip } = giaCuaSo();
  const c = dongHo();
  const hua = moThuGon('S1', { w, ...c, nap: async (pip, sid) => { goi.nap.push([pip, sid]); } });
  assert.equal(goi.request.length, 1, 'requestWindow gọi ngay trong cú bấm, trước mọi await');
  const h = await hua;
  assert.equal(h.kieu, 'pip');
  assert.equal(h.cuaSo, cuaSoPip);
  assert.equal(h.loiPip, null);
  assert.deepEqual(goi.request[0], KICH_THUOC);
  assert.deepEqual(goi.nap, [[cuaSoPip, 'S1']]);
  assert.equal(goi.open.length, 0);
});

test('moThuGon: PiP bị từ chối / không có / nạp lỗi thì rơi về window.open; cả hai lỗi thì null', async () => {
  const c = dongHo();
  const nap = async () => {};
  let x = giaCuaSo({ pip: 'tu_choi' });
  let h = await moThuGon('S1', { w: x.w, ...c, nap });
  assert.equal(h.kieu, 'popup');
  assert.equal(h.loiPip, 'NotAllowedError');
  assert.deepEqual(x.goi.open, [['mini.html?sid=S1', 'la-mini-S1', 'popup,width=380,height=260']]);
  x = giaCuaSo({ pip: 'khong' });
  h = await moThuGon('S1', { w: x.w, ...c, nap });
  assert.equal(h.kieu, 'popup');
  assert.equal(h.loiPip, 'unsupported');
  x = giaCuaSo();
  h = await moThuGon('S1', { w: x.w, ...c, nap: async () => { throw new Error('mini.css'); } });
  assert.equal(h.kieu, 'popup');
  assert.equal(x.goi.dongPip, 1, 'nạp lỗi thì đóng cửa sổ PiP trống');
  assert.match(h.loiPip, /^nap: mini\.css/);
  x = giaCuaSo({ pip: 'tu_choi' });
  x.w.open = () => null;
  assert.equal(await moThuGon('S1', { w: x.w, ...c, nap }), null, 'trang chính hiện CHU.khongMoDuoc');
  x = giaCuaSo();
  assert.equal(await moThuGon('a b', { w: x.w, ...c, nap }), null);
  assert.equal(x.goi.request.length, 0, 'sid sai thì không mở gì');
});

test('moThuGon: đóng cửa sổ thì báo trang chính đúng một lần (pagehide của PiP, closed của popup, dong())', async () => {
  const nap = async () => {};
  let c = dongHo();
  let x = giaCuaSo();
  const bao = [];
  let h = await moThuGon('S1', { w: x.w, ...c, nap, khiDong: (e) => bao.push(e) });
  x.nghe.pagehide();
  x.nghe.pagehide();
  h.dong();
  assert.deepEqual(bao, [{ kieu: 'pip' }]);
  assert.equal(c.hen.filter(Boolean).length, 0, 'đã huỷ nhịp kiểm');
  c = dongHo();
  x = giaCuaSo({ pip: 'khong' });
  bao.length = 0;
  h = await moThuGon('S1', { w: x.w, ...c, nap, khiDong: (e) => bao.push(e) });
  const kiemDong = c.hen.find((t) => t?.ms === 500).fn;
  kiemDong();
  assert.deepEqual(bao, []);
  h.cuaSo.closed = true;
  kiemDong(); kiemDong();
  assert.deepEqual(bao, [{ kieu: 'popup' }]);
  c = dongHo();
  x = giaCuaSo();
  bao.length = 0;
  h = await moThuGon('S1', { w: x.w, ...c, nap, khiDong: (e) => bao.push(e) });
  h.dong();
  assert.equal(x.goi.dongPip, 1);
  assert.deepEqual(bao, [{ kieu: 'pip' }]);
});

test('moThuGon (la-qa P2): requestWindow ném lỗi đồng bộ vẫn rơi về cửa sổ phụ, không reject', async () => {
  const c = dongHo();
  const x = giaCuaSo();
  x.w.documentPictureInPicture.requestWindow = () => { throw Object.assign(new Error('x'), { name: 'NotAllowedError' }); };
  const h = await moThuGon('S1', { w: x.w, ...c, nap: async () => {} });
  assert.equal(h.kieu, 'popup');
  assert.equal(h.loiPip, 'NotAllowedError');
  assert.equal(x.goi.open.length, 1);
});

test('moThuGon (la-qa P2): người dùng đóng PiP lúc đang nạp → khiDong một lần, promise xong, không gắn giao diện, không mở popup', async () => {
  for (const cach of ['pagehide', 'closed']) {
    const c = dongHo();
    const x = giaCuaSo();
    const bao = [];
    let tha;
    let gan = null;
    const nap = (pip, sid, { conMo }) => new Promise((r) => { tha = r; }).then(() => { gan = conMo(); });
    const hua = moThuGon('S1', { w: x.w, ...c, nap, khiDong: (e) => bao.push(e), napToiDaMs: 60000 });
    await xa();
    assert.ok(tha, 'đang nạp');
    if (cach === 'pagehide') x.nghe.pagehide();
    else { x.cuaSoPip.closed = true; c.hen.find((t) => t?.ms === 500).fn(); }
    const h = await hua;
    assert.equal(h.kieu, 'pip');
    assert.equal(h.daDong, true);
    assert.deepEqual(bao, [{ kieu: 'pip' }], cach);
    assert.equal(x.goi.open.length, 0);
    tha();
    await xa();
    assert.equal(gan, false, 'nạp xong muộn: conMo() false nên không gắn');
    x.nghe.pagehide?.();
    h.dong();
    assert.deepEqual(bao, [{ kieu: 'pip' }], 'không báo lần hai');
  }
});

test('moThuGon (la-qa P2): nạp quá hạn thì đóng PiP, mở cửa sổ phụ, không báo đóng PiP', async () => {
  const c = dongHo();
  const x = giaCuaSo();
  const bao = [];
  const h = await moThuGon('S1', { w: x.w, ...c, nap: () => new Promise(() => {}), khiDong: (e) => bao.push(e), napToiDaMs: 20 });
  assert.equal(h.kieu, 'popup');
  assert.equal(h.loiPip, 'het_gio');
  assert.equal(x.goi.dongPip, 1);
  assert.equal(x.goi.open.length, 1);
  x.nghe.pagehide();
  assert.deepEqual(bao, [], 'đóng PiP do moThuGon bỏ thì không báo');
  h.dong();
  assert.deepEqual(bao, [{ kieu: 'popup' }]);
});

test('napVaoPip (la-qa thấp): đóng PiP lúc đang đọc text hoặc đang nạp CSS thì không parse/append vào document đã đóng', async () => {
  const taoPip = () => {
    const ghi = { append: 0, parse: 0, link: null };
    const el = () => ({ dataset: {}, append: () => { ghi.append++; } });
    const document = {
      documentElement: {}, head: { append: (l) => { ghi.append++; ghi.link = l; } }, body: el(),
      createElement: () => ({}), importNode: (n) => n,
    };
    document.body.append = () => { ghi.append++; };
    return { pip: { closed: false, document }, ghi };
  };
  const taoW = (text) => ({
    fetch: async () => ({ ok: true, text }),
    DOMParser: class { parseFromString() { ghiChung.parse++; return { title: 't', body: { dataset: {}, querySelectorAll: () => [], childNodes: [] } }; } },
  });
  const ghiChung = { parse: 0 };
  const goc = new URL('http://127.0.0.1/');
  // 1) đóng trong lúc r.text() chưa xong
  let tha;
  const a = taoPip();
  let mo = true;
  const p1 = napVaoPip(a.pip, 'S1', { w: taoW(() => new Promise((r) => { tha = r; })), goc, conMo: () => mo });
  await xa();
  mo = false;
  tha('<html><body></body></html>');
  await assert.rejects(p1, /đã đóng/);
  assert.equal(ghiChung.parse, 0, 'không parse');
  assert.equal(a.ghi.append, 0, 'không append');
  // 2) đóng trong lúc mini.css đang nạp: không import/gắn mini.js
  const b = taoPip();
  mo = true;
  const p2 = napVaoPip(b.pip, 'S1', { w: taoW(async () => '<html></html>'), goc, conMo: () => mo });
  for (let i = 0; i < 20 && !b.ghi.link; i++) await xa();
  assert.ok(b.ghi.link, 'đã thêm <link> mini.css');
  mo = false;
  b.ghi.link.onload();
  await assert.rejects(p2, /đã đóng/);
});

test('Nghe thử (ui-copy 26, la-po 4743641): chờ âm "Đang chuẩn bị mẫu…", có âm "Đang phát mẫu…", Hủy bật; ưu tiên dưới mất kết nối/tạm dừng nghe', () => {
  const cho = chuanTrangThai({ ...ST, luot: 'chuan_bi_mau' });
  const phat = chuanTrangThai({ ...ST, luot: 'phat_mau' });
  assert.equal(cho.luot, 'chuan_bi_mau', 'giá trị hợp lệ, không rơi về "nghe"');
  assert.equal(phat.luot, 'phat_mau');
  assert.equal(tieuDe(cho), 'Đang chuẩn bị mẫu…');
  assert.equal(tieuDe(phat), 'Đang phát mẫu…');
  assert.equal(sacThai(phat), 'noi');
  for (const st of [cho, phat]) {
    const m = moTa({ st, mat: false });
    assert.equal(m.huy.tat, false, 'Hủy dừng mẫu');
    assert.notEqual(m.tieuDe, 'Đang nghe');
    assert.equal(tieuDe({ ...st, nghe: 'tam_dung' }), 'Đã tạm dừng nghe');
    assert.equal(tieuDe({ ...st, ket_noi: false }), CHU.matKetNoi);
    assert.equal(tieuDe({ ...st, het_tien: true }), CHU.hetTien);
  }
});

test('C03: phiên bật mà chưa có micro → nghe="chua_san_sang": "Micro chưa sẵn sàng", cảnh báo, khoá nút nghe, không coi là tạm dừng', () => {
  const st = chuanTrangThai({ ...ST, luot: 'nghe', nghe: 'chua_san_sang' });
  assert.equal(st.nghe, 'chua_san_sang', 'giá trị hợp lệ, không rơi về dang_nghe');
  assert.equal(tieuDe(st), 'Micro chưa sẵn sàng');
  assert.equal(CHU.micChuaSanSang, 'Micro chưa sẵn sàng');
  assert.doesNotMatch(tieuDe(st), /Đang thử|tạm dừng/i);
  assert.equal(sacThai(st), 'canh-bao');
  const m = moTa({ st, mat: false });
  assert.equal(m.nghe.tat, true);
  assert.equal(m.nghe.chu, 'Tạm dừng nghe', 'không đổi thành "Tiếp tục nghe" như khi tạm dừng');
  assert.equal(m.nhin.tat, false, 'nút nhìn không bị ảnh hưởng');
  // ưu tiên: mất kết nối / phiên dừng / trần tiền đứng trước; đứng trước tạm dừng nghe và trạng thái lượt
  assert.equal(tieuDe({ ...st, ket_noi: false }), CHU.matKetNoi);
  assert.equal(tieuDe({ ...st, phien: 'da_dung' }), CHU.daDung);
  assert.equal(tieuDe({ ...st, het_tien: true }), CHU.hetTien);
  assert.equal(tieuDe({ ...st, luot: 'noi' }), 'Micro chưa sẵn sàng');
  assert.equal(tieuDe({ ...st, luot: 'phat_mau' }), 'Micro chưa sẵn sàng');
  // dang_nghe / tam_dung giữ như cũ
  assert.equal(tieuDe({ ...st, nghe: 'tam_dung' }), 'Đã tạm dừng nghe');
  assert.equal(chuanTrangThai({ ...ST, nghe: 'la' }).nghe, 'dang_nghe');
});
