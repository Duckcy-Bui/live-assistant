import { test } from 'node:test';
import assert from 'node:assert/strict';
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
