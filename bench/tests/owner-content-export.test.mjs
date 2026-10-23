// T5.83→T5.81: dùng HÀM TRANG THẬT, dữ liệu/ACK/turn-log giả; không DOM/clipboard/mạng.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { taoTheG2, KHOA_NHAN } from '../../web/g2-card.js';

const DIR = new URL('../../tests/fixtures/owner-content-page/', import.meta.url);
const MODULE = new URL('../../web/g2-card.js', import.meta.url);
const SID = 's_page_export_fixture';
const RUN = 'g2-page-export-fixture';
const SOURCE_REVISION = '62fbfa0e3532c4971351399ba5e3ab4e7bf9cf78';
const hash = (bytes) => createHash('sha256').update(bytes).digest('hex');

function scenario() {
  const sent = [];
  let serial = 0;
  const page = taoTheG2({ gui: (m) => { sent.push(m); return true; }, coKetNoi: () => true,
    runId: RUN, taoMa: () => `qa-cm-${++serial}` });
  const markers = new Map();
  function mark(turn, value) {
    const request = page.xacNhan(value);
    assert.ok(request);
    const packet = sent.at(-1);
    assert.equal(page.nhanKetQua({ type: 'card_mark_result', request_id: request, ok: true,
      marker_id: `qa-marker-${turn}`, code: null }), true);
    const acceptance = { run_id: RUN, kind: packet.kind, card_id: packet.card_id,
      auxiliary_id: packet.auxiliary_id, card_attempt_id: packet.card_attempt_id,
      marker_id: `qa-marker-${turn}` };
    assert.equal(page.nhanLuot(SID, { type: 'card_turn', turn, acceptance }), true);
    assert.equal(page.arm, null); // một lần, không thừa kế thẻ sang câu sau
    markers.set(turn, acceptance);
  }
  mark(4, 'card:R1-A');
  page.ghiUser(SID, 4, 'Bản chốt trước được sửa.');
  page.ghiUser(SID, 4, 'Lỗi này nói gì?');
  page.ghiTroLy(SID, 4, 'Python đang chạy thiếu fastapi; hãy kiểm tra venv và dependency.');

  mark(5, 'card:R1-B');
  page.ghiUser(SID, 5, 'Tôi nên kiểm tra gì đầu tiên?');
  page.ghiTroLy(SID, 5, 'Đầu tiên bạn cần kiểm tra...'); // assistant_done.text bị nói chen, không viết nốt

  const clear = page.boNhan();
  assert.ok(clear);
  page.nhanKetQua({ type: 'card_mark_result', request_id: clear, ok: true, marker_id: null, code: null });
  page.ghiUser(SID, 6, 'Câu hỏi ngoài thẻ QA_PAGE_UNMARKED_ONLY.');
  page.ghiTroLy(SID, 6, 'Đây là câu trả lời giả chưa gắn thẻ.');

  mark(7, 'aux:cancel');
  page.ghiUser(SID, 7, 'Câu phụ để thử Hủy câu trả lời.');
  page.ghiTroLy(SID, 7, 'Tôi đang trả lời câu phụ...');

  mark(8, 'card:R1-C');
  page.ghiUser(SID, 8, 'Tôi đang chỉ vào nút nào bằng con trỏ đang di chuyển?');
  // Như app.js: ghiTroLy chỉ nhận m.text của assistant_done; undefined không thành dòng assistant.
  page.ghiTroLy(SID, 8, undefined);
  const ban = page.banChep(); // chính hàm dùng bởi nút Chép hội thoại (JSON) của trang
  const turns = [];
  for (const turn of [4, 5, 6, 7, 8]) {
    const acceptance = markers.get(turn) ?? null;
    const interrupted = turn === 5 || turn === 7;
    const common = { v: 1, at_ms: 1700000000000 + turn * 1000, session_id: SID, turn,
      acceptance, turn_timing: {} };
    turns.push({ ...common, type: 'assistant_done', model: 'fake', interrupted,
      reason: interrupted ? (turn === 5 ? 'barge_in' : 'user_cancel') : turn === 8 ? 'provider_error' : null,
      timing: {}, sentences_total: turn === 8 ? 0 : interrupted ? 2 : 1,
      sentences_played: turn === 8 ? 0 : 1, failed_segs: [], deferred: 0 });
    turns.push({ ...common, type: 'cost', cost: { last: { turn, total_vnd: 0, llm_attempts: [] } } });
  }
  return { page, ban, turns };
}

