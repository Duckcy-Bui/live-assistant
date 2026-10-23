// T5.78 (ui-copy mục 24): nhắc khi nguồn chia sẻ hiện tại là cả màn hình. Không chặn, không tự đóng hay đổi nguồn.
// Loại nguồn lấy qua loaiNguon() (dùng chung với khung G2): thiếu cả hai trường thì không đoán.

// Loại nguồn từ track.getSettings() (lead 16:30, sửa 16:39): displaySurface chuẩn; Firefox 153 không báo trường này
// (g2-05.md:32) nên khi thiếu thì xem mediaSource riêng của Firefox. Trên GNOME Wayland, Firefox chọn nguồn qua portal
// nên mediaSource có thể là 'screen' cả khi chọn một cửa sổ (la-voice 16:37): chỉ tin mediaSource khi là 'window' hoặc
// 'browser'; giá trị khác (kể cả 'screen') là CHƯA RÕ. Chỉ displaySurface 'monitor' mới là cả màn hình.
// Trả {loai, tu, tho}: loai 'monitor' | 'window' | 'browser' | null; tu là trường đã báo ('displaySurface' |
// 'mediaSource' | null); tho là giá trị thô của trường đó (để ô Đo đạc ghi, vd 'screen').
const THEO_DISPLAY = { monitor: 'monitor', window: 'window', browser: 'browser' };
const THEO_MEDIA = { window: 'window', browser: 'browser' };
export function loaiNguon(st) {
  const ds = st?.displaySurface;
  const ms = st?.mediaSource;
  if (THEO_DISPLAY[ds]) return { loai: THEO_DISPLAY[ds], tu: 'displaySurface', tho: ds };
  if (THEO_MEDIA[ms]) return { loai: THEO_MEDIA[ms], tu: 'mediaSource', tho: ms };
  if (typeof ms === 'string' && ms) return { loai: null, tu: 'mediaSource', tho: ms };
  return { loai: null, tu: null, tho: null };
}
export const NHAC_CA_MAN_HINH = 'Bạn đang chia sẻ cả màn hình. Hình gửi cho trợ lý sẽ gồm mọi thứ đang hiện trên màn hình này, '
  + 'kể cả thông báo và cửa sổ khác. Nên bấm “Chọn lại cửa sổ” để chỉ chia sẻ một cửa sổ.';
// Nháp, chờ la-po (lead 16:39): mediaSource 'screen' không khẳng định được là cả màn hình.
export const NHAC_CHUA_RO = 'Trình duyệt chưa cho biết bạn đang chia sẻ một cửa sổ hay cả màn hình. Nếu đang chia sẻ cả màn hình, '
  + 'hình gửi cho trợ lý sẽ gồm mọi thứ đang hiện. Nên bấm “Chọn lại cửa sổ” và chọn một cửa sổ.';

// ln: kết quả loaiNguon() (null khi không chia sẻ).
export function nhacNguon(ln) {
  if (ln?.loai === 'monitor') return NHAC_CA_MAN_HINH;
  if (ln?.loai === null && ln.tu === 'mediaSource' && ln.tho === 'screen') return NHAC_CHUA_RO;
  return null;
}

// Chữ ở ô Đo đạc → Nguồn: loại nguồn và trường nào báo nó (lead 16:30 (4)); chưa rõ thì ghi giá trị thô (lead 16:39).
export function chuLoaiNguon({ loai, tu, tho }) {
  const ten = { window: 'Cửa sổ', monitor: 'Toàn màn hình', browser: 'Tab trình duyệt' }[loai];
  if (ten) return `${ten} (theo ${tu})`;
  if (tu) return `${tho} theo ${tu}, chưa rõ`;
  return 'Chưa rõ kiểu nguồn (trình duyệt không báo displaySurface hay mediaSource)';
}
