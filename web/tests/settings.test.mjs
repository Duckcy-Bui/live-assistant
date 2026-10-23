import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { thayDoi, chuApDung, nhanModel, modelChoChon } from '../settings.js';

test('thayDoi chỉ gửi khoá khác giá trị máy chủ; null = về mặc định', () => {
  const dang = { tts_voice: null, inhibit: 'suspend', voice_commands: false };
  assert.deepEqual(thayDoi(dang, { tts_voice: null, inhibit: 'suspend', voice_commands: false }), {});
  assert.deepEqual(thayDoi(dang, { tts_voice: 'Ngọc Huyền', inhibit: false, voice_commands: false }), { tts_voice: 'Ngọc Huyền', inhibit: false });
});

test('chuApDung báo phần đã lưu nhưng chưa có tác dụng', () => {
  assert.equal(chuApDung({ tts_voice: 'now' }, ['tts_voice']), 'Đã lưu cài đặt.');
  assert.equal(chuApDung({ voice_commands: 'pending' }, ['voice_commands', 'inhibit']),
    'Đã lưu cài đặt. Lệnh nói chưa có hiệu lực ở phiên này.');
});

test('T4.88: nhãn model lấy tiền ước tính của máy chủ; model chưa dùng được ghi lý do', () => {
  assert.equal(nhanModel({ name: 'Sonnet 5.5', available: true, est_vnd_per_turn: 19 }), 'Sonnet 5.5 — khoảng 19đ/lượt');
  assert.equal(nhanModel({ name: 'Haiku 4.5', available: true, est_vnd_per_turn: 9.46 }), 'Haiku 4.5 — khoảng 9,5đ/lượt');
  assert.equal(nhanModel({ name: 'Haiku 5.5', available: false, reason: 'no_key' }), 'Haiku 5.5 — chưa dùng được: chưa có khóa truy cập cho model này');
  assert.equal(nhanModel({ name: 'X', available: false, reason: 'no_price' }), 'X — chưa dùng được: chưa có bảng giá của shop cho model này');
  assert.equal(nhanModel({ name: 'X', available: false, reason: 'khac' }), 'X — chưa dùng được: chưa sẵn sàng');
  assert.equal(nhanModel({ name: 'X', available: true, est_vnd_per_turn: null }), 'X — chưa ước tính được tiền');
  assert.equal(chuApDung({ light_model: 'pending' }, ['light_model']), 'Đã lưu cài đặt. Model trả lời chưa có hiệu lực ở phiên này.');
});

test('T5.57: model chỉ dùng làm nguồn dự phòng không vào ô chọn model lượt thường', () => {
  const ds = [{ id: 'a', name: 'Haiku 4.5', available: true }, { id: 'b', name: 'Model B', available: false, reason: 'fallback_only' },
    { id: 'c', name: 'Haiku 5.5', available: false, reason: 'no_key' }];
  assert.deepEqual(modelChoChon(ds).map((m) => m.id), ['a', 'c']);
  assert.deepEqual(modelChoChon(undefined), []);
});

// ---------- T5.92/T5.93 (L-53): khung Cài đặt mới ----------
import { chuNgheThu, chuTien, CAU_NGHE_THU, NGHE_THU_CACH_MS, CHU_DANG_PHAT_MAU, CHU_CHUAN_BI_MAU, CHU_CHUA_PHAT_MAU,
  MAU_CHO_TOI_DA_MS, MAU_PHAT_TOI_DA_MS, taoCaiDat } from '../settings.js';

