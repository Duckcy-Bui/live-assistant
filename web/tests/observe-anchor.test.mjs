// T5.86: neo tự quan sát và cổng đổi nội dung (brain.md mục 8).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mucDoiSoVoi, vuotCong, metaNeo, nenLapNeo } from '../observe-anchor.js';

const CFG = { change_bp_min: 800, small_total_bp_min: 100, tile_bp_min: 2500, grid: 4 };
const R = 160, C = 90;
const nen = () => new Uint8Array(R * C).fill(240);
const ve = (a, x0, y0, w, h, v = 0) => { const b = a.slice(); for (let y = y0; y < y0 + h; y++) for (let x = x0; x < x0 + w; x++) b[y * R + x] = v; return b; };
const BB = { source_epoch: 1, baseline_id: 2, revision: 3 };

test('cổng: con trỏ (vài điểm) không vượt; hộp thoại nhỏ trong một ô vượt; đổi lớn vượt', () => {
  const a = nen();
  assert.equal(vuotCong(mucDoiSoVoi(ve(a, 50, 40, 2, 2), a, R, C, CFG), CFG), false);       // con trỏ ~2×2 điểm
  assert.equal(vuotCong(mucDoiSoVoi(ve(a, 0, 0, 30, 20), a, R, C, CFG), CFG), true);        // hộp thoại: 417 bp, ô lớn
  assert.equal(vuotCong(mucDoiSoVoi(ve(a, 0, 0, 160, 10), a, R, C, CFG), CFG), true);       // ≥800 bp
  assert.deepEqual(mucDoiSoVoi(a, a, R, C, CFG), { change_bp: 0, tile_max_bp: 0 });
});

test('metaNeo: chưa có neo hoặc neo thuộc bộ ba khác → cả ba null; có neo → ref + mức đổi so với neo', () => {
  const a = nen();
  assert.deepEqual(metaNeo(null, BB, a, R, C, CFG), { candidate_ref: null, candidate_change_bp: null, candidate_tile_max_bp: null });
  const neo = { seq: 7, thu: a, ...BB };
  assert.deepEqual(metaNeo(neo, { ...BB, revision: 4 }, a, R, C, CFG).candidate_ref, null);
  assert.deepEqual(metaNeo(neo, BB, a, R, C, CFG),
    { candidate_ref: { seq: 7, source_epoch: 1, baseline_id: 2, revision: 3 }, candidate_change_bp: 0, candidate_tile_max_bp: 0 });
  const m = metaNeo(neo, BB, ve(a, 50, 40, 2, 2), R, C, CFG);
  assert.ok(m.candidate_change_bp > 0 && m.candidate_change_bp < 100 && Number.isInteger(m.candidate_tile_max_bp));
});

test('nenLapNeo: chỉ yêu cầu observe khớp bộ ba hiện tại và chưa có neo; user_spoke/lệch bộ ba/đã có neo thì không', () => {
  assert.equal(nenLapNeo(null, { reason: 'observe', ...BB }, BB), true);
  assert.equal(nenLapNeo(null, { reason: 'user_spoke', ...BB }, BB), false);
  assert.equal(nenLapNeo(null, { reason: 'observe', ...BB, baseline_id: 9 }, BB), false);
  assert.equal(nenLapNeo({ seq: 1 }, { reason: 'observe', ...BB }, BB), false);
  assert.equal(nenLapNeo(null, null, BB), false);
});
