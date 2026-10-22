// Tự kiểm thiết bị cho phút 0–2 buổi G2 (T5.26). Hàm thuần để test bằng node; chỉ chạy trong trang, không gửi đi.
// Mức micro tính trên từng gói 20 ms (Int16, 16 kHz). Đánh giá trong cửa sổ 3 s: tiếng nền = phân vị 20%,
// tiếng nói = phân vị 95% của mức RMS. Ngưỡng là giá trị khởi đầu, chỉnh lại theo số đo buổi G2
// (L-20: mức thu 50%, nền khoảng −27,6 dBFS, 0% chạm trần).

export const KIEM_MIC = {
  cuaSoGoi: 150,        // 3 s
  toiThieuGoi: 25,      // 0,5 s mới đánh giá
  chamTran: 32700,      // |mẫu| ≥ ngưỡng này coi là chạm trần
  tiLeChamTranToiDa: 0.01,
  noiQuaToDb: -6,       // tiếng nói (p95) trên mức này là quá to
  cachNenToiThieuDb: 10, // tiếng nói phải hơn nền ít nhất ngần này mới coi là nghe được tiếng nói
  noiNhoDb: -35,        // tiếng nói dưới mức này là nhỏ
  cachNenTotDb: 15,     // hơn nền dưới mức này là hơi nhỏ
};

const db = (x) => (x > 0 ? 20 * Math.log10(x) : -Infinity);

// Một gói Int16: { rmsDb, dinhDb, chamTran }.
export function mucGoi(goi, cfg = KIEM_MIC) {
  let tong = 0;
  let dinh = 0;
  let cham = false;
  for (let i = 0; i < goi.length; i++) {
    const v = goi[i];
    const a = v < 0 ? -v : v;
    if (a > dinh) dinh = a;
    if (a >= cfg.chamTran) cham = true;
    tong += v * v;
  }
  const rms = goi.length ? Math.sqrt(tong / goi.length) / 32768 : 0;
  return { rmsDb: Math.max(-90, db(rms)), dinhDb: Math.max(-90, db(dinh / 32768)), chamTran: cham };
}

const phanVi = (ds, p) => {
  const s = [...ds].sort((a, b) => a - b);
  return s[Math.min(s.length - 1, Math.floor(p * (s.length - 1) + 0.5))];
};

// mau: [{rmsDb, chamTran}] của cửa sổ gần nhất. Trả { ketQua, nenDb, noiDb, tiLeChamTran }.
// ketQua: 'chua_du' | 'qua_to' | 'chua_ro_tieng' | 'hoi_nho' | 'vua'
export function danhGiaMic(mau, cfg = KIEM_MIC) {
  if (mau.length < cfg.toiThieuGoi) return { ketQua: 'chua_du', nenDb: null, noiDb: null, tiLeChamTran: 0 };
  const rms = mau.map((m) => m.rmsDb);
  const nenDb = phanVi(rms, 0.2);
  const noiDb = phanVi(rms, 0.95);
  const tiLeChamTran = mau.filter((m) => m.chamTran).length / mau.length;
  let ketQua;
  if (tiLeChamTran > cfg.tiLeChamTranToiDa || noiDb > cfg.noiQuaToDb) ketQua = 'qua_to';
  else if (noiDb - nenDb < cfg.cachNenToiThieuDb) ketQua = 'chua_ro_tieng';
  else if (noiDb < cfg.noiNhoDb || noiDb - nenDb < cfg.cachNenTotDb) ketQua = 'hoi_nho';
  else ketQua = 'vua';
  const tron = (x) => Math.round(x * 10) / 10;
  return { ketQua, nenDb: tron(nenDb), noiDb: tron(noiDb), tiLeChamTran: tron(tiLeChamTran * 1000) / 1000 };
}

// Phần trăm độ dài vạch cho mức dBFS (−60..0).
export const phanTramVach = (dbfs) => Math.max(0, Math.min(100, ((dbfs + 60) / 60) * 100));

// Câu chữ theo ui-copy mục 17 (la-po e697332). Trang không đọc mức Capture hiện tại nên không nêu "50%".
export const CHU_THIET_BI = {
  chuaBatMic: 'Bấm Bắt đầu để bật micro rồi kiểm mức tiếng.',
  chua_du: 'Đang đo mức micro…',
  chua_ro_tieng: 'Chưa nghe rõ tiếng nói so với tiếng nền. Hãy nói thử một câu; nếu vạch vẫn thấp, nói gần micro hơn.',
  hoi_nho: 'Mức tiếng có vẻ hơi nhỏ. Nói gần micro hơn; nếu vẫn nhỏ, tăng mức thu micro trong cài đặt âm thanh của máy.',
  vua: 'Mức micro vừa.',
  qua_to: 'Micro đang thu quá to, tiếng có thể bị méo. Nói xa micro hơn hoặc giảm mức thu micro trong cài đặt âm thanh của máy.',
  tamNghe: 'Đang tạm dừng nghe nên không đo mức micro.',
  nutAmThu: 'Phát âm thử',
  dangPhat: 'Đang phát âm thử…',
  daPhat: 'Đã thử phát hai tiếng “ting”. Bạn có nghe thấy không?',
  loiPhat: 'Chưa phát được âm thử. Kiểm loa hoặc tai nghe rồi thử lại.',
  loaMacDinh: 'thiết bị ra mặc định của hệ thống',
  micKhongTen: 'trình duyệt không báo tên',
};