test('chuNgheThu theo ui-copy 26 (4070074): nhận yêu cầu = đang chuẩn bị; bảng lỗi theo mã; mã lạ câu chung', () => {
  assert.equal(chuNgheThu({ ok: true }), 'Đang chuẩn bị mẫu…');
  assert.equal(chuNgheThu({ ok: false, code: 'busy' }), 'Đang có lượt nói hoặc trả lời. Chờ xong rồi nghe thử.');
  assert.equal(chuNgheThu({ ok: false, code: 'rate_limited' }), 'Chờ ít nhất 3 giây rồi bấm Nghe thử.');
  assert.equal(chuNgheThu({ ok: false, code: 'bad_voice' }), 'Giọng này không có trong danh sách. Chọn lại giọng.');
  for (const code of ['no_local_tts', 'tts_local_unavailable']) {
    assert.equal(chuNgheThu({ ok: false, code }), 'Giọng trong máy chưa sẵn sàng. Chưa phát được mẫu giọng.');
  }
  for (const code of ['bad_text', 'no_turn', 'xyz']) assert.equal(chuNgheThu({ ok: false, code }), 'Chưa phát được mẫu giọng.');
  assert.equal(CAU_NGHE_THU, 'Xin chào. Đây là giọng đọc bạn đang nghe thử.');
});

test('chuTien: số máy chủ, cảnh báo từ 80%, thiếu số thì "—"', () => {
  assert.deepEqual(chuTien({ tran_vnd: 20000, da_dung_vnd: 3456 }),
    { tran: '20.000đ', daDung: '3.456đ (17%)', pct: 17.28, canhBao: false });
  assert.equal(chuTien({ tran_vnd: 20000, da_dung_vnd: 16000 }).canhBao, true);
  assert.equal(chuTien({ tran_vnd: 20000, da_dung_vnd: 25000 }).pct, 100);
  assert.deepEqual(chuTien(null), { tran: '—', daDung: '—', pct: null, canhBao: false });
});

function giaDom() {
  const el = {};
  const $ = (id) => (el[id] ??= { id, hidden: false, disabled: false, textContent: '', value: '', open: true, style: {},
    classList: { toggle(c, on) { this[c] = on; } }, append() {} });
  globalThis.document = { querySelectorAll: () => [] };
  return { el, $ };
}

test('Nghe thử: gửi tts_preview với giọng ở ô (rỗng = null), khoá nút, nhận kết quả đúng request_id', () => {
  const { el, $ } = giaDom();
  const gui = [];
  const cd = taoCaiDat({ $, gui: (m) => gui.push(m) });
  $('cd-giong').value = 'Mai Anh';
  el['cd-nghe-thu'].onclick();
  assert.deepEqual({ ...gui[0], request_id: 'x' }, { type: 'tts_preview', request_id: 'x', voice: 'Mai Anh', text: CAU_NGHE_THU });
  assert.equal(el['cd-nghe-thu'].disabled, true);
  assert.equal(cd.nhanNgheThu({ request_id: 'khac', ok: true }), false);
  assert.equal(cd.nhanNgheThu({ request_id: gui[0].request_id, ok: false, code: 'busy' }), true);
  assert.equal(el['cd-nghe-thu-chu'].textContent, 'Đang có lượt nói hoặc trả lời. Chờ xong rồi nghe thử.');
  cd.dangPhatMau();
  assert.equal(el['cd-nghe-thu-chu'].textContent, CHU_DANG_PHAT_MAU);
  cd.xongMau();
  assert.equal(el['cd-nghe-thu-chu'].textContent, '');
  $('cd-giong').value = '';
  el['cd-nghe-thu'].onclick();
  assert.equal(gui[1].voice, null);
  assert.ok(NGHE_THU_CACH_MS >= 3000);
});

test('Về phiên đóng khung (hoặc gọi veVePhien); capNhatTien vẽ thanh và cảnh báo', () => {
  const { el, $ } = giaDom();
  const cd = taoCaiDat({ $, gui: () => {} });
  el['cd-ve-phien'].onclick();
  assert.equal(el['cai-dat'].open, false);
  let goi = 0;
  const { el: el2, $: $2 } = giaDom();
  taoCaiDat({ $: $2, gui: () => {}, veVePhien: () => goi++ });
  el2['cd-ve-phien'].onclick();
  assert.equal(goi, 1);
  cd.capNhatTien({ tran_vnd: 20000, da_dung_vnd: 17000 });
  assert.equal(el['cd-da-dung'].textContent, '17.000đ (85%)');
  assert.equal(el['cd-thanh-day'].style.width, '85%');
  assert.equal(el['cd-thanh-day'].classList['canh-bao'], true);
});

