import test from 'node:test';
import assert from 'node:assert/strict';
import { nhanTrangThai, creditCuaDong, chuTts, chuModel, chuToken, taoCsv } from '../cost-table.js';

const L = { turn: 3, llm_model: 'claude-haiku-4-5', models: ['claude-haiku-4-5', 'claude-haiku-4-5'], input_tokens: 2150, output_tokens: null,
  llm_vnd: 38.2, tts_vnd: 4.1, tts_by_engine: { openai: { vnd: 4.1, unknown: false }, piper: { vnd: 0 } }, discarded_vnd: 3,
  total_vnd: 42.3, credit_usd: null, estimated: true, unknown: false, completed: true };

test('nhãn trạng thái theo ui-copy mục 10', () => {
  assert.equal(nhanTrangThai(null), 'Đang cập nhật');
  assert.equal(nhanTrangThai({ ...L, completed: false }), 'Đang cập nhật');
  assert.equal(nhanTrangThai({ ...L, unknown: true }), 'Ước tính — còn khoản chưa xác định');
  assert.equal(nhanTrangThai(L), 'Ước tính');
  assert.equal(nhanTrangThai({ ...L, estimated: false }), 'Đã có số liệu sử dụng — chưa đối soát shop');
});

test('credit: ưu tiên số máy chủ, thiếu thì đ / credit_to_vnd, không hệ số thì null', () => {
  assert.ok(Math.abs(creditCuaDong({ ...L, credit_usd: 0.999 }, 3250) - 42.3 / 3250) < 1e-12);   // không tin tỷ giá trong event
  assert.equal(creditCuaDong({ ...L, credit_usd: 0.013 }, null), null);
  assert.equal(chuTts({ ...L, tts_by_engine: { unknown: { vnd: 8 } } }), 'Chưa rõ giọng: 8đ (chưa xác định)');
  assert.ok(Math.abs(creditCuaDong(L, 3250) - 42.3 / 3250) < 1e-12);
  assert.equal(creditCuaDong(L, null), null);
});

test('chữ cột: TTS theo engine (Piper 0đ), model không trùng, token chưa rõ', () => {
  assert.equal(chuTts(L), 'OpenAI: 4,1đ · Piper: 0đ');
  assert.equal(chuModel(L), 'claude-haiku-4-5');
  assert.equal(chuToken(L), '2.150 / Chưa rõ');
});

test('CSV: số gốc, hệ số, trạng thái; trích dẫn đúng; không có chữ hội thoại', () => {
  const csv = taoCsv([{ turn: 3, last: L }, { turn: 2, last: null }], 3250);
  const dong = csv.trim().split('\n');
  assert.equal(dong.length, 3);
  assert.ok(dong[0].startsWith('luot,model_thuc_te,token_vao'));
  assert.ok(dong[1].startsWith('3,claude-haiku-4-5,2150,,38.2,4.1,openai:4.1;piper:0,3,42.3,'));
  assert.ok(dong[1].endsWith(',3250,true,false,true,Ước tính,'));     // cột cuối: da_gui_chu_giong_shop (trống)
  assert.ok(dong[2].endsWith('Đang cập nhật,'));
});

test('lượt đã mở request TTS shop: ô TTS và CSV có dấu "đã gửi chữ"', () => {
  const l = { ...L, tts_text_sent: true };
  assert.ok(chuTts(l).endsWith(' · Đã gửi chữ sang dịch vụ đọc của shop'));
  assert.ok(!chuTts(L).includes('shop'));
  const csv = taoCsv([{ turn: 13, last: l }], 3250).split('\n');
  assert.ok(csv[0].endsWith(',da_gui_chu_giong_shop') && csv[1].endsWith(',true'));
});

test('ui-copy 16: engine lạ hiện "Chưa rõ giọng", VieNeu chỉ khi engine vieneu_local', () => {
  assert.equal(chuTts({ tts_by_engine: { la_qua: { vnd: 2 } } }), 'Chưa rõ giọng: 2đ (chưa xác định)');
  assert.equal(chuTts({ tts_by_engine: { vieneu_local: { vnd: 0 }, fake: { vnd: 0 } } }), 'VieNeu: 0đ · Nguồn thử: 0đ');
});
