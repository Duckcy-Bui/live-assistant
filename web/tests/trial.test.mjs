// T5.65: khung Nhật ký dùng thử — chữ trạng thái và danh sách loại cứu tay (khớp RESCUE_KINDS của máy chủ).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { LOAI_CUU, GHI_CHU_MAX, KHONG_CO_SO, chuThoiLuong, chuTrangThai, chuLoi } from '../trial.js';

test('loại cứu tay đúng 6 mã như server/app/trial_log.py RESCUE_KINDS; ghi chú tối đa 300 ký tự', () => {
  assert.deepEqual(LOAI_CUU.map(([id]) => id), ['ctrl_c', 'reload_page', 'reopen_firefox', 'restart_service', 'reboot', 'other']);
  assert.deepEqual(LOAI_CUU.map(([, ten]) => ten), ['Ctrl+C rồi chạy lại app', 'Tải lại trang', 'Mở lại Firefox',
    'Khởi động lại dịch vụ của app', 'Khởi động lại máy', 'Khác']);   // ui-copy 22
  assert.equal(GHI_CHU_MAX, 300);
});

test('thời lượng: dưới 1 giờ ghi phút, từ 1 giờ ghi giờ + phút', () => {
  assert.equal(chuThoiLuong(0), '0 phút');
  assert.equal(chuThoiLuong(59 * 60 + 59), '59 phút');
  assert.equal(chuThoiLuong(3600 + 5 * 60), '1 giờ 5 phút');
  assert.equal(chuThoiLuong(undefined), '0 phút');
});

test('trạng thái (ui-copy 22): có cứu thì ưu tiên số lần; 0 chỉ nói "đã kiểm" khi người dùng đã bấm', () => {
  const luc = new Date(2026, 9, 24, 8, 5).getTime();
  assert.equal(chuTrangThai({ using: true, since_ms: luc, today: { use_s: 3900, rescues: 2, rescue_none_checked: true, incidents: 1 } }),
    'Đang ghi thời gian dùng thật từ 08:05. Hôm nay đã ghi: 1 giờ 5 phút dùng thật · cứu bằng tay 2 lần · đã ghi 1 sự cố.');
  assert.equal(chuTrangThai({ using: false, since_ms: null, today: { use_s: 0, rescues: 0, rescue_none_checked: false } }),
    'Đang nghỉ. Hôm nay đã ghi: 0 phút dùng thật · chưa ghi lần cứu bằng tay nào.');
  assert.equal(chuTrangThai({ using: false, today: { use_s: 600, rescues: 0, rescue_none_checked: true } }),
    'Đang nghỉ. Hôm nay đã ghi: 10 phút dùng thật · đã kiểm: chưa phải cứu bằng tay.');
});

test('thiếu số liệu tin cậy: không tự thay bằng 0 hay "Đang nghỉ"', () => {
  for (const st of [null, {}, { using: false }, { using: 'x', today: { use_s: 0, rescues: 0 } },
    { using: false, today: { use_s: Number.NaN, rescues: 0 } }, { using: true, since_ms: null, today: { use_s: 0, rescues: 0 } }]) {
    assert.equal(chuTrangThai(st), KHONG_CO_SO);
  }
  assert.equal(KHONG_CO_SO, 'Chưa có số liệu nhật ký dùng thử.');
});

test('câu lỗi: câu chốt của máy chủ hiện nguyên; lý do khác có tiền tố; không lý do thì câu chung', () => {
  assert.equal(chuLoi({ code: 'invalid', message: 'Chọn cách đã cứu app trước khi ghi.' }), 'Chọn cách đã cứu app trước khi ghi.');
  assert.equal(chuLoi({ code: 'unsupported', message: 'Máy chủ chưa bật nhật ký dùng thử.' }), 'Máy chủ chưa bật nhật ký dùng thử.');
  assert.equal(chuLoi({ code: 'io', message: 'Ổ đĩa đầy.' }), 'Chưa ghi được: Ổ đĩa đầy.');
  assert.equal(chuLoi({ ok: false }), 'Chưa ghi được. Thử lại.');
});

// ---------- review la-voice T5.65 (CAO 1): không khoá nút mãi ----------
import { taoNhatKyDungThu, CAU_CHUA_GUI, CAU_CHUA_CHAC } from '../trial.js';

globalThis.Option ??= class { constructor(text, value) { Object.assign(this, { text, value }); } };   // node không có DOM

function dungKhung(guiDuoc) {
  const els = {};
  const $ = (id) => (els[id] ??= { id, hidden: false, disabled: false, checked: true, value: '', textContent: '', maxLength: 0,
    append() {}, onclick: null, onchange: null });
  const hen = [];
  const daGui = [];
  const k = taoNhatKyDungThu({ $, gui: (m) => { daGui.push(m); return guiDuoc(); },
    henGio: (f, ms) => { hen.push({ f, ms, huy: false }); return hen.length - 1; }, huyHen: (i) => { if (hen[i]) hen[i].huy = true; } });
  k.batDau({ using: false, since_ms: null, today: { use_s: 0, rescues: 0 } });
  return { $, k, hen, daGui };
}