const built = scenario();
const exportBytes = JSON.stringify(built.ban, null, 2); // chính cách serialize của app.js; không thêm newline
const logBytes = built.turns.map((r) => JSON.stringify(r)).join('\n') + '\n';
const provenance = { schema_version: 1, source_revision: SOURCE_REVISION, module_path: 'web/g2-card.js',
  module_sha256: hash(readFileSync(MODULE)), producer: 'taoTheG2().banChep()', session_id: SID, run_id: RUN,
  turns: [4, 5, 6, 7, 8], messages: built.ban.messages.length, browser_executed: false,
  clipboard_executed: false, server_ack_source: 'fixture', turn_log_source: 'fixture', paid_api: 0 };
const provenanceBytes = JSON.stringify(provenance, null, 2) + '\n';
const outputs = new Map([['page-export.json', exportBytes], ['turns.jsonl', logBytes], ['provenance.json', provenanceBytes]]);

// Chỉ sinh lại fixture khi người chạy chủ động đặt cờ. Unit bình thường chỉ so byte/hash, không sửa nguồn.
if (process.env.LA_QA_REFRESH_EXPORT === '1') {
  mkdirSync(DIR, { recursive: true });
  for (const [name, bytes] of outputs) writeFileSync(new URL(name, DIR), bytes);
  writeFileSync(new URL('SHA256SUMS', DIR), [...outputs].map(([name, bytes]) => `${hash(bytes)}  ${name}\n`).join(''));
}

test('hàm trang xuất5lượt/9message,5trường và acceptance6khoá đúng từng turn', () => {
  assert.equal(built.ban.schema_version, 1);
  assert.equal(built.ban.messages.length, 9);
  assert.deepEqual([...new Set(built.ban.messages.map((m) => m.turn))], [4, 5, 6, 7, 8]);
  for (const message of built.ban.messages) {
    assert.deepEqual(Object.keys(message), ['session_id', 'turn', 'role', 'text', 'acceptance']);
    if (message.acceptance) assert.deepEqual(Object.keys(message.acceptance), [...KHOA_NHAN]);
  }
  assert.ok(built.ban.messages.filter((m) => m.turn === 6).every((m) => m.acceptance === null));
  assert.ok(built.ban.messages.filter((m) => m.turn === 7).every((m) => m.acceptance.kind === 'auxiliary'));
});

test('giữ bảnfinal cuối/câu dở; không tự viết nốt hoặc tạo assistant khi done thiếutext', () => {
  assert.equal(built.ban.messages.find((m) => m.turn === 4 && m.role === 'user').text, 'Lỗi này nói gì?');
  assert.equal(built.ban.messages.find((m) => m.turn === 5 && m.role === 'assistant').text, 'Đầu tiên bạn cần kiểm tra...');
  assert.equal(built.ban.messages.filter((m) => m.turn === 8).length, 1);
  assert.equal(built.ban.messages.find((m) => m.turn === 8).role, 'user');
  assert.equal(built.turns.find((m) => m.type === 'assistant_done' && m.turn === 5).interrupted, true);
  assert.ok(!exportBytes.includes('Bản chốt trước được sửa.'));
});

test('history nạp lại5lượt giả vẫn xuất cùng SID/turn/marker và chữ đã chốt', () => {
  const again = taoTheG2({ gui: () => false, runId: RUN });
  again.napLichSu(SID, built.ban.messages);
  assert.deepEqual(again.banChep(), built.ban);
});

test('fixture được sinh bởi hàm trang hiện tại, byte/SHA/provenance khớp', () => {
  for (const [name, bytes] of outputs) assert.equal(readFileSync(new URL(name, DIR), 'utf8'), bytes, name);
  for (const line of readFileSync(new URL('SHA256SUMS', DIR), 'utf8').trim().split('\n')) {
    const [digest, name] = line.split('  ');
    assert.equal(hash(readFileSync(new URL(name, DIR))), digest);
  }
  assert.equal(provenance.module_sha256, '22fbd8a9628551b5d40e98555088040066b1ccedc65e9c83710d63fdcb0bb589');
  assert.equal(fileURLToPath(MODULE).endsWith('/web/g2-card.js'), true);
});
