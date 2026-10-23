// Hàm thuần cho việc lấy khung hình: so ảnh thu nhỏ, quyết định gửi, tính kích thước JPEG.
// Không đụng DOM để test được bằng `node --test`.

export const MAC_DINH = {
  chuKyMs: 1000,       // lấy mẫu mỗi ~1 s
  rongThuNho: 160,     // ảnh xám thu nhỏ để so, 160 px chiều ngang (T5.76: 80 px làm mất con trỏ)
  nguongDiemAnh: 24,   // một điểm ảnh coi là "đổi" khi lệch độ sáng > 24/255
  nguongTiLe: 0.01,    // màn hình "đổi đáng kể" khi ≥1% điểm ảnh thu nhỏ đổi
  oPx: 8,              // T5.76: cạnh ô lưới trên ảnh thu nhỏ (8 px ≈ 96 px trên màn 1920)
  nguongDiemO: 12,     // T5.76: điểm tính vào ô khi lệch > 12/255 (con trỏ viền trắng mảnh trên nền tối chỉ lệch ~13–24)
  diemDoiO: 2,         // T5.76: ô "đổi" khi có ≥2 điểm như vậy; một ô đổi là màn hình đổi (con trỏ di chuyển)
  choOnDinhMs: 3000,   // đang cuộn/gõ liên tục thì vẫn gửi sau tối đa 3 s
  canhDaiToiDa: 1280,  // JPEG cạnh dài ≤1280 px
  chatLuongJpeg: 0.9,  // T4.39: token ảnh tính theo số điểm ảnh, không theo độ nén; máy chủ gửi welcome.frame.jpeg_quality
};

// Kích thước ảnh JPEG: giữ tỉ lệ, cạnh dài không quá `canhDai`, không phóng to.
export function kichThuocGui(rong, cao, canhDai = MAC_DINH.canhDaiToiDa) {
  const lon = Math.max(rong, cao);
  if (lon <= canhDai) return { rong, cao };
  const tiLe = canhDai / lon;
  return { rong: Math.round(rong * tiLe), cao: Math.round(cao * tiLe) };
}

export function kichThuocThuNho(rong, cao, rongThuNho = MAC_DINH.rongThuNho) {
  return { rong: rongThuNho, cao: Math.max(1, Math.round((cao / rong) * rongThuNho)) };
}

// RGBA (Uint8ClampedArray của ImageData) → mảng độ sáng Uint8Array.
export function doSang(rgba) {
  const n = rgba.length >> 2;
  const out = new Uint8Array(n);
  for (let i = 0, j = 0; i < n; i++, j += 4) {
    out[i] = (rgba[j] * 77 + rgba[j + 1] * 150 + rgba[j + 2] * 29) >> 8;
  }
  return out;
}

// Tỉ lệ điểm ảnh đổi giữa hai ảnh xám cùng kích thước (0..1). Khác kích thước thì coi như đổi hết.
export function tiLeDoi(a, b, nguongDiemAnh = MAC_DINH.nguongDiemAnh) {
  if (!a || !b || a.length !== b.length) return 1;
  let doi = 0;
  for (let i = 0; i < a.length; i++) {
    if (Math.abs(a[i] - b[i]) > nguongDiemAnh) doi++;
  }
  return doi / a.length;
}

// T5.76 (L-13/B6 "gửi khi màn hình đổi"; con trỏ di chuyển cũng là màn hình đổi): mức đổi giữa hai ảnh xám cùng
// kích thước gồm tỉ lệ điểm đổi (lệch > nguongDiemAnh) và số ô lưới oPx×oPx có ≥ diemDoiO điểm lệch > nguongDiemO.
// Khác kích thước thì coi như đổi hết.
export function mucDoi(a, b, rong, cao, cfg = MAC_DINH) {
  if (!a || !b || a.length !== b.length || a.length !== rong * cao) return { tiLe: 1, soO: Infinity };
  const o = cfg.oPx ?? MAC_DINH.oPx;
  const cot = Math.ceil(rong / o);
  const dem = new Uint16Array(cot * Math.ceil(cao / o));
  const nguongO = cfg.nguongDiemO ?? MAC_DINH.nguongDiemO;
  let doi = 0;
  for (let y = 0; y < cao; y++) {
    for (let x = 0; x < rong; x++) {
      const i = y * rong + x;
      const d = Math.abs(a[i] - b[i]);
      if (d > cfg.nguongDiemAnh) doi++;
      if (d > nguongO) dem[Math.floor(y / o) * cot + Math.floor(x / o)]++;
    }
  }
  const can = cfg.diemDoiO ?? MAC_DINH.diemDoiO;
  let soO = 0;
  for (const n of dem) if (n >= can) soO++;
  return { tiLe: doi / a.length, soO };
}

