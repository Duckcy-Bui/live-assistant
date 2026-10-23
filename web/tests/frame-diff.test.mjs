import test from 'node:test';
import assert from 'node:assert/strict';
import { kichThuocGui, kichThuocThuNho, doSang, tiLeDoi, quyetDinhGui, demTrongCuaSo, MAC_DINH } from '../frame-diff.js';

test('kichThuocGui giữ tỉ lệ, cạnh dài ≤1280, không phóng to', () => {
  assert.deepEqual(kichThuocGui(1920, 1080), { rong: 1280, cao: 720 });
  assert.deepEqual(kichThuocGui(1080, 2400), { rong: 576, cao: 1280 });
  assert.deepEqual(kichThuocGui(814, 580), { rong: 814, cao: 580 });
});

test('kichThuocThuNho rộng 160 (T5.76)', () => {
  assert.deepEqual(kichThuocThuNho(1920, 1080), { rong: 160, cao: 90 });
  assert.deepEqual(kichThuocThuNho(1920, 1080, 80), { rong: 80, cao: 45 });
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

// ---------- T5.76: con trỏ di chuyển là màn hình đổi ----------
import { mucDoi, laDoi } from '../frame-diff.js';

const W = 1920, H = 1080;
// Màn hình giả: nền sáng, các dòng chữ tối (khối 6 px cao, cách 30 px) như cửa sổ viewer.
function manHinh(nen = 242, chu = 40) {
  const a = new Uint8Array(W * H).fill(nen);
  for (let y = 120; y < 1000; y += 30) for (let yy = y; yy < y + 6; yy++) for (let x = 200; x < 1700; x++) if ((x >> 3) % 5) a[yy * W + x] = chu;
  return a;
}
// Con trỏ mũi tên 24 px: thân đen, viền trắng 1 px (Adwaita cỡ 24 có viền mảnh; ca khó nhất trên nền tối).
function veConTro(a, cx, cy) {
  const b = a.slice();
  for (let r = 0; r < 24; r++) {
    const rong = Math.floor(r * 0.6) + 1;
    for (let c = 0; c < rong; c++) {
      const x = cx + c, y = cy + r;
      if (x < 0 || y < 0 || x >= W || y >= H) continue;
      b[y * W + x] = c === 0 || c === rong - 1 || r === 23 ? 255 : 0;
    }
  }
  return b;
}
// Thu nhỏ trung bình theo khối (như drawImage với imageSmoothingQuality 'high').
function thuNho(a, w = 160) {
  const k = W / w, h = Math.round(H / k);
  const out = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let t = 0;
    for (let yy = 0; yy < k; yy++) for (let xx = 0; xx < k; xx++) t += a[(y * k + yy) * W + x * k + xx];
    out[y * w + x] = Math.round(t / (k * k));
  }
  return out;
}
const T = { rong: 160, cao: 90 };

test('T5.76: con trỏ 24 px di chuyển trên màn 1920 (nội dung đứng yên) là đổi; cách cũ 80 px/1% thì không', () => {
  const nen = manHinh();
  for (const [x1, y1, x2, y2] of [[500, 400, 700, 420], [900, 300, 930, 310], [100, 1040, 1800, 60]]) {
    const a = thuNho(veConTro(nen, x1, y1)), b = thuNho(veConTro(nen, x2, y2));
    const m = mucDoi(a, b, T.rong, T.cao);
    assert.ok(laDoi(m), `con trỏ ${x1},${y1}→${x2},${y2}: ${JSON.stringify(m)}`);
    assert.ok(m.tiLe < MAC_DINH.nguongTiLe);            // tổng vẫn dưới 1%: chỉ ô cứu được
    const cu = tiLeDoi(thuNho(veConTro(nen, x1, y1), 80), thuNho(veConTro(nen, x2, y2), 80));
    assert.ok(cu < MAC_DINH.nguongTiLe, 'cách cũ (80 px, chỉ tỉ lệ) bỏ sót con trỏ');
  }
  // nền tối (terminal): con trỏ viền trắng vẫn là đổi
  const toi = manHinh(30, 200);
  assert.ok(laDoi(mucDoi(thuNho(veConTro(toi, 600, 500)), thuNho(veConTro(toi, 640, 560)), T.rong, T.cao)));
});

test('T5.76: không đổi gì, hoặc nhiễu nén nhỏ thì không đổi', () => {
  const goc = veConTro(manHinh(), 500, 400);
  const nen = thuNho(goc);
  assert.equal(laDoi(mucDoi(nen, nen.slice(), T.rong, T.cao)), false);
  let s = 7;
  const rnd = () => ((s = (s * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff);
  const nhieu = (a, bien) => a.map((v) => Math.max(0, Math.min(255, v + Math.round((rnd() - 0.5) * 2 * bien))));
  // nhiễu kiểu JPEG ±12 mỗi điểm ở độ phân giải gốc, rồi thu nhỏ như canvas
  let m = mucDoi(thuNho(nhieu(goc, 12)), thuNho(nhieu(goc, 12)), T.rong, T.cao);
  assert.deepEqual([m.soO, laDoi(m)], [0, false]);
  // nhiễu ±5 ngay trên ảnh thu nhỏ (lệch tối đa 10 < 12)
  m = mucDoi(nhieu(nen, 5), nhieu(nen, 5), T.rong, T.cao);
  assert.deepEqual([m.soO, laDoi(m)], [0, false]);
  // một điểm lẻ đổi mạnh (nhiễu đơn lẻ) chưa đủ một ô
  const b = nen.slice(); b[45 * 160 + 80] = 255 - b[45 * 160 + 80];
  assert.deepEqual(mucDoi(nen, b, T.rong, T.cao), { tiLe: 1 / (160 * 90), soO: 0 });
});

test('T5.76: chuột di liên tục 60 s trên nội dung đứng yên — đếm khung gửi theo quyetDinhGui (lấy mẫu 1 s)', (t) => {
  const nen = manHinh();
  let daGui = null, lucGui = -Infinity, lucBatDau = null, soGui = 0;
  for (let giay = 0; giay < 60; giay++) {
    const bayGio = giay * 1000;
    const thu = thuNho(veConTro(nen, 300 + (giay * 97) % 1300, 200 + (giay * 53) % 700));
    const truoc = giay ? thuNho(veConTro(nen, 300 + ((giay - 1) * 97) % 1300, 200 + ((giay - 1) * 53) % 700)) : null;
    const mDaGui = mucDoi(thu, daGui, T.rong, T.cao), mTruoc = mucDoi(thu, truoc, T.rong, T.cao);
    if (!laDoi(mDaGui)) lucBatDau = null; else lucBatDau ??= bayGio;
    const qd = quyetDinhGui({ doiVoiDaGui: mDaGui, doiVoiMauTruoc: mTruoc, msTuLanGui: bayGio - lucGui,
      msDangDoi: lucBatDau === null ? 0 : bayGio - lucBatDau });
    if (qd.gui) { soGui++; daGui = thu; lucGui = bayGio; lucBatDau = null; }
  }
  t.diagnostic(`chuột di liên tục 60 s: ${soGui} khung gửi`);
  assert.equal(soGui, 15);     // khung đầu + 1 khung mỗi 4 s (đổi liên tục, quá hạn chờ 3 s); trước T5.76: 1
});

test('T5.76: dấu nháy nhấp nháy (2×20 px) 60 s — đếm khung gửi để biết chi phí tải lên', (t) => {
  const nen = manHinh();
  const nhay = (bat) => { const b = nen.slice(); if (bat) for (let y = 600; y < 620; y++) for (let x = 800; x < 802; x++) b[y * W + x] = 0; return b; };
  const m = mucDoi(thuNho(nhay(true)), thuNho(nhay(false)), T.rong, T.cao);
  t.diagnostic(`dấu nháy: ${JSON.stringify(m)}`);
  let daGui = null, lucGui = -Infinity, lucBatDau = null, soGui = 0, truoc = null;
  for (let giay = 0; giay < 60; giay++) {
    const thu = thuNho(nhay(Math.floor(giay * 1000 / 530) % 2 === 0));   // nháy 530 ms, lấy mẫu 1 s
    const mDaGui = mucDoi(thu, daGui, T.rong, T.cao), mTruoc = mucDoi(thu, truoc, T.rong, T.cao);
    truoc = thu;
    if (!laDoi(mDaGui)) lucBatDau = null; else lucBatDau ??= giay * 1000;
    const qd = quyetDinhGui({ doiVoiDaGui: mDaGui, doiVoiMauTruoc: mTruoc, msTuLanGui: giay * 1000 - lucGui,
      msDangDoi: lucBatDau === null ? 0 : giay * 1000 - lucBatDau });
    if (qd.gui) { soGui++; daGui = thu; lucGui = giay * 1000; lucBatDau = null; }
  }
  t.diagnostic(`dấu nháy nhấp nháy 60 s: ${soGui} khung gửi`);
  assert.equal(soGui, 8);      // dấu nháy cũng là "đổi" (1 ô); trước T5.76: 1 (chỉ khung đầu)
});