// Hẹn giờ giả: chạy tay bằng chay(ms).
function giaHen() {
  let t = 0;
  let id = 0;
  const hen = new Map();
  return {
    henGio: (fn, ms) => { hen.set(++id, { fn, at: t + ms }); return id; },
    huyHen: (i) => { hen.delete(i); },
    chay(ms) {
      t += ms;
      for (const [i, h] of [...hen].sort((a, b) => a[1].at - b[1].at)) if (h.at <= t && hen.delete(i)) h.fn();
    },
  };
}

test('Nghe thử: không có tts_start sau 8 s thì báo chưa phát được; đang phát quá 20 s thì xoá chữ; kết quả muộn bị bỏ', () => {
  const { el, $ } = giaDom();
  const h = giaHen();
  const gui = [];
  const cd = taoCaiDat({ $, gui: (m) => { gui.push(m); return true; }, ...h });
  el['cd-nghe-thu'].onclick();
  assert.equal(cd.nhanNgheThu({ request_id: gui[0].request_id, ok: true }), true);
  assert.equal(el['cd-nghe-thu-chu'].textContent, CHU_CHUAN_BI_MAU);
  h.chay(MAU_CHO_TOI_DA_MS - 1);
  assert.equal(el['cd-nghe-thu-chu'].textContent, CHU_CHUAN_BI_MAU);
  h.chay(1);
  assert.equal(el['cd-nghe-thu-chu'].textContent, CHU_CHUA_PHAT_MAU);
  assert.equal(el['cd-nghe-thu'].disabled, false, 'nút đã mở lại sau 3 s');
  // lần 2: không có kết quả, hết giờ rồi kết quả mới đến thì bị bỏ
  el['cd-nghe-thu'].onclick();
  h.chay(MAU_CHO_TOI_DA_MS);
  assert.equal(cd.nhanNgheThu({ request_id: gui[1].request_id, ok: true }), false);
  assert.equal(el['cd-nghe-thu-chu'].textContent, CHU_CHUA_PHAT_MAU);
  // lần 3: có âm rồi mất tts_end
  h.chay(NGHE_THU_CACH_MS);
  el['cd-nghe-thu'].onclick();
  cd.dangPhatMau();
  cd.nhanNgheThu({ request_id: gui[2].request_id, ok: true });
  assert.equal(el['cd-nghe-thu-chu'].textContent, CHU_DANG_PHAT_MAU, 'kết quả ok đến sau tts_start không lùi chữ');
  h.chay(MAU_CHO_TOI_DA_MS);
  assert.equal(el['cd-nghe-thu-chu'].textContent, CHU_DANG_PHAT_MAU, 'đã có âm: hẹn 8 s không áp dụng');
  h.chay(MAU_PHAT_TOI_DA_MS);
  assert.equal(el['cd-nghe-thu-chu'].textContent, '');
  // lần 4: phát xong bình thường thì hẹn giờ bị huỷ
  h.chay(NGHE_THU_CACH_MS);
  el['cd-nghe-thu'].onclick();
  cd.dangPhatMau();
  cd.xongMau();
  el['cd-nghe-thu-chu'].textContent = 'x';
  h.chay(MAU_PHAT_TOI_DA_MS);
  assert.equal(el['cd-nghe-thu-chu'].textContent, 'x');
});

