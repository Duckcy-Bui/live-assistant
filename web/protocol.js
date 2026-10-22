// Mã hoá / giải mã frame binary theo docs/contracts/websocket.md (proto 1). Little-endian.
export const PROTO = 1;
export const KIND = { AUDIO_IN: 0x01, FRAME_IN: 0x02, TTS_OUT: 0x81 };
export const HEADER_BYTES = 16;   // <BBHId: kind, ver, flags, seq, t_ms
const FRAME_SUB = 12;             // <HHHBBI: width, height, diff_bp, reason, 0, req_id
const TTS_SUB = 8;                // <IHH: turn, seg, rate

// Lý do gửi khung (websocket.md mục 3.3)
export const REASON = { first: 1, changedStable: 2, changedTimeout: 3, button: 4, requested: 5, reconnect: 6, visionResumed: 7 };

// Mã đóng kết nối mà trang không tự thử lại (websocket.md mục 5)
export const NO_RETRY_CODES = new Set([4000, 4001, 4003]);

function header(dv, kind, seq, tMs) {
  dv.setUint8(0, kind);
  dv.setUint8(1, 1);
  dv.setUint16(2, 0, true);
  dv.setUint32(4, seq >>> 0, true);
  dv.setFloat64(8, tMs, true);
}

// pcm: Int16Array (s16 mono 16 kHz)
export function encodeAudioIn(seq, pcm, tMs = Date.now()) {
  const buf = new ArrayBuffer(HEADER_BYTES + pcm.byteLength);
  header(new DataView(buf), KIND.AUDIO_IN, seq, tMs);
  new Uint8Array(buf, HEADER_BYTES).set(new Uint8Array(pcm.buffer, pcm.byteOffset, pcm.byteLength));
  return buf;
}

// jpeg: ArrayBuffer | Uint8Array
export function encodeFrameIn(seq, jpeg, { width, height, diffBp = 0, reason, reqId = 0 }, tMs = Date.now()) {
  const bytes = jpeg instanceof Uint8Array ? jpeg : new Uint8Array(jpeg);
  const buf = new ArrayBuffer(HEADER_BYTES + FRAME_SUB + bytes.byteLength);
  const dv = new DataView(buf);
  header(dv, KIND.FRAME_IN, seq, tMs);
  dv.setUint16(16, width, true);
  dv.setUint16(18, height, true);
  dv.setUint16(20, Math.max(0, Math.min(10000, Math.round(diffBp))), true);
  dv.setUint8(22, reason);
  dv.setUint8(23, 0);
  dv.setUint32(24, reqId >>> 0, true);
  new Uint8Array(buf, HEADER_BYTES + FRAME_SUB).set(bytes);
  return buf;
}

// Trả null nếu không phải TTS_OUT hợp lệ.
export function decodeTtsOut(buf) {
  if (buf.byteLength < HEADER_BYTES + TTS_SUB) return null;
  const dv = new DataView(buf);
  if (dv.getUint8(0) !== KIND.TTS_OUT || dv.getUint8(1) !== 1) return null;
  const n = (buf.byteLength - HEADER_BYTES - TTS_SUB) >> 1;
  return {
    seq: dv.getUint32(4, true),
    tMs: dv.getFloat64(8, true),
    turn: dv.getUint32(16, true),
    seg: dv.getUint16(20, true),
    rate: dv.getUint16(22, true),
    pcm: new Int16Array(buf.slice(HEADER_BYTES + TTS_SUB, HEADER_BYTES + TTS_SUB + n * 2)),
  };
}
