// T5.78 (ui-copy mục 24): nhắc khi nguồn chia sẻ hiện tại là cả màn hình. Chỉ dựa vào
// track.getSettings().displaySurface; thiếu thì không đoán (giữ nhãn "Chưa rõ kiểu nguồn" ở ô Nguồn). Không chặn,
// không tự đóng hay đổi nguồn.
export const NHAC_CA_MAN_HINH = 'Bạn đang chia sẻ cả màn hình. Hình gửi cho trợ lý sẽ gồm mọi thứ đang hiện trên màn hình này, '
  + 'kể cả thông báo và cửa sổ khác. Nên bấm “Chọn lại cửa sổ” để chỉ chia sẻ một cửa sổ.';

export function nhacNguon(displaySurface) {
  return displaySurface === 'monitor' ? NHAC_CA_MAN_HINH : null;
}
