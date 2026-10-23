// Bộ lọc lỗi WS của smoke-ws: chỉ đúng 2 câu Firefox, đúng cổng smoke, đúng /ws, trong đúng khoảng.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { taoBoLocWs, locLoiWs } from './ws-loi-loc.mjs';

const CONG = 8774;
const khongNoi = `error: Firefox can’t establish a connection to the server at ws://127.0.0.1:${CONG}/ws.`;
const ngat = `error: The connection to ws://127.0.0.1:${CONG}/ws was interrupted while the page was loading.`;

test('nhận đúng 2 câu mong đợi (cả dấu nháy thẳng)', () => {
  const la = taoBoLocWs(CONG);
  assert.equal(la(khongNoi), 'khong_noi_duoc');
  assert.equal(la(khongNoi.replace('’', "'")), 'khong_noi_duoc');
  assert.equal(la(ngat), 'ngat_khi_tai_trang');
});

test('không nhận: cổng khác, endpoint khác, host khác, thêm chữ trước/sau, câu nằm trong lỗi khác, cảnh báo', () => {
  const la = taoBoLocWs(CONG);
  for (const dong of [
    khongNoi.replace(`:${CONG}/`, ':9999/'), ngat.replace(`:${CONG}/`, ':87740/'), ngat.replace(`:${CONG}/`, ':877/'),
    khongNoi.replace('/ws.', '/ws-other.'), ngat.replace('/ws was', '/ws/x was'), khongNoi.replace('/ws.', '/wss.'),
    khongNoi.replace('127.0.0.1', '127.0.0.2'), khongNoi.replace('ws://', 'wss://'),
    `x${khongNoi}`, `${khongNoi} x`, `${ngat}\nstack`,
    `error: TypeError: boom — ${khongNoi.slice(7)}`, `error: Uncaught ${ngat.slice(7)}`,
    khongNoi.replace('error:', 'warn:'), 'error: TypeError: x is undefined', '',
  ]) assert.equal(la(dong), null, dong);
  assert.throws(() => taoBoLocWs('8774'));
  assert.throws(() => taoBoLocWs(0));
});

test('locLoiWs chỉ chuyển dòng mong đợi trong khoảng, giữ thứ tự và lý do; dòng trước khoảng giữ nguyên', () => {
  const la = taoBoLocWs(CONG);
  const loi = [khongNoi, 'error: truoc', ngat, 'error: TypeError: that', khongNoi.replace(`:${CONG}/`, ':9999/'), khongNoi];
  const boQua = [];
  locLoiWs(loi, 1, la, 'khởi động lại máy chủ', boQua);
  assert.deepEqual(loi, [khongNoi, 'error: truoc', 'error: TypeError: that', khongNoi.replace(`:${CONG}/`, ':9999/')]);
  assert.deepEqual(boQua, [{ dong: ngat, lyDo: 'ngat_khi_tai_trang', khoang: 'khởi động lại máy chủ' },
    { dong: khongNoi, lyDo: 'khong_noi_duoc', khoang: 'khởi động lại máy chủ' }]);
});
