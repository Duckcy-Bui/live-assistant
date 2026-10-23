// T5.74: câu riêng tư về giọng đọc ở màn hình đầu (ui-copy mục 1, la-po 4259793), theo welcome.privacy.tts_mode do máy
// chủ suy từ TOÀN BỘ chuỗi [[tts.chain]]. Trả {truoc, ten, sau}: trang ghép truoc + <b>ten</b> + sau (ten có thể null).
export function cauGiongRiengTu(privacy) {
  const p = privacy ?? {};
  if (p.tts_mode === 'shop') {
    return { truoc: 'Khi dùng giọng trong máy, chữ câu trả lời không gửi ra ngoài để tạo giọng. Khi cần dịch vụ đọc dự phòng của shop, chữ câu trả lời được gửi tới ',
      ten: p.tts ?? 'dịch vụ đọc dự phòng', sau: '.' };
  }
  if (p.tts_mode === 'local') return { truoc: 'Giọng đọc chỉ chạy trong máy; chữ câu trả lời không gửi ra ngoài để tạo giọng.', ten: null, sau: '' };
  if (p.tts_mode === 'fake') return { truoc: 'Không gửi ra ngoài (chế độ giả).', ten: null, sau: '' };
  // Máy chủ cũ (chưa có tts_mode) hoặc chuỗi chưa rõ: giữ câu cũ, không tự coi là giả hay chỉ trong máy.
  return { truoc: 'Khi dùng giọng VieNeu trong máy, chữ câu trả lời không gửi ra ngoài để tạo giọng. Khi cần dịch vụ đọc dự phòng của shop, chữ câu trả lời được gửi tới ',
    ten: p.tts ?? 'dịch vụ đọc', sau: '.' };
}
