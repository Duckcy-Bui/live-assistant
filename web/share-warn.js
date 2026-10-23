// T5.78 (ui-copy mục 24): nhắc khi nguồn chia sẻ hiện tại là cả màn hình. Không chặn, không tự đóng hay đổi nguồn.
// Loại nguồn lấy qua loaiNguon() (dùng chung với khung G2): thiếu cả hai trường thì không đoán.

// Loại nguồn từ track.getSettings() (lead 16:30): displaySurface chuẩn; Firefox 153 không báo trường này (g2-05.md:32,
// la-voice 16:30) nên khi thiếu thì lấy mediaSource riêng của Firefox ('screen' = cả màn hình). Trả {loai, tu}: loai là
// 'monitor' | 'window' | 'browser' | null, tu là tên trường đã báo ('displaySurface' | 'mediaSource' | null).
const THEO_DISPLAY = { monitor: 'monitor', window: 'window', browser: 'browser' };
const THEO_MEDIA = { screen: 'monitor', window: 'window', browser: 'browser' };
export function loaiNguon(st) {
  if (THEO_DISPLAY[st?.displaySurface]) return { loai: THEO_DISPLAY[st.displaySurface], tu: 'displaySurface' };
  if (THEO_MEDIA[st?.mediaSource]) return { loai: THEO_MEDIA[st.mediaSource], tu: 'mediaSource' };
  return { loai: null, tu: null };
}
export const NHAC_CA_MAN_HINH = 'Bạn đang chia sẻ cả màn hình. Hình gửi cho trợ lý sẽ gồm mọi thứ đang hiện trên màn hình này, '
  + 'kể cả thông báo và cửa sổ khác. Nên bấm “Chọn lại cửa sổ” để chỉ chia sẻ một cửa sổ.';

export function nhacNguon(loai) {
  return loai === 'monitor' ? NHAC_CA_MAN_HINH : null;
}

// Chữ ở ô Đo đạc → Nguồn: loại nguồn và trường nào báo nó (lead 16:30 (4)).
export function chuLoaiNguon({ loai, tu }) {
  const ten = { window: 'Cửa sổ', monitor: 'Toàn màn hình', browser: 'Tab trình duyệt' }[loai];
  return ten ? `${ten} (theo ${tu})` : 'Chưa rõ kiểu nguồn (trình duyệt không báo displaySurface hay mediaSource)';
}
