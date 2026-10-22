// Phím trên trang (L-17 gửi ngay, T4.65). Hàm thuần để test bằng node.
//
// Firefox trên Linux giữ focus ở nút vừa bấm chuột. Khi đó Space/Enter kích hoạt lại nút đó (vd "Tạm dừng nhìn")
// thay vì "gửi ngay" như hướng dẫn. Vì vậy sau một cú bấm CHUỘT (event.detail > 0) vào nút / summary / ô tích, trang
// bỏ focus khỏi phần tử đó. Bấm bằng bàn phím (detail = 0) thì giữ focus để người dùng bàn phím không mất chỗ.

// Phần tử mà Space/Enter sẽ kích hoạt lại nếu còn giữ focus sau cú bấm chuột.
export const CHON_BO_FOCUS = 'button, summary, input[type="checkbox"], input[type="radio"]';
// Phần tử tự xử lý Enter/Space (gõ chữ, mở danh sách, kích hoạt): trang không bắt phím "gửi ngay" ở đây.
export const CHON_GIU_PHIM = 'input, textarea, select, button, summary, a, [contenteditable], [role="button"], [tabindex]';

// Phần tử cần bỏ focus sau cú click, hoặc null. `target` là event.target, `detail` là event.detail (số lần bấm chuột).
export function canBoFocus(target, detail) {
  if (!(detail > 0) || !target?.closest) return null;
  const el = target.closest(CHON_BO_FOCUS);
  if (el) return el;
  const nhan = target.closest('label');              // bấm vào nhãn: focus nhảy sang ô tích của nhãn
  return nhan?.control?.matches?.(CHON_BO_FOCUS) ? nhan.control : null;
}

// Enter/Space này có phải phím "gửi ngay" không (L-17): không lặp, và focus không ở phần tử tự xử lý phím.
export function laPhimGuiNgay({ key, repeat, target }) {
  if (repeat || (key !== 'Enter' && key !== ' ')) return false;
  return !target?.closest?.(CHON_GIU_PHIM);
}
