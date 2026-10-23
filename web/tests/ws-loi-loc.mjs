// Bộ lọc lỗi console cho smoke-ws (review la-qa premerge 2fd0b6e, lead 18:27). Smoke CỐ Ý tắt máy chủ giữa phiên và tải
// lại trang khi WS đang nối; Firefox khi đó ghi một trong hai câu dưới, tuỳ thời điểm. Chỉ bỏ qua đúng hai câu này, nguyên
// văn từ đầu đến cuối, đúng URL ws://127.0.0.1:<cổng smoke>/ws, và chỉ trong khoảng smoke gây ra. Dòng bị bỏ qua được giữ
// lại kèm lý do để in ra, không xoá mất.

const thoat = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

export function taoBoLocWs(cong) {
  if (!Number.isInteger(cong) || cong <= 0 || cong > 65535) throw new Error(`cổng không hợp lệ: ${cong}`);
  const url = thoat(`ws://127.0.0.1:${cong}/ws`);
  const mau = [
    ['khong_noi_duoc', new RegExp(`^error: Firefox can[’']t establish a connection to the server at ${url}\\.$`)],
    ['ngat_khi_tai_trang', new RegExp(`^error: The connection to ${url} was interrupted while the page was loading\\.$`)],
  ];
  // → tên lý do nếu dòng là một trong hai lỗi mong đợi, ngược lại null
  return (dong) => mau.find(([, re]) => re.test(dong))?.[0] ?? null;
}

// Chuyển các dòng lỗi mong đợi từ chỉ số `tu` trở đi của loiTrang sang boQua ({dong, lyDo, khoang}); giữ nguyên dòng khác.
export function locLoiWs(loiTrang, tu, laLoiWs, khoang, boQua) {
  for (let i = loiTrang.length - 1; i >= tu; i--) {
    const lyDo = laLoiWs(loiTrang[i]);
    if (lyDo) boQua.unshift({ dong: loiTrang.splice(i, 1)[0], lyDo, khoang });
  }
}
