import test from 'node:test';
import assert from 'node:assert/strict';
import { chuQuanSat } from '../observe-copy.js';

const SAN = { available: true, enabled: true, paused_reason: null, phienChay: true, coNguon: true, tamNhin: false,
  tamNghe: false, hien: true, dangTroChuyen: false };

test('chuQuanSat theo thứ tự ui-copy mục 8 (bản d6b4647)', () => {
  assert.equal(chuQuanSat({ ...SAN, available: false }).chu, '');
  const capNhat = chuQuanSat({ ...SAN, enabled: false, dangCapNhat: true });
  assert.equal(capNhat.chu, 'Tự quan sát đang tắt.');                       // "Đang cập nhật" không đổi nhãn đã xác nhận
  assert.equal(capNhat.goiY, 'Đang cập nhật tự quan sát…');
  assert.equal(chuQuanSat({ ...SAN, enabled: false, paused_reason: 'budget' }).chu, 'Tự quan sát đang tắt.');
  // trạng thái trang đứng trước lý do chặn; lý do chặn xuống dòng phụ
  const dung = chuQuanSat({ ...SAN, phienChay: false, paused_reason: 'budget' });
  assert.equal(dung.chu, 'Tự quan sát tạm ngừng vì phiên đã dừng.');
  assert.equal(dung.goiY, 'Đã hết ngân sách tự quan sát trong giờ này.');
  assert.equal(chuQuanSat({ ...SAN, tamNghe: true, tamNhin: true }).chu, 'Tự quan sát tạm ngừng vì bạn đã tạm dừng nghe.');
  assert.equal(chuQuanSat({ ...SAN, tamNhin: true }).chu, 'Tự quan sát tạm ngừng vì bạn đã tạm dừng nhìn.');
  assert.equal(chuQuanSat({ ...SAN, coNguon: false }).chu, 'Chia sẻ cửa sổ để dùng tự quan sát.');
  assert.equal(chuQuanSat({ ...SAN, hien: false, paused_reason: 'rate_limit' }).chu, 'Tự quan sát tạm ngừng khi trang không hiển thị.');
  assert.equal(chuQuanSat({ ...SAN, paused_reason: 'budget' }).chu, 'Đã hết ngân sách tự quan sát trong giờ này.');
  const rl = chuQuanSat({ ...SAN, paused_reason: 'rate_limit', retry_at_trang: null, dangTroChuyen: true });
  assert.ok(rl.chu.startsWith('Tự quan sát đã chạm giới hạn số lần') && rl.goiY === '');   // chưa căn giờ: bỏ dòng hẹn
  assert.ok(chuQuanSat({ ...SAN, paused_reason: 'rate_limit', retry_at_trang: Date.now() }).goiY.startsWith('Có thể kiểm tra lại sau'));
  assert.equal(chuQuanSat({ ...SAN, paused_reason: 'loai_moi' }).chu, 'Tự quan sát đang tạm ngừng.');
  assert.equal(chuQuanSat({ ...SAN, dangTroChuyen: true }).chu, 'Tự quan sát đang chờ cuộc trò chuyện.');
  assert.equal(chuQuanSat(SAN).chu, 'Đã bật tự quan sát cho cửa sổ đang chia sẻ.');
});
