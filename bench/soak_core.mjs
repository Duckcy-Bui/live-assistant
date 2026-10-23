// Hàm thuần T5.20: kế hoạch, WAV fixture, đối chiếu bảng tiền. Không spawn/network/GPU.
import { createHash } from 'node:crypto';
import { join } from 'node:path';

export function makePlan(durationS = 3600, ttsMode = 'fake') {
  if (!['fake', 'vieneu'].includes(ttsMode)) throw new Error('Chỉ hỗ trợ fake hoặc vieneu, không TTS shop');
  if (!Number.isFinite(durationS) || durationS < 3600) throw new Error('Soak cần ít nhất3600s');
  return {
    duration_s: durationS, interval_s: 45, sample_s: 10,
    dependencies: ['T4.33', 'T5.15', 'T5.16', 'T5.17', 'T5.18', ...(ttsMode === 'vieneu' ? ['T4.40'] : [])],
    needs_gpu_grant: true, brain: 'fake', tts: ttsMode === 'vieneu' ? 'vieneu_local+shop_guard+piper' : 'fake', whisper: 'real-cached-only',
    paid_api_calls: 0, shop_usage_gets: 0, acceptance: 'UNRUN',
    faults: [
      { at_s: 600, type: 'ws_close', code: 4008, expect: 'resumed-same-session' },
      { at_s: 1200, type: 'background', expect: 'visibility-hidden' },
      { at_s: 1800, type: 'server_restart', expect: 'new-session-auto-with-same-controls' },
      { at_s: 2400, type: 'foreground', expect: 'visibility-visible' },
    ],
  };
}

export function readPcmWav(raw, expectedHash) {
  if (createHash('sha256').update(raw).digest('hex') !== expectedHash) throw new Error('WAV hash sai');
  if (raw.toString('ascii', 0, 4) !== 'RIFF' || raw.toString('ascii', 8, 12) !== 'WAVE') throw new Error('Không phảiWAV');
  let format = null, pcm = null;
  for (let at = 12; at + 8 <= raw.length;) {
    const kind = raw.toString('ascii', at, at + 4), size = raw.readUInt32LE(at + 4), start = at + 8;
    if (start + size > raw.length) throw new Error('WAV bị cắt');
    if (kind === 'fmt ') {
      if (size < 16) throw new Error('WAV fmt thiếu');
      format = [raw.readUInt16LE(start), raw.readUInt16LE(start + 2), raw.readUInt32LE(start + 4), raw.readUInt16LE(start + 14)];
    }
    if (kind === 'data') pcm = raw.subarray(start, start + size);
    at = start + size + size % 2;
  }
  if (JSON.stringify(format) !== '[1,1,16000,16]' || !pcm?.length || pcm.length % 2) throw new Error('CầnPCM16k/mono/s16');
  return pcm;
}

export const turnKey = (row) => `${row.session_id}:${row.turn}`;

// Audio phải được trang ACK end; worker synth thành công chưa chứng minh đã phát.
export function auditAudio(done, restartSession) {
  const rows = [...new Map(done.filter((d) => !d.interrupted).map((d) => [turnKey(d), d])).values()];
  const known = (d) => Number.isInteger(d.sentences_total) && d.sentences_total >= 0 &&
    Number.isInteger(d.sentences_played) && d.sentences_played >= 0;
  const after = rows.filter((d) => d.session_id === restartSession);
  return {
    checked: rows.length,
    unknown: rows.filter((d) => !known(d)).map(turnKey),
    incomplete: rows.filter((d) => known(d) && d.sentences_played !== d.sentences_total).map(turnKey),
    no_sentences: rows.filter((d) => known(d) && d.sentences_total === 0).map(turnKey),
    after_restart_session: restartSession ?? null,
    after_restart_turns: after.length,
    after_restart_proven: typeof restartSession === 'string' && after.length > 0 &&
      after.every((d) => known(d) && d.sentences_total > 0 && d.sentences_played === d.sentences_total),
  };
}

export function audioAuditPass(audit) {
  return !audit.unknown.length && !audit.incomplete.length && !audit.no_sentences.length && audit.after_restart_proven;
}

// T5.60: DOM chỉ vẽ300 dòng; hook giữ2000. History của harness chỉ chứa dòng từng thấy thật qua hook.
export const MONEY_DOM_LIMIT = 300;
export const MONEY_HOOK_LIMIT = 2000;
export function collectMoneyHistory(history, money) {
  for (const row of money?.dongs ?? []) history.set(turnKey(row), row);
}

