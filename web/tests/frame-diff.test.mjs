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
import { mucDoi, laDoi, boNhapNhay, canKhungMoiKhiXin, rongThuNhoTheo } from '../frame-diff.js';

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
  assert.deepEqual(mucDoi(nen, b, T.rong, T.cao), { tiLe: 1 / (160 * 90), soO: 0, o: [] });
});

// Mô phỏng vòng lấy mẫu của web/app.js layMau: lịch sử 3 s, bỏ ô bật/tắt tại chỗ, quyetDinhGui.
function demKhungGui(anhTaiGiay, soGiay = 60, buocMs = 1000) {
  let daGui = null, truoc = null, lucGui = -Infinity, lucBatDau = null, soGui = 0, lichSu = [];
  for (let k = 0; k * buocMs < soGiay * 1000; k++) {
    const bayGio = k * buocMs;
    const thu = anhTaiGiay(bayGio);
    lichSu = lichSu.filter((h) => bayGio - h.t <= MAC_DINH.nhapNhayMs);
    const cu = lichSu.map((h) => h.thu);
    const mDaGui = boNhapNhay(mucDoi(thu, daGui, T.rong, T.cao), thu, cu, T.rong, T.cao);
    const mTruoc = boNhapNhay(mucDoi(thu, truoc, T.rong, T.cao), thu, cu, T.rong, T.cao);
    lichSu.push({ t: bayGio, thu });
    truoc = thu;
    if (!laDoi(mDaGui)) lucBatDau = null; else lucBatDau ??= bayGio;
    const qd = quyetDinhGui({ doiVoiDaGui: mDaGui, doiVoiMauTruoc: mTruoc, msTuLanGui: bayGio - lucGui,
      msDangDoi: lucBatDau === null ? 0 : bayGio - lucBatDau });
    if (qd.gui) { soGui++; daGui = thu; lucGui = bayGio; lucBatDau = null; }
  }
  return soGui;
}

test('T5.76: chuột di liên tục 60 s trên nội dung đứng yên vẫn gửi khung (con trỏ dời chỗ không phải bật/tắt)', (t) => {
  const nen = manHinh();
  const cache = new Map();
  const n = demKhungGui((ms) => {
    const g = ms / 1000;
    if (!cache.has(g)) cache.set(g, thuNho(veConTro(nen, 300 + (g * 97) % 1300, 200 + (g * 53) % 700)));
    return cache.get(g);
  });
  t.diagnostic(`chuột di liên tục 60 s: ${n} khung gửi (trước T5.76: 1)`);
  assert.ok(n >= 13 && n <= 15, `${n}`);   // ~khung đầu + 1 khung mỗi 4 s (đổi liên tục, quá hạn chờ 3 s)
});

test('T5.76: chuột dừng ở chỗ mới thì gửi một khung có con trỏ ở chỗ đó', () => {
  const nen = manHinh();
  const a = thuNho(veConTro(nen, 400, 300)), b = thuNho(veConTro(nen, 900, 600));
  // 5 s ở A, rồi dời sang B và đứng yên: A→B→B không phải bật/tắt
  assert.equal(demKhungGui((ms) => (ms < 5000 ? a : b), 10), 2);
});

test('T5.76: dấu nháy (2×20 px, chu kỳ 530 ms) lấy mẫu lệch nhịp 60 s — tối đa khung đầu + 1', (t) => {
  const nen = manHinh();
  const bat = thuNho((() => { const b = nen.slice(); for (let y = 600; y < 620; y++) for (let x = 800; x < 802; x++) b[y * W + x] = 0; return b; })());
  const tat = thuNho(nen);
  const m = mucDoi(bat, tat, T.rong, T.cao);
  t.diagnostic(`dấu nháy: tiLe ${m.tiLe}, soO ${m.soO}`);
  for (const lech of [0, 137, 263, 401]) {      // nhiều pha lấy mẫu khác nhau; mỗi mẫu cách ~1 s
    let s2 = lech + 1;
    const n = demKhungGui((ms) => {
      s2 = (s2 * 1103515245 + 12345) & 0x7fffffff;
      const lucThat = ms + lech + (s2 % 200);    // timer trang lệch 0–200 ms
      return Math.floor(lucThat / 530) % 2 === 0 ? bat : tat;
    });
    t.diagnostic(`dấu nháy, pha ${lech} ms: ${n} khung gửi trong 60 s (trước khi bỏ bật/tắt: 8)`);
    assert.ok(n <= 2, `${lech}: ${n}`);
  }
});

test('T5.76 (thẻ C): chỉ dòng X, sang Y (đã gửi Y), quay lại X rồi hỏi → máy chủ xin khung thì phải gửi khung X', () => {
  const nen = manHinh();
  const X = thuNho(veConTro(nen, 400, 300)), Y = thuNho(veConTro(nen, 900, 600));
  const lichSu = [X, X, Y, Y];                         // 20 s gần đây: ở X, rồi sang Y (khung Y đã gửi)
  // lấy mẫu định kỳ: X lặp lại trong 20 s nên bị coi là bật/tắt, không gửi (che chắn tự quan sát)
  assert.equal(laDoi(boNhapNhay(mucDoi(X, Y, T.rong, T.cao), X, lichSu, T.rong, T.cao)), false);
  // frame_request cho câu hỏi: so với khung đã gửi (Y) bằng luật ô, không lọc → khung mới X
  assert.equal(canKhungMoiKhiXin(X, Y, T.rong, T.cao), true);
  // con trỏ vẫn ở Y như khung đã gửi → frame_unchanged
  assert.equal(canKhungMoiKhiXin(Y, Y, T.rong, T.cao), false);
});

