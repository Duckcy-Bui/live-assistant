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
