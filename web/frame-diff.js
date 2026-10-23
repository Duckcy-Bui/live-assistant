// Hàm thuần cho việc lấy khung hình: so ảnh thu nhỏ, quyết định gửi, tính kích thước JPEG.
// Không đụng DOM để test được bằng `node --test`.

export const MAC_DINH = {
  chuKyMs: 1000,       // lấy mẫu mỗi ~1 s
  rongThuNho: 160,     // ảnh xám thu nhỏ để so, ít nhất 160 px chiều ngang (T5.76: 80 px làm mất con trỏ)
  pxMoiDiem: 12,       // T5.76 (review la-voice 3): mỗi điểm ảnh thu nhỏ ≈ 12 px gốc, để con trỏ 24 px vẫn thấy ở 2560/3840
  rongThuNhoMax: 320,  // trần chiều ngang ảnh thu nhỏ (3840 / 12)
  nguongDiemAnh: 24,   // một điểm ảnh coi là "đổi" khi lệch độ sáng > 24/255
  nguongTiLe: 0.01,    // màn hình "đổi đáng kể" khi ≥1% điểm ảnh thu nhỏ đổi
  oPx: 8,              // T5.76: cạnh ô lưới trên ảnh thu nhỏ (8 px ≈ 96 px trên màn 1920)
  nguongDiemO: 12,     // T5.76: điểm tính vào ô khi lệch > 12/255 (con trỏ viền trắng mảnh trên nền tối chỉ lệch ~13–24)
  diemDoiO: 2,         // T5.76: ô "đổi" khi có ≥2 điểm như vậy; một ô đổi là màn hình đổi (con trỏ di chuyển)
  nhapNhayMs: 20000,   // T5.76 (lead 14:18): nhớ ảnh mẫu 20 s để nhận ô bật/tắt tại chỗ (dấu nháy); lấy mẫu 1 s trên
                       // nháy 530 ms tạo nhịp phách chậm (~9 s), nên cửa sổ 2–3 s không thấy được kiểu A→B→A
  nhapNhayLan: 1,      // ô là dấu nháy khi trạng thái hiện tại đã có trước đó (xen giữa là trạng thái khác): A→B→A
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

// T5.76: chiều ngang ảnh thu nhỏ theo độ phân giải nguồn (video), khoảng pxMoiDiem px gốc mỗi điểm, trong
// [rongThuNho, rongThuNhoMax]. Ảnh thu nhỏ vẽ thẳng từ video, không qua canvas gửi 1280.
export function rongThuNhoTheo(rongNguon, cfg = MAC_DINH) {
  const lo = cfg.rongThuNho ?? MAC_DINH.rongThuNho, hi = cfg.rongThuNhoMax ?? MAC_DINH.rongThuNhoMax;
  return Math.max(lo, Math.min(hi, Math.round(rongNguon / (cfg.pxMoiDiem ?? MAC_DINH.pxMoiDiem))));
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
  const o2 = [];
  for (let k = 0; k < dem.length; k++) if (dem[k] >= can) o2.push(k);
  return { tiLe: doi / a.length, soO: o2.length, o: o2 };
}

// Ô k của hai ảnh giống nhau (không điểm nào lệch > nguongDiemO).
function oGiong(a, b, k, rong, cao, o, nguongO) {
  const cot = Math.ceil(rong / o);
  const y0 = Math.floor(k / cot) * o, x0 = (k % cot) * o;
  for (let y = y0; y < Math.min(cao, y0 + o); y++) {
    for (let x = x0; x < Math.min(rong, x0 + o); x++) if (Math.abs(a[y * rong + x] - b[y * rong + x]) > nguongO) return false;
  }
  return true;
}

// T5.76 (lead 14:18): bỏ các ô "bật/tắt tại chỗ" (dấu nháy) khỏi kết quả mucDoi. Với ô k: gộp chuỗi trạng thái của ô
// trong lichSu (ảnh lấy mẫu trước, cũ → mới) thành các đoạn liền nhau giống nhau. Ô là dấu nháy khi trạng thái hiện
// tại trùng với ≥ nhapNhayLan đoạn trước đó trong 20 s (A→B→A). Con trỏ dừng ở chỗ mới (A→B→B) hoặc đi tới chỗ chưa
// qua là trạng thái mới, nên vẫn là đổi; ô con trỏ vừa rời (nền→con trỏ→nền) bị lọc nhưng không ảnh hưởng, vì ô đích
// vẫn đổi. Con trỏ quay lại đúng chỗ cũ trong 20 s thì bị coi là bật/tắt. Chỉ lọc khi đổi nằm gọn trong vài ô.
export function boNhapNhay(m, thu, lichSu, rong, cao, cfg = MAC_DINH) {
  if (!m.o || m.tiLe >= cfg.nguongTiLe || !lichSu?.length) return m;
  const o = cfg.oPx ?? MAC_DINH.oPx;
  const nguongO = cfg.nguongDiemO ?? MAC_DINH.nguongDiemO;
  const can = cfg.nhapNhayLan ?? MAC_DINH.nhapNhayLan;
  const ds = lichSu.filter((h) => h && h.length === thu.length);
  const con = m.o.filter((k) => {
    // đại diện của từng đoạn (bỏ đoạn cuối nếu nó trùng trạng thái hiện tại: đó là "đang đứng yên", không phải lặp)
    const doan = [];
    for (const h of ds) if (!doan.length || !oGiong(doan[doan.length - 1], h, k, rong, cao, o, nguongO)) doan.push(h);
    if (doan.length && oGiong(doan[doan.length - 1], thu, k, rong, cao, o, nguongO)) doan.pop();
    let lap = 0;
    for (const h of doan) if (oGiong(h, thu, k, rong, cao, o, nguongO)) lap++;
    return lap < can;
  });
  return { ...m, soO: con.length, o: con, boNhapNhay: m.o.length - con.length };
}

// Đã đổi chưa: số (tỉ lệ, cách cũ) hoặc kết quả mucDoi (tỉ lệ ≥ ngưỡng, hoặc có ít nhất một ô đổi).
export function laDoi(m, cfg = MAC_DINH) {
  if (typeof m === 'number') return m >= cfg.nguongTiLe;
  return m.tiLe >= cfg.nguongTiLe || m.soO >= 1;
}

// T5.76 (lead 14:22): máy chủ xin khung cho câu hỏi (frame_request user_spoke/bản soạn) thì so với khung ĐÃ GỬI bằng
// luật ô, KHÔNG lọc bật/tắt: con trỏ chỉ dòng X, sang Y (đã gửi Y), quay lại X rồi hỏi thì phải gửi khung X. Mỗi câu
// hỏi tối đa một khung mới, nên tiền LLM không đổi. Bộ lọc dấu nháy chỉ dùng cho lấy mẫu định kỳ và frame_request
// của tự quan sát.
export function canKhungMoiKhiXin(thu, thuDaGui, rong, cao, cfg = MAC_DINH) {
  return laDoi(mucDoi(thu, thuDaGui, rong, cao, cfg), cfg);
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
