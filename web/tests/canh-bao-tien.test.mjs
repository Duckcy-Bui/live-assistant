// T5.44: cảnh báo trần tiền ngày và chữ mục "Model" ở thanh trạng thái.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CAU_TRAN, mucTheoChiPhi, mucTheoThongBao, mucCaoNhat, chuModel, chuNguonDuPhong } from '../canh-bao-tien.js';

test('mức theo tiền hôm nay: dưới 80% không báo; từ 80% là gần trần; bằng trần là chạm (như ledger của brain)', () => {
  assert.equal(mucTheoChiPhi({ today: 15999, day_cap: 20000 }), null);
  assert.equal(mucTheoChiPhi({ today: 16000, day_cap: 20000 }), 'gan');
  assert.equal(mucTheoChiPhi({ today: 19999.9, day_cap: 20000 }), 'gan');
  assert.equal(mucTheoChiPhi({ today: 20000, day_cap: 20000 }), 'cham');
  assert.equal(mucTheoChiPhi({ today: 25000, day_cap: 20000 }), 'cham');
});

test('thiếu số hoặc trần 0 thì không đoán mức', () => {
  assert.equal(mucTheoChiPhi({ session: 3 }), null);
  assert.equal(mucTheoChiPhi({ today: 5, day_cap: 0 }), null);
  assert.equal(mucTheoChiPhi(null), null);
});

test('notice budget_80/budget_100 → mức; mã khác không đổi mức', () => {
  assert.equal(mucTheoThongBao('budget_80'), 'gan');
  assert.equal(mucTheoThongBao('budget_100'), 'cham');
  assert.equal(mucTheoThongBao('slow'), null);
});

test('lấy mức cao nhất trong các nguồn', () => {
  assert.equal(mucCaoNhat(null, null), null);
  assert.equal(mucCaoNhat('gan', null), 'gan');
  assert.equal(mucCaoNhat(null, 'cham', 'gan'), 'cham');
});

test('câu cảnh báo giữ đúng câu đã duyệt của notice (ui-copy 16)', () => {
  assert.equal(CAU_TRAN.gan, 'Đã tới mức cảnh báo chi phí. Phiên vẫn bật.');
  assert.equal(CAU_TRAN.cham, 'Đã chạm trần tiền. Phiên vẫn bật nhưng chưa thể trả lời.');
});

test('chữ model (ui-copy 20): theo cài đặt; lượt vừa rồi khác model thì ghi thêm; thiếu thì câu dự phòng', () => {
  const ds = { 'claude-sonnet-5-5': 'Sonnet 5.5', 'claude-haiku-4-5-20251001': 'Haiku 4.5', fake: 'Giả' };
  const ten = (id) => ds[id] ?? null;
  const haiku = { id: 'claude-haiku-4-5-20251001', name: 'Haiku 4.5' };
  assert.equal(chuModel(haiku, null, ten), 'Theo cài đặt: Haiku 4.5');
  assert.equal(chuModel(haiku, 'claude-haiku-4-5-20251001', ten), 'Theo cài đặt: Haiku 4.5');
  assert.equal(chuModel(haiku, 'claude-sonnet-5-5', ten), 'Theo cài đặt: Haiku 4.5 (lượt vừa rồi: Sonnet 5.5)');
  assert.equal(chuModel(haiku, 'fake', ten), 'Theo cài đặt: Haiku 4.5');
  assert.equal(chuModel(haiku, 'model-la', ten), 'Theo cài đặt: Haiku 4.5');      // không có tên xác nhận: không đoán
  assert.equal(chuModel(null, 'claude-sonnet-5-5', ten), 'Lượt vừa rồi: Sonnet 5.5');
  assert.equal(chuModel(null, 'model-la', ten), 'Theo cấu hình máy chủ');
  assert.equal(chuModel(null, null, ten), 'Theo cấu hình máy chủ');
});

test('T5.57 (ui-copy 23): câu nguồn dự phòng trong mục Model theo lượt thực tế', () => {
  assert.equal(chuNguonDuPhong({ turn: 5, name: 'Nguồn B' }, null), 'Đang thử nguồn dự phòng: Nguồn B');
  assert.equal(chuNguonDuPhong({ turn: 5, name: null }, null), 'Đang thử nguồn dự phòng');
  assert.equal(chuNguonDuPhong(null, { answeredFallback: true, tried: true, answered: true, name: 'Nguồn B' }),
    'Nguồn của lượt vừa rồi: Nguồn B (dự phòng)');
  assert.equal(chuNguonDuPhong(null, { answeredFallback: true, tried: true, answered: true, name: null }),
    'Nguồn của lượt vừa rồi: nguồn dự phòng');
  assert.equal(chuNguonDuPhong(null, { answeredFallback: false, tried: true, answered: false, name: 'Nguồn B' }),
    'Lượt vừa rồi đã thử nguồn dự phòng: Nguồn B');
  assert.equal(chuNguonDuPhong(null, { answeredFallback: false, tried: true, answered: false, name: null }),
    'Lượt vừa rồi đã thử nguồn dự phòng');
  // đã thử dự phòng nhưng nguồn chính trả lời (bản soạn dự phòng bị bỏ): không ghi gì
  assert.equal(chuNguonDuPhong(null, { answeredFallback: false, tried: true, answered: true, name: 'Nguồn B' }), '');
  assert.equal(chuNguonDuPhong(null, null), '');          // lượt thường / cờ tắt
});
