// T5.86 (brain.md mục 8, websocket.md 4.14): neo tự quan sát = khung trả lời frame_request observe ĐẦU TIÊN khớp bộ ba
// hiện tại (ảnh thực sự đưa vào LLM). Mức đổi đo trên lưới observe_config.grid so với mẫu xám của neo, không dùng
// FRAME_IN.diff_bp và không cộng dồn. Khung chỉ đổi con trỏ thì dưới cổng nên không huỷ quan sát.
import { tiLeDoi, doiTheoO } from './frame-diff.js';

// Mức đổi của ảnh xám `thu` so với ảnh xám `goc` cùng kích thước: {change_bp, tile_max_bp}, số nguyên 0..10000.
export function mucDoiSoVoi(thu, goc, rong, cao, cfg) {
  if (!thu || !goc || thu.length !== goc.length) return { change_bp: 10000, tile_max_bp: 10000 };
  return { change_bp: Math.round(tiLeDoi(thu, goc) * 10000), tile_max_bp: doiTheoO(thu, goc, rong, cao, cfg.grid, cfg.tile_bp_min).maxBp };
}

// Cổng đổi nội dung (L-38/T5.86): change ≥ change_bp_min, hoặc change ≥ small_total_bp_min và ô ≥ tile_bp_min.
export function vuotCong(m, cfg) {
  return m.change_bp >= cfg.change_bp_min || (m.change_bp >= cfg.small_total_bp_min && m.tile_max_bp >= cfg.tile_bp_min);
}

// Ba trường gửi kèm frame_meta / frame_unchanged. Chưa có neo, hoặc neo không thuộc bộ ba hiện tại → cả ba null.
export function metaNeo(neo, boBa, thu, rong, cao, cfg) {
  const rong3 = { candidate_ref: null, candidate_change_bp: null, candidate_tile_max_bp: null };
  if (!neo || neo.source_epoch !== boBa.source_epoch || neo.baseline_id !== boBa.baseline_id || neo.revision !== boBa.revision) return rong3;
  const m = mucDoiSoVoi(thu, neo.thu, rong, cao, cfg);
  return { candidate_ref: { seq: neo.seq, source_epoch: neo.source_epoch, baseline_id: neo.baseline_id, revision: neo.revision },
    candidate_change_bp: m.change_bp, candidate_tile_max_bp: m.tile_max_bp };
}

// Có lập neo ở lần trả lời này không: chỉ khi yêu cầu là observe, bộ ba của yêu cầu khớp bộ ba hiện tại, và chưa có neo.
export function nenLapNeo(neo, yeuCau, boBa) {
  return !neo && !!yeuCau && yeuCau.reason === 'observe' && yeuCau.source_epoch === boBa.source_epoch
    && yeuCau.baseline_id === boBa.baseline_id && yeuCau.revision === boBa.revision;
}
