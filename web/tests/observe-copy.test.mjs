import test from 'node:test';
import assert from 'node:assert/strict';
import { chuQuanSat } from '../observe-copy.js';

const SAN = { available: true, enabled: true, paused_reason: null, phienChay: true, coNguon: true, tamNhin: false,
  tamNghe: false, hien: true, dangTroChuyen: false };

test('chuQuanSat theo thứ tự ui-copy mục 8', () => {
  assert.equal(chuQuanSat({ ...SAN, available: false }).chu, '');
  assert.equal(chuQuanSat({ ...SAN, dangCapNhat: true }).chu, 'Đang cập nhật tự quan sát…');
  assert.equal(chuQuanSat({ ...SAN, enabled: false, paused_reason: 'budget' }).chu, 'Tự quan sát đang tắt.');
  assert.equal(chuQuanSat({ ...SAN, paused_reason: 'budget' }).chu, 'Đã hết ngân sách tự quan sát trong giờ này.');
  const rl = chuQuanSat({ ...SAN, paused_reason: 'rate_limit', retry_at_trang: null });
  assert.ok(rl.chu.startsWith('Tự quan sát đã chạm giới hạn số lần') && rl.goiY === '');   // không tự dựng giờ
  assert.ok(chuQuanSat({ ...SAN, paused_reason: 'rate_limit', retry_at_trang: Date.now() }).goiY.startsWith('Dự kiến nhắc lại được từ khoảng'));
  assert.equal(chuQuanSat({ ...SAN, paused_reason: 'loai_moi' }).chu, 'Tự quan sát đang tạm ngừng.');
  assert.equal(chuQuanSat({ ...SAN, phienChay: false }).chu, 'Tự quan sát tạm ngừng vì phiên đã dừng.');
  assert.equal(chuQuanSat({ ...SAN, coNguon: false }).chu, 'Chia sẻ cửa sổ để dùng tự quan sát.');
  assert.equal(chuQuanSat({ ...SAN, tamNhin: true }).chu, 'Tự quan sát tạm ngừng vì bạn đã tạm dừng nhìn.');
  assert.equal(chuQuanSat({ ...SAN, tamNghe: true }).chu, 'Tự quan sát tạm ngừng vì bạn đã tạm dừng nghe.');
  assert.equal(chuQuanSat({ ...SAN, hien: false }).chu, 'Tự quan sát tạm ngừng khi trang không hiển thị.');
  assert.equal(chuQuanSat({ ...SAN, dangTroChuyen: true }).chu, 'Tự quan sát đang chờ cuộc trò chuyện.');
  assert.equal(chuQuanSat(SAN).chu, 'Đã bật tự quan sát cho cửa sổ đang chia sẻ.');
});
