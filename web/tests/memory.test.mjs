import test from 'node:test';
import assert from 'node:assert/strict';
import { demKyTu, nhanPhamVi } from '../memory.js';

test('demKyTu đếm đúng các trường như brain (memory.md mục 2)', () => {
  const c = { title: 'abc', goal: 'de', next: 'f', done: [{ text: 'gh', source: 'user_said' }], pending: ['i'], uncertain: ['jk'] };
  assert.equal(demKyTu(c), 3 + 2 + 1 + 2 + 1 + 2);
  assert.equal(demKyTu({}), 0);
});

test('nhanPhamVi', () => {
  assert.equal(nhanPhamVi({ kind: 'full', turns: 4, missing: null }), 'Toàn bộ buổi · 4 lượt');
  assert.equal(nhanPhamVi({ kind: 'tail_only', missing: 'đầu buổi' }), 'Chỉ đoạn cuối còn trong RAM · thiếu: đầu buổi');
  assert.equal(nhanPhamVi(null), '');
});
