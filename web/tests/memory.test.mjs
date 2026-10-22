import test from 'node:test';
import assert from 'node:assert/strict';
import { demKyTu, nhanPhamVi } from '../memory.js';

test('demKyTu đếm đúng các trường như brain (memory.md mục 2)', () => {
  const c = { title: 'abc', goal: 'de', next_step: 'f', done: [{ text: 'gh', source: 'user_reported' }], pending: ['i'], uncertain: ['jk'] };
  assert.equal(demKyTu(c), 3 + 2 + 1 + 2 + 1 + 2);
  assert.equal(demKyTu({}), 0);
});

test('nhanPhamVi', () => {
  assert.equal(nhanPhamVi({ kind: 'available_session', message_count: 6, interrupted_count: 1, missing_ack_count: 0 }),
    'Phần buổi còn dữ liệu · 6 lời · 1 bị ngắt');
  assert.equal(nhanPhamVi({ kind: 'tail_only', message_count: 40, missing_ack_count: 2 }), 'Chỉ đoạn cuối còn trong RAM · 40 lời · 2 chưa xác nhận đã nghe');
  assert.equal(nhanPhamVi({ kind: 'manual', message_count: 0 }), 'Ghi tay');
  assert.equal(nhanPhamVi(null), '');
});
