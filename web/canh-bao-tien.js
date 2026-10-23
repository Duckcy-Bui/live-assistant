// T5.44 (GĐ4, dùng hằng ngày): cảnh báo trần tiền ngày luôn hiện ở thanh trạng thái và tên model đang dùng.
// Ngưỡng giống brain (ledger.snapshot: warn ≥ 80% trần, blocked ≥ trần). Câu chữ là câu đã duyệt cho notice
// budget_80/budget_100 (ui-copy mục 16).

export const CAU_TRAN = {
  gan: 'Đã tới mức cảnh báo chi phí. Phiên vẫn bật.',
  cham: 'Đã chạm trần tiền. Phiên vẫn bật nhưng chưa thể trả lời.',
};
const BAC = { gan: 1, cham: 2 };

// Mức theo số tiền của tin cost (today/day_cap). Thiếu số thì null (không đoán).
export function mucTheoChiPhi(m) {
  if (typeof m?.today !== 'number' || typeof m?.day_cap !== 'number' || !(m.day_cap > 0)) return null;
  return m.today >= m.day_cap ? 'cham' : m.today >= m.day_cap * 0.8 ? 'gan' : null;
}

// Mức theo notice của brain.
export function mucTheoThongBao(code) {
  return code === 'budget_100' ? 'cham' : code === 'budget_80' ? 'gan' : null;
}

// Mức cao nhất trong các nguồn (cost, notice, state budget_paused).
export function mucCaoNhat(...ds) {
  return ds.reduce((a, b) => ((BAC[b] ?? 0) > (BAC[a] ?? 0) ? b : a), null);
}

// Chữ mục "Model" (ui-copy mục 20): model lượt thường theo giá trị máy chủ đã lưu; lượt vừa rồi dùng model khác
// (vd nghĩ kỹ) thì ghi thêm. Tên chỉ lấy từ danh sách máy chủ xác nhận, không đoán; bỏ bản giả `fake`.
// dangDung: {id, name} | null; cuoi: id model của lượt vừa rồi (cost.last.llm_model) | null;
// ten(id) → tên trong danh sách hoặc null. duPhong (T5.57): cost.last.provider_is_fallback của lượt vừa rồi; true thì
// ghi rõ lượt đó dùng nguồn dự phòng (câu nháp chờ la-po), dù tên model không có trong danh sách.
export function chuModel(dangDung, cuoi, ten = () => null, duPhong = false) {
  const tenCuoi = typeof cuoi === 'string' && cuoi !== 'fake' ? ten(cuoi) : null;
  if (duPhong === true) {
    const ve = `nguồn dự phòng${tenCuoi ? ` ${tenCuoi}` : ''}`;
    return dangDung ? `Theo cài đặt: ${dangDung.name} (lượt vừa rồi: ${ve})` : `Lượt vừa rồi: ${ve}`;
  }
  if (!dangDung) return tenCuoi ? `Lượt vừa rồi: ${tenCuoi}` : 'Theo cấu hình máy chủ';
  if (tenCuoi && cuoi !== dangDung.id) return `Theo cài đặt: ${dangDung.name} (lượt vừa rồi: ${tenCuoi})`;
  return `Theo cài đặt: ${dangDung.name}`;
}
