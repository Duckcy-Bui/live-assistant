// Chữ trạng thái tự quan sát theo ui-copy mục 8 (websocket.md 4.14). Hàm thuần để test bằng node.
// Trả { chu, goiY } — chữ chính và lời giải thích phụ (có thể rỗng). Không gọi TTS, không thay đèn nghe/nhìn.
const gioPhut = (ms) => new Date(ms).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });

export function chuQuanSat(s) {
  if (!s.available) return { chu: '', goiY: '' };                 // ẩn cả mục
  if (s.dangCapNhat) return { chu: 'Đang cập nhật tự quan sát…', goiY: '' };
  if (!s.enabled) return { chu: 'Tự quan sát đang tắt.', goiY: '' };
  if (s.paused_reason === 'budget') {
    return { chu: 'Đã hết ngân sách tự quan sát trong giờ này.',
      goiY: 'Đã tạm ngừng nhắc tự động. Bạn vẫn có thể hỏi nếu ngân sách chung còn đủ.' };
  }
  if (s.paused_reason === 'rate_limit') {
    return { chu: 'Tự quan sát đã chạm giới hạn số lần trong 60 phút gần nhất. Đã tạm ngừng nhắc tự động.',
      goiY: typeof s.retry_at_trang === 'number' ? `Dự kiến nhắc lại được từ khoảng ${gioPhut(s.retry_at_trang)}.` : '' };
  }
  if (s.paused_reason) return { chu: 'Tự quan sát đang tạm ngừng.', goiY: '' };
  if (!s.phienChay) return { chu: 'Tự quan sát tạm ngừng vì phiên đã dừng.', goiY: '' };
  if (!s.coNguon) return { chu: 'Chia sẻ cửa sổ để dùng tự quan sát.', goiY: '' };
  if (s.tamNhin) return { chu: 'Tự quan sát tạm ngừng vì bạn đã tạm dừng nhìn.', goiY: '' };
  if (s.tamNghe) return { chu: 'Tự quan sát tạm ngừng vì bạn đã tạm dừng nghe.', goiY: '' };
  if (!s.hien) return { chu: 'Tự quan sát tạm ngừng khi trang không hiển thị.', goiY: '' };
  if (s.dangTroChuyen) return { chu: 'Tự quan sát đang chờ cuộc trò chuyện.', goiY: '' };
  return { chu: 'Đã bật tự quan sát cho cửa sổ đang chia sẻ.', goiY: '' };
}
