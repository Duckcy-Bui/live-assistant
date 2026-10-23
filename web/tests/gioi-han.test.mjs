// T5.60: phiên chạy nhiều giờ — các danh sách trong trang có trần.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { GIOI_HAN, themCoGioiHan, themSetCoGioiHan, boMocCu, catHoiThoai } from '../gioi-han.js';
import { taoBangTien } from '../cost-table.js';

test('mảng có trần: giữ phần tử mới nhất', () => {
  const a = [];
  for (let i = 0; i < 10000; i++) themCoGioiHan(a, i, GIOI_HAN.nhatKyDong);
  assert.equal(a.length, 500);
  assert.deepEqual([a[0], a.at(-1)], [9500, 9999]);
});

test('Set có trần: bỏ khoá thêm sớm nhất; thêm lại khoá cũ thì thành mới', () => {
  const s = new Set();
  for (let i = 0; i < 1000; i++) themSetCoGioiHan(s, `bo${i}`, GIOI_HAN.boDaGui);
  assert.equal(s.size, 200);
  assert.ok(s.has('bo999') && !s.has('bo799') && s.has('bo800'));
  themSetCoGioiHan(s, 'bo800', 200);
  themSetCoGioiHan(s, 'moi', 200);
  assert.ok(s.has('bo800') && !s.has('bo801'));
});

test('mốc gửi khung: chỉ giữ cửa sổ 60 s, 8 giờ gửi liên tục không lớn dần', () => {
  const t = [];
  for (let ms = 0; ms <= 8 * 3600e3; ms += 2000) boMocCu(t, ms, GIOI_HAN.cuaSoKhungMs).push(ms);
  assert.equal(t.length, 31);                        // 60 s / 2 s + mốc hiện tại
  assert.equal(t[0], 8 * 3600e3 - 60000);
});

// DOM giả tối thiểu cho danh sách hội thoại.
function dsGia() {
  const ds = { ds: [] };
  Object.defineProperty(ds, 'children', { get: () => ds.ds });
  Object.defineProperty(ds, 'firstElementChild', { get: () => ds.ds[0] ?? null });
  ds.append = (x) => { x.remove = () => { ds.ds = ds.ds.filter((y) => y !== x); }; ds.ds.push(x); };
  return ds;
}
const li = (turn, vai) => ({ className: vai, dataset: { turn: String(turn) } });

test('hội thoại: giữ số dòng mới nhất, xoá khoá Map của dòng bị bỏ, bỏ vạch "Phiên mới" mồ côi ở đầu', () => {
  const ds = dsGia();
  const dong = new Map();
  const them = (turn, vai) => { const x = li(turn, vai); ds.append(x); dong.set(`${turn}:${vai}`, x); };
  for (let t = 1; t <= 3; t++) { them(t, 'user'); them(t, 'assistant'); }
  ds.append({ className: 'vach', dataset: {} });       // phiên máy chủ mới: số lượt đánh lại từ 1
  dong.clear();
  for (let t = 1; t <= 3; t++) { them(t, 'user'); them(t, 'assistant'); }
  assert.equal(catHoiThoai(ds, dong, 12), 0);          // chưa quá trần: không đụng
  assert.equal(catHoiThoai(ds, dong, 6), 6);           // bỏ 6 dòng phiên cũ, rồi bỏ vạch đứng đầu
  assert.equal(ds.children.length, 6);
  assert.notEqual(ds.firstElementChild.className, 'vach');
  assert.equal(dong.size, 6);
  assert.equal(catHoiThoai(ds, dong, 4), 2);
  assert.deepEqual(ds.children.map((x) => `${x.dataset.turn}:${x.className}`), ['2:user', '2:assistant', '3:user', '3:assistant']);
  assert.deepEqual([...dong.keys()], ['2:user', '2:assistant', '3:user', '3:assistant']);
});

// Bảng tiền với $ giả: đếm số dòng vẽ.
function bangGia() {
  const rows = [];
  const tb = { rows, set textContent(_v) { rows.length = 0; },
    insertRow() { const tr = { dataset: {}, insertCell: () => ({ dataset: {} }) }; rows.push(tr); return tr; } };
  const el = { textContent: '' };
  const $ = (id) => (id === 'bt-bang' ? { tBodies: [tb] } : el);
  return { $, rows };
}

test('bảng tiền: 3.000 lượt thì giữ 2.000 dòng mới nhất, chỉ vẽ 300 dòng', () => {
  const { $, rows } = bangGia();
  const b = taoBangTien({ $ });
  for (let t = 1; t <= 3000; t++) b.nhanCost({ credit_to_vnd: 3250, session: t, last: { turn: t, total_vnd: 1, completed: true } });
  const sd = b.soDo();
  assert.equal(sd.soDong, GIOI_HAN.dongTien);
  assert.equal(sd.dongs[0].turn, 3000);
  assert.equal(sd.dongs.at(-1).turn, 1001);
  assert.equal(rows.length, GIOI_HAN.dongTienHienThi);
  assert.equal(b.csv().trim().split('\n').length, GIOI_HAN.dongTien + 2);   // tiêu đề + dòng + chú thích
});