export function auditMoney(snapshot, done, nowMs, settleGraceMs = 3000, history = []) {
  const dom = snapshot.dom_rows ?? [], hook = snapshot.money?.dongs ?? [];
  const eligible = [...new Map(done.filter((d) => nowMs - d.at_ms >= settleGraceMs).map((d) => [turnKey(d), d])).values()];
  const domKeys = dom.map(turnKey), hookKeys = hook.map(turnKey);
  const domSet = new Set(domKeys), hookSet = new Set(hookKeys), eligibleKeys = new Set(eligible.map(turnKey));
  const rows = new Map(history.map(r => [turnKey(r), r]));
  collectMoneyHistory(rows, snapshot.money); // dữ liệu hook hiện tại thắng snapshot trước
  const all = [...rows.values()], allKeys = new Set(rows.keys());
  const domLimit = snapshot.money_dom_limit ?? MONEY_DOM_LIMIT;
  const hookLimit = snapshot.money_hook_limit ?? MONEY_HOOK_LIMIT;
  const visibleKeys = new Set((hook.length ? hook.slice(0, domLimit) : eligible.slice(-domLimit)).map(turnKey));
  const retainedKeys = new Set([...all].sort((a,b) => ((b.phien ?? 0)-(a.phien ?? 0)) || b.turn-a.turn)
    .slice(0, hookLimit).map(turnKey));
  return {
    expected: eligible.length,
    money_source: 'window.__laTien', historical_rows: all.length,
    dom_scope: 'latest_visible_rows', dom_limit: domLimit, hook_limit: hookLimit,
    expected_dom: eligible.filter(d => visibleKeys.has(turnKey(d))).length,
    missing_dom: eligible.filter((d) => visibleKeys.has(turnKey(d)) && !domSet.has(turnKey(d))).map(turnKey),
    duplicate_hook: hookKeys.filter((k, i) => hookKeys.indexOf(k) !== i),
    missing_hook: eligible.filter((d) => !allKeys.has(turnKey(d))).map(turnKey),
    missing_retained_hook: eligible.filter(d => retainedKeys.has(turnKey(d)) && !hookSet.has(turnKey(d))).map(turnKey),
    duplicate_dom: domKeys.filter((k, i) => domKeys.indexOf(k) !== i),
    still_waiting_money: all.filter((r) => eligibleKeys.has(turnKey(r)) && !r.last).map(turnKey),
    nonzero_fake_cost: all.filter((r) => r.last && ['llm_vnd', 'tts_vnd', 'total_vnd', 'credit_usd']
      .some((k) => typeof r.last[k] === 'number' && r.last[k] !== 0)).map(turnKey),
    missing_fake_cost: all.filter((r) => eligibleKeys.has(turnKey(r)) && r.last &&
      ['llm_vnd', 'tts_vnd', 'total_vnd'].some((k) => typeof r.last[k] !== 'number' || !Number.isFinite(r.last[k]))).map(turnKey),
    unfinished_rows: all.filter((r) => eligibleKeys.has(turnKey(r)) && r.last?.completed === false).map(turnKey),
  };
}

export function auditPass(audit) {
  return ['missing_dom', 'missing_hook', 'duplicate_dom', 'duplicate_hook', 'still_waiting_money', 'nonzero_fake_cost', 'missing_fake_cost', 'unfinished_rows']
    .every((key) => audit[key].length === 0) && !(audit.missing_retained_hook?.length);
}

export function memoryTrend(samples, key, warmupS = 600) {
  const points = samples.filter((s) => s.elapsed_s >= warmupS && Number.isFinite(s[key]));
  if (!points.length) return { status: 'UNMEASURED', count: 0 };
  return { status: 'MEASURED', count: points.length, first: points[0][key], last: points.at(-1)[key],
    min: Math.min(...points.map((p) => p[key])), max: Math.max(...points.map((p) => p[key])),
    delta: points.at(-1)[key] - points[0][key] };
}


export function workerSocketPath(runDir) {
  const path = join(runDir, 'v.sock');
  if (Buffer.byteLength(path, 'utf8') >= 108) throw new Error('Socket VieNeu cần dưới108byte; chọn run-dir ngắn trong dự án');
  return path;
}
