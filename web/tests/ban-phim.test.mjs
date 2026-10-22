// T4.65: sau cú bấm chuột vào nút, Space/Enter lúc đếm ngược phải là "gửi ngay", không bấm lại nút.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { canBoFocus, laPhimGuiNgay } from '../ban-phim.js';

// Phần tử giả: đủ cho `matches`/`closest` với các bộ chọn đơn giản (tên thẻ, [thuộc tính], thẻ[type="x"]).
function pt(tag, attrs = {}, cha = null) {
  const e = { tagName: tag.toUpperCase(), attrs, parentElement: cha };
  e.matches = (sel) => sel.split(',').map((x) => x.trim()).some((x) => {
    const m = x.match(/^([a-z]*)(?:\[([a-z-]+)(?:="([^"]*)")?\])?$/);
    if (!m) return false;
    const [, the, ten, giaTri] = m;
    if (the && the.toUpperCase() !== e.tagName) return false;
    if (ten && !(ten in attrs)) return false;
    return giaTri === undefined || attrs[ten] === giaTri;
  });
  e.closest = (sel) => { for (let x = e; x; x = x.parentElement) if (x.matches(sel)) return x; return null; };
  return e;
}
const body = pt('body');

test('bấm chuột vào nút (cả chữ bên trong nút) → bỏ focus khỏi nút; bấm bằng phím (detail 0) → giữ focus', () => {
  const nut = pt('button', {}, body);
  const chuTrongNut = pt('span', {}, nut);
  assert.equal(canBoFocus(nut, 1), nut);
  assert.equal(canBoFocus(chuTrongNut, 1), nut);
  assert.equal(canBoFocus(nut, 0), null);                       // Enter/Space trên nút: người dùng bàn phím giữ chỗ
});

test('summary, ô tích (cả khi bấm vào nhãn) cũng bỏ focus; ô chọn và ô nhập thì giữ', () => {
  const sum = pt('summary', {}, body);
  const tich = pt('input', { type: 'checkbox' }, body);
  const nhan = pt('label', {}, body);
  nhan.control = tich;
  const chuNhan = pt('span', {}, nhan);
  assert.equal(canBoFocus(sum, 1), sum);
  assert.equal(canBoFocus(tich, 1), tich);
  assert.equal(canBoFocus(chuNhan, 1), tich);
  assert.equal(canBoFocus(pt('select', {}, body), 1), null);
  assert.equal(canBoFocus(pt('input', { type: 'text' }, body), 1), null);
  assert.equal(canBoFocus(body, 1), null);
});

test('Enter/Space là "gửi ngay" khi focus ở nền trang, không khi focus còn ở nút/ô; phím lặp hoặc phím khác thì không', () => {
  assert.equal(laPhimGuiNgay({ key: ' ', repeat: false, target: body }), true);
  assert.equal(laPhimGuiNgay({ key: 'Enter', repeat: false, target: body }), true);
  for (const target of [pt('button', {}, body), pt('input', { type: 'text' }, body), pt('select', {}, body), pt('summary', {}, body),
    pt('pre', { tabindex: '0' }, body)]) {
    assert.equal(laPhimGuiNgay({ key: ' ', repeat: false, target }), false, target.tagName);
  }
  assert.equal(laPhimGuiNgay({ key: ' ', repeat: true, target: body }), false);
  assert.equal(laPhimGuiNgay({ key: 'a', repeat: false, target: body }), false);
});

test('chuỗi thao tác T4.64 mục 3: bấm chuột "Tạm dừng nhìn" rồi nhấn Space → nút mất focus, Space thành gửi ngay', () => {
  let focus = body;
  const nut = pt('button', { id: 'btn-tam-nhin' }, body);
  nut.blur = () => { focus = body; };
  focus = nut;                                                  // Firefox Linux: cú bấm chuột để focus ở nút
  canBoFocus(nut, 1)?.blur();                                   // bộ nghe click của trang
  assert.equal(focus, body);
  assert.equal(laPhimGuiNgay({ key: ' ', repeat: false, target: focus }), true);
});
