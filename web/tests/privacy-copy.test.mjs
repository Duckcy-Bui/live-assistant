// T5.74: câu riêng tư về giọng đọc theo tts_mode (ui-copy mục 1, la-po 4259793).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cauGiongRiengTu } from '../privacy-copy.js';

const ghep = (g) => g.truoc + (g.ten ?? '') + g.sau;

test('chuỗi có dịch vụ shop: điền ShopAIKey ({model}) vào câu dự phòng', () => {
  assert.equal(ghep(cauGiongRiengTu({ tts: 'ShopAIKey (gpt-4o-mini-tts)', tts_mode: 'shop' })),
    'Khi dùng giọng trong máy, chữ câu trả lời không gửi ra ngoài để tạo giọng. Khi cần dịch vụ đọc dự phòng của shop, chữ câu trả lời được gửi tới ShopAIKey (gpt-4o-mini-tts).');
});

test('chuỗi chỉ trong máy: thay cả đoạn, không có câu shop', () => {
  const g = cauGiongRiengTu({ tts: 'trong máy', tts_mode: 'local' });
  assert.equal(ghep(g), 'Giọng đọc chỉ chạy trong máy; chữ câu trả lời không gửi ra ngoài để tạo giọng.');
  assert.equal(g.ten, null);
});

test('chế độ giả: câu riêng, không ghép sau "được gửi tới"', () => {
  assert.equal(ghep(cauGiongRiengTu({ tts: 'không gửi ra ngoài (chế độ giả)', tts_mode: 'fake' })), 'Không gửi ra ngoài (chế độ giả).');
});

test('máy chủ cũ hoặc chuỗi chưa rõ (tts_mode null): giữ câu cũ, không tự coi là giả hay trong máy', () => {
  assert.match(ghep(cauGiongRiengTu({ tts: 'ShopAIKey (gpt-4o-mini-tts)' })), /được gửi tới ShopAIKey \(gpt-4o-mini-tts\)\.$/);
  assert.match(ghep(cauGiongRiengTu(null)), /được gửi tới dịch vụ đọc\.$/);
});

test('R08 (la-po 7155a49): chưa rõ tts_mode thì nói "giọng trong máy", không nêu VieNeu, không suy local/fake', () => {
  const g = cauGiongRiengTu({ tts: 'ShopAIKey (gpt-4o-mini-tts)' });
  assert.ok(g.truoc.startsWith('Khi dùng giọng trong máy, chữ câu trả lời không gửi ra ngoài để tạo giọng.'));
  assert.doesNotMatch(g.truoc, /VieNeu/);
  assert.match(g.truoc, /Khi cần dịch vụ đọc dự phòng của shop/, 'giữ lời có điều kiện');
  assert.equal(cauGiongRiengTu(undefined).ten, 'dịch vụ đọc');
});
