// T5.78: nhắc khi chia sẻ cả màn hình (ui-copy mục 24).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { nhacNguon, NHAC_CA_MAN_HINH } from '../share-warn.js';

test('chỉ nhắc khi displaySurface là monitor; cửa sổ, tab hoặc thiếu thông tin thì không nhắc, không đoán', () => {
  assert.equal(nhacNguon('monitor'), NHAC_CA_MAN_HINH);
  assert.match(NHAC_CA_MAN_HINH, /^Bạn đang chia sẻ cả màn hình\. .*“Chọn lại cửa sổ” để chỉ chia sẻ một cửa sổ\.$/);
  for (const s of ['window', 'browser', undefined, null, '']) assert.equal(nhacNguon(s), null);
});
