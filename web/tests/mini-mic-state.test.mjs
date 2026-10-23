// C03: trangThaiNho (app.js) báo nghe = chua_san_sang khi phiên bật mà chưa có micro; không lẫn với tạm dừng.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { chuanTrangThai, tieuDe, CHU } from '../mini-bridge.js';

const app = readFileSync(new URL('../app.js', import.meta.url), 'utf8');
const a = app.indexOf('function trangThaiNho()');
const b = app.indexOf('\nnguonNho = taoNguon', a);
assert.ok(a >= 0 && b > a);

function chay({ phien = 'active', stream = {}, tamNghe = false } = {}) {
  const nodes = { 'tai-nghe': { checked: false } };
  const c = { phien, mc: { stream, tamNghe }, ketNoi: { sanSang: true }, cho: { turn: null }, nho: { noiChen: false, cau: null },
    dangPhatMau: false, luotMau: null, trangThaiXuLy: 'idle', trangThaiNhin: () => 'off', chuModel: () => null,
    caiDat: { modelDangDung: () => null, tenModel: () => '' }, modelCuoi: null, chiPhiCuoi: null, hoSoDaXacNhan: null,
    mucTranHienTai: () => null, $: (id) => nodes[id] ?? { textContent: '' } };
  vm.createContext(c);
  vm.runInContext(app.slice(a, b), c);
  return c.trangThaiNho();
}

test('phiên bật, mất micro → chua_san_sang; khung nhỏ ghi "Micro chưa sẵn sàng", không phải tạm dừng', () => {
  const st = chay({ stream: null });
  assert.equal(st.nghe, 'chua_san_sang');
  assert.equal(tieuDe(chuanTrangThai({ ...st, phien: 'dang_chay' })), CHU.micChuaSanSang);
  assert.equal(chay({ stream: null, tamNghe: true }).nghe, 'chua_san_sang');   // mất micro hơn lựa chọn tạm dừng cũ
});

test('có micro: tạm dừng / đang nghe như cũ; phiên dừng thì không báo chưa sẵn sàng', () => {
  assert.equal(chay({ tamNghe: true }).nghe, 'tam_dung');
  assert.equal(chay().nghe, 'dang_nghe');
  assert.equal(chay({ phien: 'stopped', stream: null }).nghe, 'dang_nghe');
});
