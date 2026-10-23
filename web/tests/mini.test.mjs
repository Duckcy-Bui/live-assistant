// T5.94 cửa sổ "Thu gọn nổi": cầu nối BroadcastChannel (kênh giả đồng bộ + một lần kênh thật của node), chữ theo
// ui-copy mục 26, mất trang chính, và trang mini.html (id, cỡ chữ, nhãn).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import {
  tenKenh, catCau, tieuDe, chuTien, chuHoSo, sacThai, chuanTrangThai, taoNguon, taoDich, moCuaSoNho,
  CHU, CAU_TOI_DA, MAT_SAU_MS, NHIP_MS, PHIEN_BAN,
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
  const dai = 'Bạn mở menu Tệp, chọn Xuất, rồi chọn định dạng PDF và bấm Lưu ở góc phải. '.repeat(5);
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
  assert.deepEqual(ve.at(-1), { st: null, mat: true }, 'chưa nghe gì: báo mất trang chính');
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
  assert.deepEqual(ack.data, { type: 'ack', v: PHIEN_BAN, id, ok: true });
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
  ngoai.postMessage({ type: 'cmd', v: PHIEN_BAN, sid: 'S1', id: 'x1', cmd: 'eval' }); await xa();
  assert.equal(log.find((m) => m.data.id === 'x1' && m.data.type === 'ack').data.code, 'unsupported');
  nguon.dong(); dich.dong();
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

test('moCuaSoNho dùng window.open dạng popup, tên theo kênh; không gọi documentPictureInPicture (giả thiết Firefox)', () => {
  // Giả thiết (docs/spike/t5.94-mini.md): Firefox chưa bật Document Picture-in-Picture cho trang web. Chưa kiểm trên
  // Firefox thật; nếu có thì cũng không dùng ở bản này.
  const goi = [];
  const w = {
    open: (...a) => { goi.push(a); return { closed: false }; },
    get documentPictureInPicture() { throw new Error('không được chạm'); },
  };
  assert.deepEqual(moCuaSoNho('S 1', { w }), { closed: false });
  assert.deepEqual(goi, [['mini.html?sid=S%201', 'la-mini-S1', 'popup,width=380,height=260']]);
  assert.equal(moCuaSoNho('S', { w: {} }), null, 'không có window.open thì trả null');
  assert.match(CHU.khongMoDuoc, /^Chưa mở được cửa sổ thu gọn\./);
  assert.doesNotMatch(CHU.khongMoDuoc, /bị chặn/, 'null chưa chứng minh bị chặn');
});

test('mini.html: đủ id, chữ ≥ 14px, màu qua biến, Hủy có tên "Hủy câu trả lời", nút ≥ 44px', () => {
  const trang = readFileSync(new URL('../mini.html', import.meta.url), 'utf8');
  const css = readFileSync(new URL('../mini.css', import.meta.url), 'utf8');
  // CSP style-src 'self': không có <style> hay style="" inline; kiểu nằm trong mini.css (T5.91 nối la-ui)
  assert.doesNotMatch(trang, /<style|style="/);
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
