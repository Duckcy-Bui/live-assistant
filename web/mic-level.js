// T5.49: nhắc mức thu micro lúc Bắt đầu phiên (L-20: 50%). Máy chủ đọc bằng wpctl (voice, chỉ đọc) và gửi `mic_level`;
// trang chỉ nhắc kèm lệnh để người dùng tự chỉnh, không tự đổi mức thu. Câu chữ là nháp, chờ la-po chốt vào ui-copy.

export const LENH_MUC_THU = 'wpctl set-volume @DEFAULT_AUDIO_SOURCE@ 0.5';
export const LENH_BO_TAT_TIENG = 'wpctl set-mute @DEFAULT_AUDIO_SOURCE@ 0';

// m: tin mic_level {volume, muted, expected, ok}. Trả {chu, lenh} để hiện, hoặc null (đúng mức / không đọc được).
// Đúng mức hay không theo `ok` của máy chủ (ngưỡng ±0,02 như voice).
export function nhacMucThu(m) {
  if (!m || typeof m.volume !== 'number' || !Number.isFinite(m.volume)) return null;
  if (m.muted === true) return { chu: 'Micro đang bị tắt tiếng trong hệ thống. Bật lại bằng lệnh:', lenh: LENH_BO_TAT_TIENG };
  const kyVong = typeof m.expected === 'number' ? m.expected : 0.5;
  if (m.ok === true) return null;
  const pt = Math.round(m.volume * 100);
  return {
    chu: `Mức thu micro đang là ${pt}%, nên để ${Math.round(kyVong * 100)}%. Mức cao dễ làm tiếng bị rè, nhận giọng nói dễ sai. Chỉnh bằng lệnh:`,
    lenh: LENH_MUC_THU,
  };
}
