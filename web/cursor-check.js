// Kiểm con trỏ trong hình chia sẻ (T5.21, G2-05 "thấy cả con trỏ"). Hàm thuần để test bằng node.
// Cách kiểm: người dùng di chuột trong cửa sổ đang chia sẻ; trang so các ảnh xám liên tiếp theo lưới ô nhỏ.
// Con trỏ di chuyển = mỗi lần chỉ vài ô đổi, và chỗ đổi dời đi nơi khác. Dấu nháy nhấp nháy đổi ít ô nhưng
// đứng một chỗ nên không tính. Cuộn/đổi nội dung = nhiều ô đổi → chưa kết luận được.

export const KIEM_CON_TRO = {
  rong: 640,          // ảnh xám để so (px)
  o: 8,               // cạnh ô lưới (px trên ảnh 640)
  nguong: 24,         // lệch độ sáng để coi một điểm ảnh là đổi (0..255)
  toiDaO: 24,         // một mẫu "giống con trỏ" khi số ô đổi trong 1..toiDaO
  khoangDoiO: 3,      // tâm vùng đổi phải dời ≥ số ô này so với các vị trí đã thấy
  canViTri: 3,        // cần ít nhất ngần này vị trí khác nhau để kết luận "thấy"
  thoiGianMs: 5000,
  chuKyMs: 200,
};

// So hai ảnh xám cùng kích thước: số ô có điểm đổi, tổng số ô và tâm vùng đổi (theo đơn vị ô).
export function doiTheoONho(a, b, rong, cao, cfg = KIEM_CON_TRO) {
  const cot = Math.ceil(rong / cfg.o);
  const hang = Math.ceil(cao / cfg.o);
  const tongO = cot * hang;
  if (!a || !b || a.length !== b.length || a.length !== rong * cao) return { soO: tongO, tongO, tam: null };
  const doi = new Uint8Array(tongO);
  for (let y = 0; y < cao; y++) {
    const oy = Math.floor(y / cfg.o) * cot;
    for (let x = 0; x < rong; x++) {
      const i = y * rong + x;
      if (Math.abs(a[i] - b[i]) > cfg.nguong) doi[oy + Math.floor(x / cfg.o)] = 1;
    }
  }
  let soO = 0;
  let sx = 0;
  let sy = 0;
  for (let k = 0; k < tongO; k++) {
    if (!doi[k]) continue;
    soO++;
    sx += k % cot;
    sy += Math.floor(k / cot);
  }
  return { soO, tongO, tam: soO ? { x: sx / soO, y: sy / soO } : null };
}

// mau: [{soO, tongO, tam}] theo thời gian. Trả 'thay' | 'khong_thay' | 'man_hinh_doi' | 'chua_du'.
export function ketLuanConTro(mau, cfg = KIEM_CON_TRO) {
  if (mau.length < 3) return { ketQua: 'chua_du', viTri: 0, mauLon: 0 };
  const viTri = [];
  let mauLon = 0;
  for (const m of mau) {
    if (m.soO > cfg.toiDaO) { mauLon++; continue; }
    if (!m.soO || !m.tam) continue;
    const xa = viTri.every((p) => Math.hypot(p.x - m.tam.x, p.y - m.tam.y) >= cfg.khoangDoiO);
    if (xa) viTri.push(m.tam);
  }
  const ketQua = viTri.length >= cfg.canViTri ? 'thay' : mauLon * 2 > mau.length ? 'man_hinh_doi' : 'khong_thay';
  return { ketQua, viTri: viTri.length, mauLon };
}

// Câu chữ theo ui-copy mục 14 (la-po 51c6b6c). Câu dương không khẳng định "đã thấy": thuật toán chỉ thấy vùng nhỏ di chuyển.
export const CHU_CON_TRO = {
  nut: 'Kiểm con trỏ',
  dangKiem: 'Di chuột qua lại trong cửa sổ đang chia sẻ trong 5 giây…',
  thay: 'Phát hiện chuyển động giống con trỏ. Hãy nhìn ảnh xem trước để xác nhận.',
  khong_thay: 'Chưa thấy con trỏ trong hình. Trợ lý có thể không biết bạn đang chỉ vào đâu; hãy nói rõ vị trí (ví dụ ‘dòng thứ ba’), hoặc thử chia sẻ cả màn hình.',
  man_hinh_doi: 'Cửa sổ đang thay đổi nên chưa kiểm được con trỏ. Giữ yên nội dung rồi thử lại.',
  chua_du: 'Chưa lấy đủ hình để kiểm. Thử lại.',
  chuaChiaSe: 'Chia sẻ cửa sổ trước rồi mới kiểm được con trỏ.',
  tamNhin: 'Đang tạm dừng nhìn. Bấm ‘Tiếp tục nhìn’ rồi kiểm lại.',
};
