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
  // ui-copy 9.1: tail_only có câu riêng, kèm khoảng giờ thật khi có
  assert.equal(nhanPhamVi({ kind: 'tail_only', message_count: 40 }), 'Bản nháp chỉ dựa trên phần cuối buổi, có thể thiếu việc trước đó.');
  assert.match(nhanPhamVi({ kind: 'tail_only', start_ms: 0, end_ms: 3600000 }), /có thể thiếu việc trước đó\. \(\d\d:\d\d–\d\d:\d\d\)$/);
  assert.equal(nhanPhamVi({ kind: 'manual', message_count: 0 }), 'Ghi tay');
  assert.equal(nhanPhamVi(null), '');
});

test('ui-copy 16: phạm vi lạ không hiện enum', () => {
  assert.equal(nhanPhamVi({ kind: 'loai_moi' }), 'Chưa rõ phạm vi dữ liệu của bản nháp.');
});
