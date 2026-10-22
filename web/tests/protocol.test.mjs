// Đối chiếu codec JS với bytes do server/app/protocol.py (struct) sinh ra.
import test from 'node:test';
import assert from 'node:assert/strict';
import { encodeAudioIn, encodeFrameIn, decodeTtsOut, REASON } from '../protocol.js';

const hex = (buf) => Buffer.from(buf).toString('hex');

test('AUDIO_IN khớp Python', () => {
  const pcm = new Int16Array(160);
  pcm[0] = -32768; pcm[1] = 32767;
  const py = '010100000700000000b8e7b737167a42' + '0080ff7f' + '00'.repeat(316);
  assert.equal(hex(encodeAudioIn(7, pcm, 1792670400123.5)), py);
});

test('FRAME_IN khớp Python', () => {
  const buf = encodeFrameIn(9, new Uint8Array([0xff, 0xd8, 0xff]), { width: 1280, height: 800, diffBp: 587, reason: REASON.requested, reqId: 57 }, 2.5);
  assert.equal(hex(buf), '02010000090000000000000000000440000520034b02050039000000ffd8ff');
});

test('TTS_OUT từ Python giải mã đúng', () => {
  const b = Buffer.from('8101000003000000000000000000f43f0d0000000100c05dd2042efb', 'hex');
  const t = decodeTtsOut(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength));
  assert.deepEqual({ ...t, pcm: [...t.pcm] }, { seq: 3, tMs: 1.25, turn: 13, seg: 1, rate: 24000, pcm: [1234, -1234] });
});

test('gói không phải TTS_OUT trả null', () => {
  assert.equal(decodeTtsOut(new ArrayBuffer(10)), null);
  assert.equal(decodeTtsOut(encodeAudioIn(0, new Int16Array(160))), null);
});

test('seq quay vòng u32', () => {
  const dv = new DataView(encodeAudioIn(2 ** 32 + 5, new Int16Array(160), 0));
  assert.equal(dv.getUint32(4, true), 5);
});

test('backoff kết nối lại: 0,5 → 1 → 2 → 4 → 8 → 10 s, cộng ≤20%', async () => {
  const { thoiGianChoS } = await import('../ws-client.js');
  assert.deepEqual([0, 1, 2, 3, 4, 5, 9].map((i) => thoiGianChoS(i, 0)), [0.5, 1, 2, 4, 8, 10, 10]);
  assert.equal(thoiGianChoS(0, 1), 0.6);
});

test('đồng bộ đồng hồ kiểu NTP', async () => {
  const { doDongHo } = await import('../ws-client.js');
  // trang chậm hơn máy chủ 5000 ms, mỗi chiều 2 ms, máy chủ xử lý 1 ms
  assert.deepEqual(doDongHo(1000, 6002, 6003, 1005), { offset_ms: 5000, rtt_ms: 4 });
});