// ---------- T5.76 (review la-voice 3): màn độ phân giải cao, nền tối, viền con trỏ 1 px ----------
// Mô phỏng một vùng 4×4 ô quanh con trỏ (lưới ô thẳng hàng với ảnh thu nhỏ), quét mọi độ lệch so với lưới.
function tiLePhatHien(rongMan, rongThu, coConTro = 24, nen = 30) {
  const k = Math.round(rongMan / rongThu);               // số px gốc mỗi điểm thu nhỏ
  const oGoc = k * MAC_DINH.oPx, R = oGoc * 4, w = R / k;
  const ve = (cx, cy) => {
    const a = new Uint8Array(R * R).fill(nen);
    for (let r = 0; r < coConTro; r++) {
      const rong = Math.floor(r * 0.6 * coConTro / 24) + 1;
      for (let c = 0; c < rong; c++) a[(cy + r) * R + cx + c] = c === 0 || c === rong - 1 || r === coConTro - 1 ? 255 : 0;
    }
    const out = new Uint8Array(w * w);
    for (let y = 0; y < w; y++) for (let x = 0; x < w; x++) {
      let t = 0;
      for (let yy = 0; yy < k; yy++) for (let xx = 0; xx < k; xx++) t += a[(y * k + yy) * R + x * k + xx];
      out[y * w + x] = Math.round(t / (k * k));
    }
    return out;
  };
  let thay = 0, tong = 0;
  for (let dy = 0; dy < oGoc; dy += 4) for (let dx = 0; dx < oGoc; dx += 4) {
    const x1 = oGoc + dx, y1 = oGoc / 2 + dy;
    tong++;
    if (laDoi(mucDoi(ve(x1, y1), ve(x1 + oGoc, y1 + oGoc / 2), w, w))) thay++;
  }
  return thay / tong;
}

test('T5.76: rongThuNhoTheo ~12 px gốc mỗi điểm, trong [160, 320]', () => {
  assert.deepEqual([1280, 1920, 2560, 3840, 5120].map((r) => rongThuNhoTheo(r)), [160, 160, 213, 320, 320]);
});

test('T5.76: con trỏ 24 px nền tối viền 1 px vẫn phát hiện ở 1920/2560/3840 (ảnh so theo tỉ lệ)', (t) => {
  for (const rongMan of [1920, 2560, 3840]) {
    const moi = tiLePhatHien(rongMan, rongThuNhoTheo(rongMan));
    const cu = tiLePhatHien(rongMan, 160);
    t.diagnostic(`${rongMan}: phát hiện ${(moi * 100).toFixed(0)}% vị trí (ảnh cố định 160 px: ${(cu * 100).toFixed(0)}%)`);
    assert.ok(moi >= 0.95, `${rongMan}: ${moi}`);
  }
  // con trỏ 32 px ở 2560 nền tối
  assert.ok(tiLePhatHien(2560, rongThuNhoTheo(2560), 32) >= 0.95);
});

test('T5.76 (review la-voice 4): thứ đổi qua lại có chu kỳ (spinner, con trỏ khối terminal) không làm gửi khung liên tục', (t) => {
  const nen = manHinh();
  // spinner 4 trạng thái (khối 24×24 ở 4 vị trí quanh tâm), 120 ms mỗi trạng thái
  const spin = [0, 1, 2, 3].map((i) => {
    const b = nen.slice();
    const [ox, oy] = [[0, 0], [24, 0], [24, 24], [0, 24]][i];
    for (let y = 700 + oy; y < 724 + oy; y++) for (let x = 1500 + ox; x < 1524 + ox; x++) b[y * W + x] = 60;
    return thuNho(b);
  });
  // con trỏ khối terminal 12×22 px, nhấp nháy 600 ms
  const khoi = [false, true].map((bat) => {
    const b = nen.slice();
    if (bat) for (let y = 400; y < 422; y++) for (let x = 1200; x < 1212; x++) b[y * W + x] = 0;
    return thuNho(b);
  });
  for (const [ten, anh] of [['spinner', (ms) => spin[Math.floor(ms / 120) % 4]], ['con trỏ terminal', (ms) => khoi[Math.floor(ms / 600) % 2]]]) {
    for (const lech of [0, 173, 311]) {
      let s3 = lech + 3;
      const n = demKhungGui((ms) => { s3 = (s3 * 1103515245 + 12345) & 0x7fffffff; return anh(ms + lech + (s3 % 200)); });
      t.diagnostic(`${ten}, pha ${lech} ms: ${n} khung gửi trong 60 s`);
      assert.ok(n <= 3, `${ten} ${lech}: ${n}`);
    }
  }
});
