// T5.49: nhắc mức thu micro (L-20: 50%).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { nhacMucThu, LENH_MUC_THU, LENH_BO_TAT_TIENG, GHI_CHU_NGUON } from '../mic-level.js';

test('mức 0.50 thì không nhắc; mức khác thì nhắc kèm lệnh đặt về 0.5', () => {
  assert.equal(nhacMucThu({ volume: 0.5, muted: false, expected: 0.5, ok: true }), null);
  assert.equal(nhacMucThu({ volume: 0.51, muted: false, expected: 0.5, ok: true }), null);   // trong ngưỡng ±0,02
  const n = nhacMucThu({ volume: 1.0, muted: false, expected: 0.5, ok: false });
  assert.match(n.chu, /^Mức thu micro đang là 100%, nên để 50%\./);
  assert.equal(n.lenh, 'wpctl set-volume @DEFAULT_AUDIO_SOURCE@ 0.5');
  assert.equal(n.lenh, LENH_MUC_THU);
  assert.equal(n.ghiChu, GHI_CHU_NGUON);                    // la-voice: nguồn thu mặc định, có thể khác micro Firefox
  assert.match(GHI_CHU_NGUON, /micro mặc định/);
  assert.match(nhacMucThu({ volume: 0.35, muted: false, expected: 0.5, ok: false }).chu, /đang là 35%/);
});

test('micro bị tắt tiếng trong hệ thống: nhắc lệnh bỏ tắt tiếng (kể cả khi mức đúng 0.50)', () => {
  const n = nhacMucThu({ volume: 0.5, muted: true, expected: 0.5, ok: false });
  assert.equal(n.lenh, LENH_BO_TAT_TIENG);
  assert.match(n.chu, /tắt tiếng/);
  assert.equal(n.ghiChu, GHI_CHU_NGUON);
});

test('không đọc được (thiếu số, số lạ, tin rỗng) thì không nhắc', () => {
  for (const m of [null, {}, { volume: null }, { volume: Number.NaN }, { volume: '1.0' }]) assert.equal(nhacMucThu(m), null);
});
