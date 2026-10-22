// Chữ trạng thái tự quan sát theo ui-copy mục 8 (websocket.md 4.14). Hàm thuần để test bằng node.
// Trả { chu, goiY }: chữ chính và dòng phụ (có thể rỗng). Không gọi TTS, không thay đèn nghe/nhìn.
// Thứ tự: cổng → tắt → phiên dừng → tạm dừng nghe → tạm dừng nhìn → chưa có nguồn → trang ẩn
//         → budget / rate_limit / lý do lạ → đang trò chuyện → sẵn sàng. "Đang cập nhật" là dòng phụ riêng.
const gioPhut = (ms) => new Date(ms).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });

function lyDoChan(s) {
  if (s.paused_reason === 'budget') {
    return { chu: 'Đã hết ngân sách tự quan sát trong giờ này.',
      goiY: 'Đã tạm ngừng nhắc tự động. Bạn vẫn có thể hỏi nếu ngân sách chung còn đủ.' };
  }
  if (s.paused_reason === 'rate_limit') {
    // retry_at_trang chỉ có khi máy chủ gửi retry_at_ms VÀ trang đã căn giờ bằng ping; không tự hẹn thêm.
    return { chu: 'Tự quan sát đã chạm giới hạn số lần trong 60 phút gần nhất. Đã tạm ngừng nhắc tự động.',
      goiY: typeof s.retry_at_trang === 'number' ? `Có thể kiểm tra lại sau ${gioPhut(s.retry_at_trang)}.` : '' };
  }
  if (s.paused_reason) return { chu: 'Tự quan sát đang tạm ngừng.', goiY: '' };
  return null;
}

export function chuQuanSat(s) {
  if (!s.available) return { chu: '', goiY: '' };                 // ẩn cả mục
  const capNhat = s.dangCapNhat ? 'Đang cập nhật tự quan sát…' : '';
  const ghep = (chu, ...phu) => ({ chu, goiY: [...phu, capNhat].filter(Boolean).join(' ') });
  if (!s.enabled) return ghep('Tự quan sát đang tắt.');
  const chan = lyDoChan(s);
  const phuChan = chan ? chan.chu : '';                             // lý do chặn vẫn hiện ở dòng phụ khi nguồn đang dừng
  if (!s.phienChay) return ghep('Tự quan sát tạm ngừng vì phiên đã dừng.', phuChan);
  if (s.tamNghe) return ghep('Tự quan sát tạm ngừng vì bạn đã tạm dừng nghe.', phuChan);
  if (s.tamNhin) return ghep('Tự quan sát tạm ngừng vì bạn đã tạm dừng nhìn.', phuChan);
  if (!s.coNguon) return ghep('Chia sẻ cửa sổ để dùng tự quan sát.', phuChan);
  if (!s.hien) return ghep('Tự quan sát tạm ngừng khi trang không hiển thị.', phuChan);
  if (chan) return ghep(chan.chu, chan.goiY);
  if (s.dangTroChuyen) return ghep('Tự quan sát đang chờ cuộc trò chuyện.');
  return ghep('Đã bật tự quan sát cho cửa sổ đang chia sẻ.');
}
