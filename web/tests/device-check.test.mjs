import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mucGoi, danhGiaMic, phanTramVach } from '../device-check.js';

// Gói 20 ms (320 mẫu) sóng sin biên độ a (0..1), có thể thêm nhiễu nền n.
function goi(a, n = 0, seed = 1) {
  const g = new Int16Array(320);
  let s = seed;
  for (let i = 0; i < 320; i++) {
    s = (s * 1103515245 + 12345) & 0x7fffffff;
    const nhieu = n * ((s / 0x7fffffff) * 2 - 1);
    g[i] = Math.max(-32768, Math.min(32767, Math.round((a * Math.sin((2 * Math.PI * 220 * i) / 16000) + nhieu) * 32767)));
  }
  return g;
}
const chuoi = (dsGoi) => dsGoi.map((x) => mucGoi(x));
// 70% im (nền), 30% nói
const tron = (aNoi, nen) => chuoi([...Array(105).fill(0).map((_, i) => goi(0, nen, i + 1)), ...Array(45).fill(0).map((_, i) => goi(aNoi, nen, i + 200))]);

test('mucGoi: sin biên độ 0,5 → RMS ≈ −9 dBFS, đỉnh ≈ −6 dBFS; chạm trần khi đầy thang', () => {
  const m = mucGoi(goi(0.5));
  assert.ok(Math.abs(m.rmsDb + 9.03) < 0.3, String(m.rmsDb));
  assert.ok(Math.abs(m.dinhDb + 6.02) < 0.3 && !m.chamTran);
  assert.ok(mucGoi(goi(1.2)).chamTran);
  assert.equal(mucGoi(new Int16Array(320)).rmsDb, -90);
});

test('danhGiaMic: vừa / hơi nhỏ / quá to / chưa rõ tiếng / chưa đủ', () => {
  const nen = 0.02;   // ≈ −39 dBFS RMS
  assert.equal(danhGiaMic(tron(0.3, nen)).ketQua, 'vua');
  assert.equal(danhGiaMic(tron(0.02, 0.004)).ketQua, 'hoi_nho');            // nói ≈ −37 dBFS
  assert.equal(danhGiaMic(tron(1.3, nen)).ketQua, 'qua_to');                 // chạm trần
  assert.equal(danhGiaMic(tron(0, nen)).ketQua, 'chua_ro_tieng');           // chỉ có nền
  assert.equal(danhGiaMic(tron(0.03, 0.04)).ketQua, 'chua_ro_tieng');       // nói chìm trong nền
  assert.equal(danhGiaMic(chuoi([goi(0.3)])).ketQua, 'chua_du');
});

test('phanTramVach giới hạn 0..100', () => {
  assert.equal(phanTramVach(-90), 0);
  assert.equal(phanTramVach(0), 100);
  assert.equal(phanTramVach(-30), 50);
});
