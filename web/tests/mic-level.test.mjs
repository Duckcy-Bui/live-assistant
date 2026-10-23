// T5.49: nhắc mức thu micro (L-20: 50%), câu chữ ui-copy mục 21.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { nhacMucThu, LENH_MUC_THU, LENH_BO_TAT_TIENG, GHI_CHU_NGUON, GHI_CHU_TU_CHINH } from '../mic-level.js';

test('máy chủ báo đúng mức (ok) thì không nhắc; khác mức thì nhắc kèm lệnh đặt về 0.5', () => {
  assert.equal(nhacMucThu({ volume: 0.5, muted: false, expected: 0.5, ok: true }), null);
  assert.equal(nhacMucThu({ volume: 0.51, muted: false, expected: 0.5, ok: true }), null);   // trong ngưỡng ±0,02
  const n = nhacMucThu({ volume: 1.0, muted: false, expected: 0.5, ok: false });
  assert.equal(n.chu, 'Lúc bắt đầu phiên, mức thu micro mặc định của máy là 100%, khác mức 50% đã chốt. Bạn có thể chỉnh bằng lệnh dưới đây.');
  assert.equal(n.lenh, 'wpctl set-volume @DEFAULT_AUDIO_SOURCE@ 0.5');
  assert.equal(n.lenh, LENH_MUC_THU);
  assert.equal(n.ghiChu, `${GHI_CHU_NGUON} ${GHI_CHU_TU_CHINH}`);
  assert.equal(GHI_CHU_NGUON, 'Thông tin và các lệnh trên áp dụng cho micro mặc định của máy; nếu Firefox dùng micro khác, hãy kiểm tra đúng thiết bị trước khi chỉnh.');
  assert.equal(GHI_CHU_TU_CHINH, 'Trang không tự đổi mức thu hay bật micro. Thông tin được kiểm tra lại ở lần Bắt đầu tiếp theo.');
});

test('định dạng phần trăm: 35%, phần lẻ dùng dấu phẩy, 0 vẫn là 0%', () => {
  assert.match(nhacMucThu({ volume: 0.35, muted: false, ok: false }).chu, /máy là 35%,/);
  assert.match(nhacMucThu({ volume: 0.355, muted: false, ok: false }).chu, /máy là 35,5%,/);
  assert.match(nhacMucThu({ volume: 0, muted: false, ok: false }).chu, /máy là 0%,/);
});

test('micro bị tắt tiếng: nhắc tắt tiếng trước, lệnh bỏ tắt tiếng (kể cả khi mức đúng 0.50)', () => {
  const n = nhacMucThu({ volume: 0.5, muted: true, expected: 0.5, ok: false });
  assert.equal(n.chu, 'Lúc bắt đầu phiên, micro mặc định của máy bị tắt tiếng. Bạn có thể bật lại bằng lệnh dưới đây.');
  assert.equal(n.lenh, LENH_BO_TAT_TIENG);
  assert.equal(n.ghiChu, `${GHI_CHU_NGUON} ${GHI_CHU_TU_CHINH}`);
});

test('thiếu dữ liệu (thiếu số, số lạ, thiếu ok) thì không nhắc, không tự đoán', () => {
  for (const m of [null, {}, { volume: null, ok: false }, { volume: Number.NaN, ok: false }, { volume: '1.0', ok: false },
    { volume: 1.0 }, { volume: 1.0, ok: null }]) assert.equal(nhacMucThu(m), null);
});