test('chưa gửi được (socket chưa sẵn sàng): không đặt chờ, không khoá nút, báo mất kết nối', () => {
  const { $, hen } = dungKhung(() => false);
  $('dt-bat-dau').onclick();
  assert.equal($('dt-thong-bao').textContent, CAU_CHUA_GUI);
  assert.equal(hen.length, 0);
  assert.equal($('dt-bat-dau').disabled, false);
});

test('mất trial_result: sau 5 s mở khoá, báo chưa chắc đã ghi; kết quả đến muộn bị bỏ', () => {
  const { $, k, hen, daGui } = dungKhung(() => true);
  $('dt-khong-cuu').onclick();
  assert.equal($('dt-khong-cuu').disabled, true);
  assert.equal(hen[0].ms, 5000);
  hen[0].f();
  assert.equal($('dt-thong-bao').textContent, CAU_CHUA_CHAC);
  assert.equal($('dt-khong-cuu').disabled, false);
  assert.equal(k.nhanKetQua({ request_id: daGui[0].request_id, ok: true }), false);
});

test('welcome (nối lại) xoá yêu cầu còn chờ, huỷ hẹn giờ, báo chưa chắc đã ghi', () => {
  const { $, k, hen } = dungKhung(() => true);
  $('dt-bat-dau').onclick();
  assert.equal($('dt-nghi').disabled, true);
  k.batDau({ using: true, since_ms: Date.now(), today: { use_s: 10, rescues: 0 } });
  assert.equal(hen[0].huy, true);
  assert.equal($('dt-thong-bao').textContent, CAU_CHUA_CHAC);
  assert.equal($('dt-nghi').disabled, false);
});

test('kết quả đúng lúc: huỷ hẹn giờ, báo đã ghi; write_failed hiện lý do máy chủ, giữ ô ghi chú', () => {
  const { $, k, hen, daGui } = dungKhung(() => true);
  $('dt-loai-cuu').value = 'ctrl_c';
  $('dt-ghi-chu-cuu').value = 'treo';
  $('dt-cuu').onclick();
  k.nhanKetQua({ request_id: daGui[0].request_id, ok: false, code: 'write_failed', message: 'máy chủ không ghi được tệp nhật ký trong máy',
    state: { using: false, today: { use_s: 0, rescues: 0 } } });
  assert.equal(hen[0].huy, true);
  assert.equal($('dt-thong-bao').textContent, 'Chưa ghi được: máy chủ không ghi được tệp nhật ký trong máy.');
  assert.equal($('dt-ghi-chu-cuu').value, 'treo');
});

test('kết quả đến muộn: không báo "Đã ghi" nhưng vẫn làm mới dòng trạng thái từ state', () => {
  const { $, k, hen, daGui } = dungKhung(() => true);
  $('dt-bat-dau').onclick();
  hen[0].f();                                              // hết 5 s
  assert.equal($('dt-thong-bao').textContent, CAU_CHUA_CHAC);
  const luc = new Date(2026, 9, 24, 9, 0).getTime();
  assert.equal(k.nhanKetQua({ type: 'trial_result', request_id: daGui[0].request_id, ok: true,
    state: { using: true, since_ms: luc, today: { use_s: 60, rescues: 0 } } }), false);
  assert.equal($('dt-thong-bao').textContent, CAU_CHUA_CHAC);
  assert.ok($('dt-trang-thai').textContent.startsWith('Đang ghi thời gian dùng thật từ 09:00.'));
});

test('ui-copy 22 bổ sung: kết quả trùng (duplicate) — ok thì "đã được ghi trước đó", lỗi thì "lần gửi trước chưa ghi được"', () => {
  assert.equal(CAU_CHUA_GUI, 'Chưa gửi được vì trang đang mất kết nối. Thử lại khi đã kết nối.');
  const { $, k, daGui } = dungKhung(() => true);
  $('dt-khong-cuu').onclick();
  k.nhanKetQua({ request_id: daGui[0].request_id, ok: true, duplicate: true, state: { using: false, today: { use_s: 0, rescues: 0 } } });
  assert.equal($('dt-thong-bao').textContent, 'Thao tác này đã được ghi trước đó; không ghi thêm lần nữa.');
  assert.equal(chuLoi({ ok: false, duplicate: true, code: 'write_failed', message: 'máy chủ không ghi được tệp nhật ký trong máy' }),
    'Lần gửi trước chưa ghi được: máy chủ không ghi được tệp nhật ký trong máy.');
  assert.equal(chuLoi({ ok: false, duplicate: true }), 'Lần gửi trước chưa ghi được. Kiểm lại trước khi thử lần mới.');
});
