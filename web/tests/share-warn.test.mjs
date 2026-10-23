// T5.78: nhắc khi chia sẻ cả màn hình (ui-copy mục 24); loại nguồn dùng chung với khung G2 (lead 16:30, 16:39).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { nhacNguon, NHAC_CA_MAN_HINH, NHAC_CHUA_RO, loaiNguon, chuLoaiNguon } from '../share-warn.js';

test('chỉ khẳng định cả màn hình khi displaySurface là monitor; cửa sổ, tab hoặc thiếu thông tin thì không nhắc', () => {
  assert.equal(nhacNguon(loaiNguon({ displaySurface: 'monitor' })), NHAC_CA_MAN_HINH);
  assert.match(NHAC_CA_MAN_HINH, /^Bạn đang chia sẻ cả màn hình\. .*“Chọn lại cửa sổ” để chỉ chia sẻ một cửa sổ\.$/);
  for (const st of [{ displaySurface: 'window' }, { displaySurface: 'browser' }, { mediaSource: 'window' }, {}, null]) {
    assert.equal(nhacNguon(loaiNguon(st)), null, JSON.stringify(st));
  }
  assert.equal(nhacNguon(null), null);                                       // dừng chia sẻ: dọn lời nhắc
});

test('loại nguồn: displaySurface có; chỉ mediaSource window/browser; cả hai thiếu; screen là chưa rõ (Wayland portal)', () => {
  // displaySurface có thì dùng, kể cả khi mediaSource nói khác
  assert.deepEqual(loaiNguon({ displaySurface: 'window', mediaSource: 'screen' }), { loai: 'window', tu: 'displaySurface', tho: 'window' });
  assert.deepEqual(loaiNguon({ displaySurface: 'monitor' }), { loai: 'monitor', tu: 'displaySurface', tho: 'monitor' });
  // chỉ mediaSource (Firefox 153 không báo displaySurface): chỉ tin window/browser
  assert.deepEqual(loaiNguon({ mediaSource: 'window' }), { loai: 'window', tu: 'mediaSource', tho: 'window' });
  assert.deepEqual(loaiNguon({ mediaSource: 'browser' }), { loai: 'browser', tu: 'mediaSource', tho: 'browser' });
  // screen: GNOME Wayland portal báo 'screen' cả khi chọn cửa sổ → chưa rõ, không phải monitor
  assert.deepEqual(loaiNguon({ mediaSource: 'screen' }), { loai: null, tu: 'mediaSource', tho: 'screen' });
  assert.equal(nhacNguon(loaiNguon({ mediaSource: 'screen' })), NHAC_CHUA_RO);
  assert.doesNotMatch(NHAC_CHUA_RO, /^Bạn đang chia sẻ cả màn hình/);       // không khẳng định cả màn hình
  // cả hai thiếu hoặc giá trị lạ
  for (const st of [{}, null, undefined, { displaySurface: '' }]) {
    assert.deepEqual(loaiNguon(st), { loai: null, tu: null, tho: null }, JSON.stringify(st));
  }
  assert.deepEqual(loaiNguon({ mediaSource: 'application' }), { loai: null, tu: 'mediaSource', tho: 'application' });
  assert.equal(nhacNguon(loaiNguon({ mediaSource: 'application' })), null);
  // ô Đo đạc → Nguồn ghi loại và trường đã báo; chưa rõ thì ghi giá trị thô
  assert.equal(chuLoaiNguon(loaiNguon({ mediaSource: 'screen' })), 'screen theo mediaSource, chưa rõ');
  assert.equal(chuLoaiNguon(loaiNguon({ mediaSource: 'window' })), 'Cửa sổ (theo mediaSource)');
  assert.equal(chuLoaiNguon(loaiNguon({ displaySurface: 'monitor' })), 'Toàn màn hình (theo displaySurface)');
  assert.equal(chuLoaiNguon(loaiNguon({})), 'Chưa rõ kiểu nguồn (trình duyệt không báo displaySurface hay mediaSource)');
});
