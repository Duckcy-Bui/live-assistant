import test from 'node:test';
import assert from 'node:assert/strict';
import { nhanTrangThai, creditCuaDong, chuTts, chuModel, chuModelHien, chuToken, taoCsv } from '../cost-table.js';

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
  const csv = taoCsv([{ turn: 3, last: L, session: 's_ab' }, { turn: 2, last: null, session: 's_ab' }], 3250);
  const dong = csv.trim().split('\n');
  assert.equal(dong.length, 4);
  assert.ok(dong[0].startsWith('session_id,turn,model_thuc_te,token_vao'));
  assert.ok(dong[1].startsWith('s_ab,3,claude-haiku-4-5,2150,,38.2,4.1,openai:4.1;piper:0,3,42.3,'));
  assert.ok(dong[1].endsWith(',3250,true,false,true,Ước tính,,,'));   // da_gui_chu_giong_shop, nguon_llm, nguon_du_phong trống
  assert.ok(dong[2].endsWith('Đang cập nhật,,,'));
  // T4.48: dòng chú thích cuối file
  assert.equal(dong[3], '# Mỗi ô trên trang làm tròn riêng; tổng tính từ số chưa làm tròn. Số trong file này là số gốc, chưa làm tròn.');
});

test('T4.48: CSV giữ hệ số quy đổi của từng dòng; gộp hai phiên không trùng định danh', () => {
  const csv = taoCsv([{ turn: 1, last: { ...L, turn: 1 }, session: 's_moi', heSo: 4000 },
    { turn: 1, last: { ...L, turn: 1 }, session: 's_cu', heSo: 3250 }], 9999).trim().split('\n');
  const cot = csv[0].split(',');
  const o = (r, ten) => csv[r].split(',')[cot.indexOf(ten)];
  assert.deepEqual([o(1, 'session_id'), o(1, 'turn'), o(1, 'credit_to_vnd')], ['s_moi', '1', '4000']);
  assert.deepEqual([o(2, 'session_id'), o(2, 'turn'), o(2, 'credit_to_vnd')], ['s_cu', '1', '3250']);
  assert.equal(Number(o(2, 'tong_credit')), 42.3 / 3250);       // không áp hệ số mới cho dòng cũ
  assert.equal(Number(o(1, 'tong_credit')), 42.3 / 4000);
});

test('lượt đã mở request TTS shop: ô TTS và CSV có dấu "đã gửi chữ"', () => {
  const l = { ...L, tts_text_sent: true };
  assert.ok(chuTts(l).endsWith(' · Đã gửi chữ sang dịch vụ đọc của shop'));
  assert.ok(!chuTts(L).includes('shop'));
  const csv = taoCsv([{ turn: 13, last: l }], 3250).split('\n');
  assert.ok(csv[0].endsWith(',da_gui_chu_giong_shop,nguon_llm,nguon_du_phong') && csv[1].endsWith(',true,,'));
});

test('ui-copy 16: engine lạ hiện "Chưa rõ giọng", VieNeu chỉ khi engine vieneu_local', () => {
  assert.equal(chuTts({ tts_by_engine: { la_qua: { vnd: 2 } } }), 'Chưa rõ giọng: 2đ (chưa xác định)');
  assert.equal(chuTts({ tts_by_engine: { vieneu_local: { vnd: 0 }, fake: { vnd: 0 } } }), 'VieNeu: 0đ · Nguồn thử: 0đ');
});

test('T5.57: lượt dùng nguồn LLM dự phòng chỉ khi brain gửi provider_is_fallback=true; CSV có id nguồn và cờ', () => {
  const du = { ...L, provider: 'nguon-b', provider_is_fallback: true, models: ['claude-haiku-4-5', 'model-b'], llm_model: 'model-b' };
  assert.equal(chuModelHien(du), 'model-b, claude-haiku-4-5 · Lượt này dùng nguồn dự phòng');
  assert.equal(chuModelHien({ ...L, provider: 'shopaikey', provider_is_fallback: false }), 'claude-haiku-4-5');
  assert.equal(chuModelHien({ ...L, provider: 'nguon-b' }), 'claude-haiku-4-5');    // thiếu cờ: không tự suy từ id
  const csv = taoCsv([{ turn: 3, last: du, session: 's' }, { turn: 4, last: { ...L, provider: 'shopaikey', provider_is_fallback: false }, session: 's' }], 3250)
    .trim().split('\n');
  assert.ok(csv[1].endsWith(',nguon-b,true') && csv[2].endsWith(',shopaikey,false'));
});