test('Nghe thử: gui() trả false thì báo ngay, không chờ kết quả; welcome mới xoá trạng thái cũ', () => {
  const { el, $ } = giaDom();
  const h = giaHen();
  let duoc = false;
  const gui = [];
  const cd = taoCaiDat({ $, gui: (m) => { gui.push(m); return duoc; }, ...h });
  el['cd-nghe-thu'].onclick();
  assert.equal(el['cd-nghe-thu-chu'].textContent, CHU_CHUA_PHAT_MAU);
  assert.equal(cd.nhanNgheThu({ request_id: gui[0].request_id, ok: true }), false, 'không chờ yêu cầu chưa gửi');
  duoc = true;
  h.chay(NGHE_THU_CACH_MS);
  el['cd-nghe-thu'].onclick();
  assert.equal(el['cd-nghe-thu-chu'].textContent, CHU_CHUAN_BI_MAU);
  cd.batDau(null, { quanSat: false, ghiNho: false });     // welcome mới
  assert.equal(el['cd-nghe-thu-chu'].textContent, '');
  assert.equal(el['cd-nghe-thu'].disabled, false);
  assert.equal(cd.nhanNgheThu({ request_id: gui[1].request_id, ok: false, code: 'busy' }), false, 'kết quả của phiên cũ bị bỏ');
  h.chay(MAU_CHO_TOI_DA_MS);
  assert.equal(el['cd-nghe-thu-chu'].textContent, '', 'hẹn giờ cũ đã huỷ');
});

test('Lưu cài đặt: gui() trả false thì báo chưa lưu được ngay và mở lại nút Lưu', () => {
  const { el, $ } = giaDom();
  globalThis.Option ??= class { constructor(text, value) { Object.assign(this, { text, value }); } };
  const cd = taoCaiDat({ $, gui: () => false });
  $('cd-giong'); $('cd-model');
  globalThis.document.querySelector = () => null;
  cd.batDau({ revision: 1, values: { tts_voice: null, inhibit: 'suspend', voice_commands: false, light_model: null },
    overridden: [], applied: {} }, { quanSat: false, ghiNho: false });
  $('cd-giong').value = 'Mai Anh';
  el['cd-luu'].onclick();
  assert.equal(el['cd-thong-bao'].textContent, 'Chưa lưu được cài đặt.');
  assert.equal(el['cd-luu'].disabled, false);
  assert.equal(cd.nhanKetQua({ request_id: 'bat-ky', ok: true }), false);
});

test('R08: câu riêng tư giọng đọc trong Cài đặt theo welcome.privacy, không ghi cứng ShopAIKey', () => {
  const { el, $ } = giaDom();
  const cd = taoCaiDat({ $, gui: () => true });
  const cong = (privacy) => ({ quanSat: false, ghiNho: false, privacy });
  cd.batDau(null, cong({ tts_mode: 'local', tts: null }));
  assert.equal(el['cd-rieng-tu-giong'].textContent, 'Giọng đọc chỉ chạy trong máy; chữ câu trả lời không gửi ra ngoài để tạo giọng.');
  assert.doesNotMatch(el['cd-rieng-tu-giong'].textContent, /shop/i, 'chuỗi chỉ trong máy: không có câu gửi shop');
  cd.batDau(null, cong({ tts_mode: 'shop', tts: 'ShopAIKey (gpt-4o-mini-tts)' }));
  assert.match(el['cd-rieng-tu-giong'].textContent, /gửi tới ShopAIKey \(gpt-4o-mini-tts\)\.$/);
  cd.batDau(null, cong({ tts_mode: 'shop', tts: 'Dịch vụ khác' }));
  assert.match(el['cd-rieng-tu-giong'].textContent, /gửi tới Dịch vụ khác\.$/);
  cd.batDau(null, cong({ tts_mode: 'fake' }));
  assert.equal(el['cd-rieng-tu-giong'].textContent, 'Không gửi ra ngoài (chế độ giả).');
  cd.batDau(null, cong(undefined));                       // app chưa truyền privacy: câu chung, không tên dịch vụ
  assert.doesNotMatch(el['cd-rieng-tu-giong'].textContent, /ShopAIKey|gpt-4o/);
  const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  assert.doesNotMatch(html, /ShopAIKey|gpt-4o-mini-tts/, 'index.html không ghi cứng tên dịch vụ');
});
