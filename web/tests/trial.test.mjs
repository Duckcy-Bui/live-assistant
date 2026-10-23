// T5.65: khung Nhật ký dùng thử — chữ trạng thái và danh sách loại cứu tay (khớp RESCUE_KINDS của máy chủ).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { LOAI_CUU, GHI_CHU_MAX, chuThoiLuong, chuTrangThai } from '../trial.js';

test('loại cứu tay đúng 6 mã như server/app/trial_log.py RESCUE_KINDS; ghi chú tối đa 300 ký tự', () => {
  assert.deepEqual(LOAI_CUU.map(([id]) => id), ['ctrl_c', 'reload_page', 'reopen_firefox', 'restart_service', 'reboot', 'other']);
  assert.equal(GHI_CHU_MAX, 300);
});

test('thời lượng: dưới 1 giờ ghi phút, từ 1 giờ ghi giờ + phút', () => {
  assert.equal(chuThoiLuong(0), '0 phút');
  assert.equal(chuThoiLuong(59 * 60 + 59), '59 phút');
  assert.equal(chuThoiLuong(3600 + 5 * 60), '1 giờ 5 phút');
  assert.equal(chuThoiLuong(undefined), '0 phút');
});

test('trạng thái: đang dùng/đang nghỉ; 0 cứu tay chỉ nói "đã kiểm" khi người dùng đã bấm', () => {
  const luc = new Date(2026, 9, 24, 8, 5).getTime();
  assert.equal(chuTrangThai({ using: true, since_ms: luc, today: { use_s: 3900, rescues: 2, incidents: 1 } }),
    'Đang dùng thật từ 08:05. Hôm nay: 1 giờ 5 phút dùng thật · cứu tay 2 lần · 1 sự cố.');
  assert.equal(chuTrangThai({ using: false, since_ms: null, today: { use_s: 0, rescues: 0, rescue_none_checked: false } }),
    'Đang nghỉ. Hôm nay: 0 phút dùng thật · chưa ghi lần cứu tay nào.');
  assert.equal(chuTrangThai({ using: false, today: { use_s: 600, rescues: 0, rescue_none_checked: true } }),
    'Đang nghỉ. Hôm nay: 10 phút dùng thật · đã kiểm: không phải cứu tay.');
  assert.equal(chuTrangThai(null), '');
});
