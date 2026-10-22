import test from 'node:test';
import assert from 'node:assert/strict';
import { kichThuocGui, kichThuocThuNho, doSang, tiLeDoi, quyetDinhGui, demTrongCuaSo, MAC_DINH } from '../frame-diff.js';

test('kichThuocGui giữ tỉ lệ, cạnh dài ≤1280, không phóng to', () => {
  assert.deepEqual(kichThuocGui(1920, 1080), { rong: 1280, cao: 720 });
  assert.deepEqual(kichThuocGui(1080, 2400), { rong: 576, cao: 1280 });
  assert.deepEqual(kichThuocGui(814, 580), { rong: 814, cao: 580 });
});

test('kichThuocThuNho rộng 80', () => {
  assert.deepEqual(kichThuocThuNho(1920, 1080), { rong: 80, cao: 45 });
});

test('doSang: trắng 255, đen 0', () => {
  const g = doSang(new Uint8ClampedArray([255, 255, 255, 255, 0, 0, 0, 255]));
  assert.equal(g[0], 255);
  assert.equal(g[1], 0);
});

test('tiLeDoi: con trỏ 1 điểm ảnh trên 80x45 không vượt ngưỡng 1%', () => {
  const a = new Uint8Array(80 * 45).fill(30);
  const b = a.slice(); b[100] = 255;
  assert.ok(tiLeDoi(a, b) < MAC_DINH.nguongTiLe);
  const c = a.slice(); c.fill(200, 0, 80 * 10);
  assert.ok(tiLeDoi(a, c) > 0.2);
  assert.equal(tiLeDoi(a, new Uint8Array(10)), 1);
});

test('quyetDinhGui theo các tình huống', () => {
  const q = (o) => quyetDinhGui(o).gui;
  assert.equal(q({ doiVoiDaGui: 0, doiVoiMauTruoc: 0, msTuLanGui: Infinity }), true);
  assert.equal(q({ doiVoiDaGui: 0.005, doiVoiMauTruoc: 0, msTuLanGui: 5000 }), false);
  assert.equal(q({ doiVoiDaGui: 0.3, doiVoiMauTruoc: 0.001, msTuLanGui: 1000 }), true);
  assert.equal(q({ doiVoiDaGui: 0.3, doiVoiMauTruoc: 0.2, msTuLanGui: 1000, msDangDoi: 0 }), false);
  // vừa bắt đầu cuộn sau một lúc lâu đứng yên: vẫn chờ đứng yên, không gửi khung giữa chừng
  assert.equal(q({ doiVoiDaGui: 0.3, doiVoiMauTruoc: 0.2, msTuLanGui: 60000, msDangDoi: 0 }), false);
  assert.equal(q({ doiVoiDaGui: 0.3, doiVoiMauTruoc: 0.2, msTuLanGui: 60000, msDangDoi: 3000 }), true);
  assert.equal(q({ doiVoiDaGui: 0, doiVoiMauTruoc: 0, msTuLanGui: 10, ep: true }), true);
});

test('demTrongCuaSo đếm 60 s gần nhất', () => {
  assert.equal(demTrongCuaSo([0, 1000, 59000, 61000, 120000], 120000), 2);
});

test('doiTheoO: hộp thoại nhỏ ở một ô 4×4', async () => {
  const { doiTheoO, coDoiBatKy } = await import('../frame-diff.js');
  const rong = 80, cao = 45;
  const a = new Uint8Array(rong * cao).fill(30);
  const b = a.slice();
  // tô 10×6 điểm ở góc trên trái (ô 0 có 20×12 = 240 điểm) → 60/240 = 25%
  for (let y = 0; y < 6; y++) for (let x = 0; x < 10; x++) b[y * rong + x] = 220;
  const r = doiTheoO(a, b, rong, cao, 4, 2500);
  assert.equal(r.maxBp, 2500);
  assert.equal(r.soO, 1);
  assert.ok(tiLeDoi(a, b) < 0.02);                       // toàn ảnh chỉ ~1,7%
  assert.equal(doiTheoO(a, a, rong, cao).maxBp, 0);
  assert.equal(coDoiBatKy(a, a), false);
  const c = a.slice(); c[100] = 255;
  assert.equal(coDoiBatKy(a, c), true);                  // 1 điểm (con trỏ) vẫn tính là có đổi
});

test('T4.73: cạnh dài 1456 — nguồn 1920×1080 thành 1456×819 (vừa mức Standard của Haiku 4.5), nguồn nhỏ không phóng to', () => {
  assert.deepEqual(kichThuocGui(1920, 1080, 1456), { rong: 1456, cao: 819 });
  assert.deepEqual(kichThuocGui(1920, 1080), { rong: 1280, cao: 720 });          // mặc định giữ 1280
  assert.deepEqual(kichThuocGui(1280, 800, 1456), { rong: 1280, cao: 800 });
  const token = (w, h) => Math.ceil(w / 28) * Math.ceil(h / 28);                 // tài liệu vision: ô 28×28
  assert.equal(token(1456, 819), 1560);
  assert.ok(token(1456, 819) <= 1568 && token(1568, 882) > 1568);               // 1568 vượt trần token Standard
});
