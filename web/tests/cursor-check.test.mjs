import { test } from 'node:test';
import assert from 'node:assert/strict';
import { doiTheoONho, ketLuanConTro, KIEM_CON_TRO } from '../cursor-check.js';

const R = 640;
const C = 360;
const nen = () => { const a = new Uint8Array(R * C); for (let i = 0; i < a.length; i++) a[i] = (i * 7) % 50; return a; };
// Vẽ "con trỏ" 10×14 px sáng ở (x, y).
function veConTro(a, x, y) {
  const b = Uint8Array.from(a);
  for (let dy = 0; dy < 14; dy++) for (let dx = 0; dx < 10 - Math.floor(dy / 2); dx++) b[(y + dy) * R + x + dx] = 255;
  return b;
}
const chuoi = (anh) => anh.slice(1).map((b, i) => doiTheoONho(anh[i], b, R, C));

test('con trỏ di chuyển qua nhiều chỗ → thấy', () => {
  const g = nen();
  const anh = [100, 180, 260, 340, 420, 500].map((x) => veConTro(g, x, 120 + (x % 3) * 20));
  const m = chuoi(anh);
  assert.ok(m.every((x) => x.soO >= 1 && x.soO <= KIEM_CON_TRO.toiDaO), JSON.stringify(m.map((x) => x.soO)));
  assert.equal(ketLuanConTro(m).ketQua, 'thay');
});

test('không có con trỏ trong hình (portal/hệ thống không vẽ) → không thấy', () => {
  const g = nen();
  assert.equal(ketLuanConTro(chuoi([g, g, g, g, g, g])).ketQua, 'khong_thay');
});

test('dấu nháy nhấp nháy một chỗ không bị tính là con trỏ', () => {
  const g = nen();
  const nhay = veConTro(g, 300, 200);
  assert.equal(ketLuanConTro(chuoi([g, nhay, g, nhay, g, nhay, g])).ketQua, 'khong_thay');
});

test('nội dung cuộn/đổi liên tục → chưa kết luận được', () => {
  const anh = [0, 1, 2, 3, 4, 5].map((k) => { const a = new Uint8Array(R * C); for (let i = 0; i < a.length; i++) a[i] = ((i + k * 997) * 13) % 256; return a; });
  assert.equal(ketLuanConTro(chuoi(anh)).ketQua, 'man_hinh_doi');
});

test('quá ít mẫu → chưa đủ; khác kích thước coi như đổi hết', () => {
  assert.equal(ketLuanConTro([]).ketQua, 'chua_du');
  assert.equal(doiTheoONho(new Uint8Array(4), new Uint8Array(8), 2, 2).soO, doiTheoONho(new Uint8Array(4), new Uint8Array(8), 2, 2).tongO);
});
