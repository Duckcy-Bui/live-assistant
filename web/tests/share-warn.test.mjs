// T5.78: nhắc khi chia sẻ cả màn hình (ui-copy mục 24); loại nguồn dùng chung với khung G2 (lead 16:30).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { nhacNguon, NHAC_CA_MAN_HINH, loaiNguon, chuLoaiNguon } from '../share-warn.js';

test('chỉ nhắc khi loại nguồn là monitor; cửa sổ, tab hoặc thiếu thông tin thì không nhắc, không đoán', () => {
  assert.equal(nhacNguon('monitor'), NHAC_CA_MAN_HINH);
  assert.match(NHAC_CA_MAN_HINH, /^Bạn đang chia sẻ cả màn hình\. .*“Chọn lại cửa sổ” để chỉ chia sẻ một cửa sổ\.$/);
  for (const s of ['window', 'browser', undefined, null, '']) assert.equal(nhacNguon(s), null);
});

test('loại nguồn: displaySurface có; chỉ mediaSource (Firefox); cả hai thiếu; screen = cả màn hình', () => {
  // displaySurface có thì dùng, kể cả khi mediaSource nói khác
  assert.deepEqual(loaiNguon({ displaySurface: 'window', mediaSource: 'screen' }), { loai: 'window', tu: 'displaySurface' });
  assert.deepEqual(loaiNguon({ displaySurface: 'monitor' }), { loai: 'monitor', tu: 'displaySurface' });
  // chỉ mediaSource (Firefox 153 không báo displaySurface)
  assert.deepEqual(loaiNguon({ mediaSource: 'window' }), { loai: 'window', tu: 'mediaSource' });
  assert.deepEqual(loaiNguon({ mediaSource: 'browser' }), { loai: 'browser', tu: 'mediaSource' });
  // screen = cả màn hình
  assert.deepEqual(loaiNguon({ mediaSource: 'screen' }), { loai: 'monitor', tu: 'mediaSource' });
  // cả hai thiếu hoặc giá trị lạ: không đoán
  for (const st of [{}, null, undefined, { displaySurface: '', mediaSource: 'camera' }, { mediaSource: 'application' }]) {
    assert.deepEqual(loaiNguon(st), { loai: null, tu: null }, JSON.stringify(st));
  }
  assert.equal(nhacNguon(loaiNguon({ mediaSource: 'screen' }).loai), NHAC_CA_MAN_HINH);
  // ô Đo đạc → Nguồn ghi loại và trường đã báo
  assert.equal(chuLoaiNguon(loaiNguon({ mediaSource: 'screen' })), 'Toàn màn hình (theo mediaSource)');
  assert.equal(chuLoaiNguon(loaiNguon({ displaySurface: 'window' })), 'Cửa sổ (theo displaySurface)');
  assert.equal(chuLoaiNguon(loaiNguon({})), 'Chưa rõ kiểu nguồn (trình duyệt không báo displaySurface hay mediaSource)');
});
