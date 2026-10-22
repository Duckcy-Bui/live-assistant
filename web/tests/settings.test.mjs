import { test } from 'node:test';
import assert from 'node:assert/strict';
import { thayDoi, chuApDung } from '../settings.js';

test('thayDoi chỉ gửi khoá khác giá trị máy chủ; null = về mặc định', () => {
  const dang = { tts_voice: null, inhibit: 'suspend', voice_commands: false };
  assert.deepEqual(thayDoi(dang, { tts_voice: null, inhibit: 'suspend', voice_commands: false }), {});
  assert.deepEqual(thayDoi(dang, { tts_voice: 'ngoc_huyen', inhibit: false, voice_commands: false }), { tts_voice: 'ngoc_huyen', inhibit: false });
});

test('chuApDung báo phần đã lưu nhưng chưa có tác dụng', () => {
  assert.equal(chuApDung({ tts_voice: 'now' }, ['tts_voice']), 'Đã lưu cài đặt.');
  assert.equal(chuApDung({ voice_commands: 'pending' }, ['voice_commands', 'inhibit']),
    'Đã lưu. Chưa áp dụng được ngay cho lệnh nói; phần này sẽ có tác dụng khi hệ thống hỗ trợ.');
});
