// T5.60 (GĐ4, phiên chạy nhiều giờ): trần cho mọi danh sách trong trang lớn dần theo thời gian, để bộ nhớ và thời
// gian vẽ không tăng mãi. Số liệu đầy đủ đã có ở máy chủ (data/logs/turns-*.jsonl, T5.50).

export const GIOI_HAN = {
  nhatKyDong: 500,        // dòng nhật ký (#nhat-ky)
  khung: 300,             // khung gần nhất giữ để thống kê JPEG (tổng số khung đếm riêng)
  cuaSoKhungMs: 60000,    // mốc gửi khung chỉ cần cho cửa sổ 60 s
  boDaGui: 200,           // bộ ba quan sát đã gửi ứng viên (T5.6)
  luotHienThi: 200,       // lượt hội thoại hiện trên trang (#hoi-thoai)
  dongTien: 2000,         // dòng bảng tiền giữ trong trang (CSV, window.__laTien)
  dongTienHienThi: 300,   // dòng bảng tiền vẽ ra (#bt-bang)
};

// Thêm vào cuối, bỏ phần tử cũ nhất khi quá trần.
export function themCoGioiHan(mang, x, toiDa) {
  mang.push(x);
  if (mang.length > toiDa) mang.splice(0, mang.length - toiDa);
  return mang;
}

// Set giữ thứ tự thêm: quá trần thì bỏ phần tử thêm sớm nhất.
export function themSetCoGioiHan(set, x, toiDa) {
  set.delete(x);
  set.add(x);
  while (set.size > toiDa) set.delete(set.values().next().value);
  return set;
}

// Bỏ các mốc (tăng dần) cũ hơn cửa sổ.
export function boMocCu(thoiDiem, bayGio, cuaSoMs) {
  let i = 0;
  while (i < thoiDiem.length && bayGio - thoiDiem[i] > cuaSoMs) i++;
  if (i) thoiDiem.splice(0, i);
  return thoiDiem;
}

// Hội thoại: giữ tối đa `toiDa` dòng (mỗi lượt có dòng "Bạn nói" và "Trợ lý trả lời") mới nhất trong danh sách
// (phần tử con theo thứ tự cũ → mới). Không đếm theo số lượt vì phiên máy chủ mới đánh số lại từ 1 (L-34).
// Bỏ dòng cũ ở đầu và khoá của nó trong Map; sau khi bỏ, vạch "Phiên mới" (class `vach`) còn đứng đầu cũng bỏ.
export function catHoiThoai(ds, dong, toiDa) {
  let thua = [...ds.children].filter((x) => x.className !== 'vach').length - toiDa;
  if (thua <= 0) return 0;
  let daBo = 0;
  while (ds.firstElementChild && (thua > 0 || ds.firstElementChild.className === 'vach')) {
    const x = ds.firstElementChild;
    x.remove();
    if (x.className === 'vach') continue;
    for (const [k, v] of dong) if (v === x) dong.delete(k);
    thua--;
    daBo++;
  }
  return daBo;
}
