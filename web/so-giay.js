// Số giây cho câu mô tả "im khoảng {n} giây" (ui-copy 26, la-po a7ab898): tròn giây thì số nguyên, không tròn thì một
// chữ số thập phân với dấu phẩy (1500 ms → "1,5"). Chỉ là chữ; đếm ngược thật vẫn theo hạn của máy chủ (làm tròn lên).
export const chuSoGiay = (ms) => (ms / 1000).toLocaleString('vi-VN', { maximumFractionDigits: 1, useGrouping: false });