// Đã đổi chưa: số (tỉ lệ, cách cũ) hoặc kết quả mucDoi (tỉ lệ ≥ ngưỡng, hoặc có ít nhất một ô đổi).
export function laDoi(m, cfg = MAC_DINH) {
  if (typeof m === 'number') return m >= cfg.nguongTiLe;
  return m.tiLe >= cfg.nguongTiLe || m.soO >= 1;
}

// Quyết định có gửi khung hiện tại không.
// - doiVoiDaGui: mức đổi so với khung gửi gần nhất (kết quả mucDoi, hoặc tỉ lệ số như trước)
// - doiVoiMauTruoc: mức đổi so với lần lấy mẫu ngay trước (đo màn hình đã đứng yên chưa)
// - msTuLanGui: thời gian từ lần gửi gần nhất (Infinity nếu chưa gửi lần nào)
// - msDangDoi: màn hình đã khác khung đã gửi được bao lâu (0 nếu mới thấy đổi ở mẫu này)
// Gửi khi màn hình đổi đáng kể và đã đứng yên, hoặc đổi liên tục quá `choOnDinhMs`.
// `ma` là mã `reason` của FRAME_IN (websocket.md mục 3.3); khi ép gửi thì nơi gọi tự chọn mã.
export function quyetDinhGui({ doiVoiDaGui, doiVoiMauTruoc, msTuLanGui, msDangDoi = 0, ep = false }, cfg = MAC_DINH) {
  if (ep) return { gui: true, lyDo: 'ép gửi', ma: null };
  if (!Number.isFinite(msTuLanGui)) return { gui: true, lyDo: 'khung đầu tiên', ma: 1 };
  if (!laDoi(doiVoiDaGui, cfg)) return { gui: false, lyDo: 'không đổi' };
  if (!laDoi(doiVoiMauTruoc, cfg)) return { gui: true, lyDo: 'đổi, đã đứng yên', ma: 2 };
  if (msDangDoi >= cfg.choOnDinhMs) return { gui: true, lyDo: 'đổi liên tục, quá hạn chờ', ma: 3 };
  return { gui: false, lyDo: 'đang đổi, chờ đứng yên' };
}

// Đếm số sự kiện trong 60 s gần nhất.
export function demTrongCuaSo(thoiDiem, bayGio, cuaSoMs = 60000) {
  let n = 0;
  for (let i = thoiDiem.length - 1; i >= 0 && bayGio - thoiDiem[i] <= cuaSoMs; i--) n++;
  return n;
}

// Tự quan sát (websocket.md 4.14): mức đổi theo lưới grid×grid ô giữa hai ảnh xám cùng kích thước.
// Trả { maxBp, soO } — maxBp: phần vạn điểm ảnh đổi của ô đổi nhiều nhất; soO: số ô đổi ≥ nguongOBp.
export function doiTheoO(a, b, rong, cao, grid = 4, nguongOBp = 2500, nguongDiemAnh = MAC_DINH.nguongDiemAnh) {
  if (!a || !b || a.length !== b.length || a.length !== rong * cao) return { maxBp: 10000, soO: grid * grid };
  const doi = new Uint32Array(grid * grid);
  const tong = new Uint32Array(grid * grid);
  for (let y = 0; y < cao; y++) {
    const oy = Math.min(grid - 1, Math.floor((y * grid) / cao));
    for (let x = 0; x < rong; x++) {
      const o = oy * grid + Math.min(grid - 1, Math.floor((x * grid) / rong));
      const i = y * rong + x;
      tong[o]++;
      if (Math.abs(a[i] - b[i]) > nguongDiemAnh) doi[o]++;
    }
  }
  let maxBp = 0;
  let soO = 0;
  for (let o = 0; o < grid * grid; o++) {
    const bp = tong[o] ? Math.round((doi[o] * 10000) / tong[o]) : 0;
    maxBp = Math.max(maxBp, bp);
    if (bp >= nguongOBp) soO++;
  }
  return { maxBp, soO };
}

// Có đổi bất kỳ điểm ảnh nào (dùng cho visual_idle_ms: kể cả con trỏ, dấu nháy).
export function coDoiBatKy(a, b, nguongDiemAnh = MAC_DINH.nguongDiemAnh) {
  if (!a || !b || a.length !== b.length) return true;
  for (let i = 0; i < a.length; i++) if (Math.abs(a[i] - b[i]) > nguongDiemAnh) return true;
  return false;
}
