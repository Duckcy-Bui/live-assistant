// T5.49: nhắc mức thu micro lúc Bắt đầu phiên (L-20: 50%). Máy chủ đọc bằng wpctl (voice, chỉ đọc) và gửi `mic_level`;
// trang chỉ nhắc kèm lệnh để người dùng tự chỉnh, không tự đổi mức thu. Câu chữ theo ui-copy mục 21 (la-po e7deb1a).

export const LENH_MUC_THU = 'wpctl set-volume @DEFAULT_AUDIO_SOURCE@ 0.5';
export const LENH_BO_TAT_TIENG = 'wpctl set-mute @DEFAULT_AUDIO_SOURCE@ 0';
// la-voice: wpctl đọc nguồn thu MẶC ĐỊNH của hệ thống, có thể khác micro Firefox đang dùng.
export const GHI_CHU_NGUON = 'Thông tin và các lệnh trên áp dụng cho micro mặc định của máy; nếu Firefox dùng micro khác, '
  + 'hãy kiểm tra đúng thiết bị trước khi chỉnh.';
export const GHI_CHU_TU_CHINH = 'Trang không tự đổi mức thu hay bật micro. Thông tin được kiểm tra lại ở lần Bắt đầu tiếp theo.';
const GHI_CHU = `${GHI_CHU_NGUON} ${GHI_CHU_TU_CHINH}`;

// Phần trăm: 1.00 → "100", 0.355 → "35,5" (dấu phẩy tiếng Việt); 0 vẫn là "0".
export const phanTram = (v) => (v * 100).toLocaleString('vi-VN', { maximumFractionDigits: 1 });

// m: tin mic_level {volume, muted, expected, ok}. Trả {chu, lenh, ghiChu} để hiện, hoặc null.
// Đúng mức hay không theo `ok` của máy chủ (ngưỡng ±0,02 như voice), trang không tự đặt ngưỡng. Thiếu dữ liệu
// (không có số, không có `ok`) thì không nhắc. Tắt tiếng được nhắc trước, với lệnh bỏ tắt tiếng.
export function nhacMucThu(m) {
  if (!m || typeof m.volume !== 'number' || !Number.isFinite(m.volume)) return null;
  if (m.muted === true) {
    return { chu: 'Lúc bắt đầu phiên, micro mặc định của máy bị tắt tiếng. Bạn có thể bật lại bằng lệnh dưới đây.',
      lenh: LENH_BO_TAT_TIENG, ghiChu: GHI_CHU };
  }
  if (m.ok !== false) return null;
  return {
    chu: `Lúc bắt đầu phiên, mức thu micro mặc định của máy là ${phanTram(m.volume)}%, khác mức 50% đã chốt. `
      + 'Bạn có thể chỉnh bằng lệnh dưới đây.',
    lenh: LENH_MUC_THU,
    ghiChu: GHI_CHU,
  };
}
