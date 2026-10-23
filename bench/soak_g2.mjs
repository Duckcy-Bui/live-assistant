// T5.20 chuẩn bị: --plan không mở Firefox/server/GPU. --execute chỉ sau GO GPU của lead.
import { spawn, execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync, mkdirSync, existsSync, openSync, closeSync, realpathSync, readdirSync, mkdtempSync, rmSync, chmodSync } from 'node:fs';
import { createServer } from 'node:net';
import { homedir } from 'node:os';
import { dirname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { makePlan, readPcmWav, auditMoney, auditPass, auditAudio, audioAuditPass, memoryTrend, workerSocketPath,
  collectMoneyHistory, MONEY_DOM_LIMIT, MONEY_HOOK_LIMIT } from './soak_core.mjs';

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const PROJECT = dirname(ROOT).endsWith('/.worktrees') ? resolve(ROOT, '../..') : ROOT;
const PY = join(PROJECT, '.venv/bin/python');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const shellQuote = (s) => "'" + s.replaceAll("'", "'\\''") + "'";
async function bounded(promise, ms, name) {
  let timer;
  try { return await Promise.race([promise, new Promise((_, bad) => { timer = setTimeout(() => bad(new Error(name)), ms); })]); }
  finally { clearTimeout(timer); }
}

export function parseArgs(args) {
  const o = { execute: false, duration: 3600, port: 8770, ttsMode: 'fake' };
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === '--execute') o.execute = true;
    else if (a === '--plan') o.execute = false;
    else if (['--duration-s', '--port', '--run-dir', '--server-revision', '--gpu-grant', '--tts-mode'].includes(a)) {
      if (!args[i + 1]) throw new Error(`Thiếu giá trị ${a}`);
      o[{ '--duration-s': 'duration', '--port': 'port', '--run-dir': 'runDir',
        '--server-revision': 'revision', '--gpu-grant': 'grant', '--tts-mode': 'ttsMode' }[a]] = ['--duration-s', '--port'].includes(a) ? Number(args[++i]) : args[++i];
    } else throw new Error(`Không hiểu tham số ${a}`);
  }
  makePlan(o.duration, o.ttsMode);
  if (!Number.isInteger(o.port) || o.port < 1024 || o.port > 65535) throw new Error('Cổng không hợp lệ');
  if (o.execute && (!o.runDir || !o.revision || !o.grant)) throw new Error('Execute cần run-dir/server-revision/gpu-grant mới');
  return o;
}

export function dependenciesReady(tasks, ttsMode = 'fake') {
  return makePlan(3600, ttsMode).dependencies.every((id) => {
    const row = tasks.split('\n').find((line) => line.startsWith(`| ${id} |`));
    return row && /\bdone\b/i.test(row.split('|').at(-2));
  });
}

function gpuProcesses() {
  return execFileSync('nvidia-smi', ['--query-compute-apps=pid,used_memory', '--format=csv,noheader,nounits'],
    { encoding: 'utf8', timeout: 3000 }).trim().split('\n').filter(Boolean).map((line) => {
    const [pid, mib] = line.split(',').map(Number); return { pid, mib };
  });
}

function processTree(pid) {
  try {
    const children = readdirSync(`/proc/${pid}/task`).flatMap((tid) => {
      try { return readFileSync(`/proc/${pid}/task/${tid}/children`, 'utf8').trim().split(/\s+/).filter(Boolean).map(Number); }
      catch { return []; }
    });
    return [pid, ...[...new Set(children)].flatMap(processTree)];
  } catch { return []; }
}

function rssTree(pid) {
  return processTree(pid).reduce((sum, p) => {
    try { return sum + Number(readFileSync(`/proc/${p}/status`, 'utf8').match(/^VmRSS:\s+(\d+)/m)?.[1] ?? 0) / 1024; }
    catch { return sum; }
  }, 0);
}

async function freePort(port) {
  await new Promise((ok, bad) => {
    const probe = createServer(); probe.once('error', bad);
    probe.listen(port, '127.0.0.1', () => probe.close(ok));
  });
}

// Chạy trước app.js: thu metadata WS, không giữ transcript/PCM, và tiêm WAV vào nguồn giả của trang.
export function preload() {
  const qa = window.__qaSoak = { done: [], welcomes: [], costs: 0, sockets: [], sink: null, played: 0 };
  const NativeSocket = window.WebSocket;
  window.WebSocket = class extends NativeSocket {
    constructor(...args) {
      super(...args); qa.sockets.push(this); let sid = null;
      this.addEventListener('message', (event) => {
        if (typeof event.data !== 'string') return;
        let m; try { m = JSON.parse(event.data); } catch { return; }
        if (m.type === 'welcome') { sid = m.session_id; qa.welcomes.push({ at_ms: Date.now(), session_id: sid, resumed: m.resumed }); }
        if (m.type === 'assistant_done') qa.done.push({ at_ms: Date.now(), session_id: sid, turn: m.turn,
          visibility: document.visibilityState, interrupted: !!m.interrupted,
          sentences_total: m.sentences_total ?? null, sentences_played: m.sentences_played ?? null,
          failed_segs: m.failed_segs ?? null, unplayed_segs: m.unplayed_segs ?? null });
        if (m.type === 'cost') qa.costs++;
      });
    }
  };
  const NativeDestination = window.MediaStreamAudioDestinationNode;
  window.MediaStreamAudioDestinationNode = class extends NativeDestination {
    constructor(ctx, opts) { super(ctx, opts); qa.sink = { ctx, node: this }; }
  };
  qa.play = async (base64) => {
    if (!qa.sink) throw new Error('Chưa có nguồn micro giả');
    const raw = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
    const values = new DataView(raw.buffer);
    const { ctx, node } = qa.sink;
    const buffer = ctx.createBuffer(1, raw.length / 2, 16000), floats = buffer.getChannelData(0);
    for (let i = 0; i < floats.length; i++) floats[i] = values.getInt16(i * 2, true) / 32768;
    const source = ctx.createBufferSource(); source.buffer = buffer; source.connect(node);
    await ctx.resume(); source.start(); qa.played++;
    return { started_ms: Date.now(), audio_s: buffer.duration };
  };
  qa.cutWs = () => { const ws = qa.sockets.at(-1); if (ws?.readyState === 1) { ws.close(4008, 'qa-soak-fault'); return true; } return false; };
}

export async function execute(options) {
  if (!existsSync(PY)) throw new Error('Thiếu venv Python của dự án');
  if (!dependenciesReady(readFileSync(join(PROJECT, 'TASKS.md'), 'utf8'), options.ttsMode)) throw new Error('Chưa đủ bản gộp dependency của biến thể soak');
  execFileSync('git', ['diff', '--quiet', options.revision, 'HEAD', '--', 'server', 'web', 'config', 'bin'], { cwd: ROOT });
  execFileSync('git', ['diff', '--quiet', 'HEAD', '--', 'server', 'web', 'bench/soak_server.py', 'bench/soak_g2.mjs', 'bench/soak_core.mjs', 'bench/soak_worker.py'], { cwd: ROOT });
  const runDir = resolve(options.runDir);
  if (options.ttsMode === 'vieneu') workerSocketPath(runDir);
  if (!runDir.startsWith(ROOT + sep) || existsSync(runDir)) throw new Error('run-dir cần đường dẫn mới trong project/worktree hiện tại');
  if (!realpathSync(dirname(runDir)).startsWith(realpathSync(ROOT) + sep)) throw new Error('run-dir không được đi qua symlink ra ngoài dự án');
  if (gpuProcesses().length) throw new Error('GPU đang có tiến trình; không giành slot');
  await freePort(options.port);
  const manifest = JSON.parse(readFileSync(join(ROOT, 'tests/fixtures/tts/g2-questions/manifest.json')));
  const cases = JSON.parse(readFileSync(join(ROOT, 'tests/fixtures/g2/cases.json'))).guidance;
  const audio = cases.map(({ id, question }) => {
    const item = manifest.items.find((x) => x.id === id);
    if (!item || item.voice !== 'coral' || item.source !== id || item.file !== `${id}.wav` || item.text !== question || item.model !== 'gpt-4o-mini-tts') throw new Error(`Thiếu audio ${id}`);
    return { id, pcm: readPcmWav(readFileSync(join(ROOT, 'tests/fixtures/tts/g2-questions', item.file)), item.sha256) };
  });
  mkdirSync(runDir, { mode: 0o700 }); mkdirSync(join(runDir, 'tmp'), { mode: 0o700 });
  process.env.TMPDIR = join(runDir, 'tmp'); // Chỉ server dùng tmp trong dự án; profile Firefox tách bên dưới.
  const profileBase = mkdtempSync(join(homedir(), '.mozilla', 'la-qa-soak-'));
  chmodSync(profileBase, 0o700); // Ngoại lệ được lead23:47 cho phép rõ ràng (AppArmor Firefox).
  const wrapper = join(runDir, 'firefox-wrapper');
  writeFileSync(wrapper, `#!/bin/bash\nprintf '%s\\n' "$$" > ${shellQuote(join(runDir, 'firefox.pid'))}\nunset TMPDIR\nexec 2> >(tee ${shellQuote(join(runDir, 'firefox.stderr.log'))} >&2)\nexec /usr/bin/firefox "$@"\n`, { mode: 0o700 });
  const { moFirefox } = await import('../web/tests/firefox-bidi.mjs');
  const plan = makePlan(options.duration, options.ttsMode);
  const report = { schema_version: 1, plan, server_revision: options.revision, gpu_grant: options.grant,
    harness_revision: execFileSync('git', ['rev-parse', 'HEAD'], { cwd: ROOT, encoding: 'utf8' }).trim(), firefox_profile_base: profileBase,
    status: 'RUNNING', started_at: new Date().toISOString(), samples: [], actions: [], utterances: [], violations: [],
    paid_api_calls: 0, shop_usage_gets: 0, actual_soak: true, server_generations: [] };
  let server = null, ff = null, browserPid = null, backgroundTab = null, generationAt = 0;
  let started = null;
  const moneyHistory = new Map();
  const checkpoint = () => {
    report.money_history = [...moneyHistory.values()]; // một bản lịch sử chung, không nhân vào từng sample
    writeFileSync(join(runDir, 'report.json'), JSON.stringify(report, null, 2) + '\n');
  };
  checkpoint();
  async function waitGpuClear() {
    const deadline = performance.now() + 10000;
    while (gpuProcesses().length && performance.now() < deadline) await sleep(1000);
  }
  async function stopServer() {
    if (!server) return;
    if (server.exitCode !== null || server.signalCode !== null) { server = null; await waitGpuClear(); return; }
    const child = server; child.kill('SIGTERM');
    await bounded(new Promise((ok) => child.once('exit', ok)), 30000, 'Server QA chưa exit sau SIGTERM');
    server = null;
    await waitGpuClear();
  }
  async function startServer() {
    if (server) throw new Error('Không mở Whisper thứ hai');
    if (gpuProcesses().length) throw new Error('GPU chưa trống khi restart');
    await freePort(options.port);
    const log = openSync(join(runDir, `server-${report.server_generations.length}.log`), 'ax');
    server = spawn(PY, ['-m', 'bench.soak_server', '--execute', '--port', String(options.port), '--tts-mode', options.ttsMode, '--run-dir', runDir], {
      cwd: ROOT, env: { ...process.env, HF_HUB_OFFLINE: '1', TRANSFORMERS_OFFLINE: '1' }, stdio: ['ignore', log, log] });
    closeSync(log);
    let launchError = null; server.once('error', (error) => { launchError = error; });
    report.server_generations.push({ pid: server.pid, started_at: new Date().toISOString() }); generationAt = performance.now();
    const deadline = performance.now() + (options.ttsMode === 'vieneu' ? 420000 : 180000);
    while (performance.now() < deadline) {
      if (launchError) throw new Error(`Server QA không mở được: ${launchError.code}`);
      if (server.exitCode !== null || server.signalCode !== null) throw new Error('Server QA exit trước ready');
      try { const response = await fetch(`http://127.0.0.1:${options.port}/ready`, { signal: AbortSignal.timeout(3000) }); if (response.ok && (await response.json()).ready) {
        if (options.ttsMode === 'vieneu') { const h = await (await fetch(`http://127.0.0.1:${options.port}/health`, { signal: AbortSignal.timeout(3000) })).json(); if (h.vieneu?.state !== 'ready') throw new Error('VieNeu chưa ready'); }
        return; } } catch { /* localhost chưa sẵn */ }
      await sleep(1000);
    }
    throw new Error('Model không ready trong hạn startup');
  }
  const jsonEval = async (expression) => JSON.parse(await bounded(ff.chay(`(async()=>JSON.stringify(await (${expression})))()`), 10000, 'BiDi evaluate timeout'));
  const pageSnapshot = async () => {
    const page = await jsonEval(`({now_ms:Date.now(),visibility:document.visibilityState,
    metrics:window.__laSoDo(),money:window.__laTien(),
    money_dom_limit:${MONEY_DOM_LIMIT},money_hook_limit:${MONEY_HOOK_LIMIT},
    done:window.__qaSoak.done,welcomes:window.__qaSoak.welcomes,
    dom_rows:[...document.querySelectorAll('#bt-bang tr[data-session][data-turn]')].map(r=>({session_id:r.dataset.session,turn:Number(r.dataset.turn),state:r.dataset.trangThai})),
    lights:{connection:document.querySelector('#den-ket-noi').textContent,session:document.querySelector('#den-phien').textContent,inhibit:document.querySelector('#giu-thuc').textContent}})`);
    collectMoneyHistory(moneyHistory, page.money);
    return page;
  };
  async function waitPage(predicate, label, seconds = 45) {
    const deadline = performance.now() + seconds * 1000;
    while (performance.now() < deadline) {
      const page = await pageSnapshot();
      if (predicate(page)) return page;
      await sleep(1000);
    }
    throw new Error(label);
  }
  try {
    await startServer();
    process.env.TMPDIR = profileBase; // helper tạo profile trong cây được AppArmor cho phép.
    try { ff = await bounded(moFirefox(wrapper), 45000, 'Firefox boot timeout'); }
    finally { process.env.TMPDIR = join(runDir, 'tmp'); }
    browserPid = Number(readFileSync(join(runDir, 'firefox.pid'), 'utf8'));
    if (!ff.lenh || !ff.taoTab || !ff.kichHoat) throw new Error('Thiếu Firefox BiDi interface đã gộp');
    await bounded(ff.lenh('script.addPreloadScript', { functionDeclaration: preload.toString(), contexts: [ff.ctx] }), 10000, 'Preload timeout');
    await bounded(ff.mo(`http://127.0.0.1:${options.port}/?nguon=gia&tu_chay=1&tat_loa=1&mic_chu_ky=0`), 30000, 'Navigate timeout');
    await bounded(ff.chay('window.__laSanSang.then(()=>true)'), 30000, 'Trang chưa sẵn sàng');
    if (!await ff.chay('Boolean(window.__laTien && window.__qaSoak.sink)')) throw new Error('Thiếu money hook hoặc nguồn micro fixture');
    started = performance.now(); report.started_at = new Date().toISOString(); // đủ60phút từ lúc trang đã bật.
    let nextAudio = 30, nextSample = 0, action = 0, index = 0;
    while ((performance.now() - started) / 1000 < options.duration) {
      let elapsed = (performance.now() - started) / 1000;
      if (action < plan.faults.length && elapsed >= plan.faults[action].at_s) {
        const fault = plan.faults[action++], before = await pageSnapshot();
        if (fault.type === 'ws_close') await ff.chay('window.__qaSoak.cutWs()');
        if (fault.type === 'background') { backgroundTab = await ff.taoTab(); await ff.kichHoat(backgroundTab); }
        if (fault.type === 'foreground') await ff.kichHoat(ff.ctx);
        if (fault.type === 'server_restart') { await stopServer(); await startServer(); }
        const after = await waitPage((page) => {
          if (fault.type === 'background') return page.visibility === 'hidden';
          if (fault.type === 'foreground') return page.visibility === 'visible';
          const welcome = page.welcomes.at(-1);
          return page.metrics.ketNoi.sanSang && page.metrics.mayChuPhien === 'active' &&
            page.metrics.micro.dangMo && page.metrics.manHinh.dangChiaSe && page.welcomes.length > before.welcomes.length &&
            (fault.type === 'ws_close' ? welcome.resumed && welcome.session_id === before.money.session_id :
              !welcome.resumed && welcome.session_id !== before.money.session_id);
        }, `Không khôi phục đúng sau ${fault.type}`);
        report.actions.push({ ...fault, actual_elapsed_s: elapsed, before_visibility: before.visibility,
          after_visibility: after.visibility, before_session: before.money.session_id, after_session: after.money.session_id });
        if (fault.type === 'background' && after.visibility !== 'hidden') throw new Error('Tab chưa thực sự vào nền');
        if (fault.type === 'foreground' && after.visibility !== 'visible') throw new Error('Tab chưa thực sự trở lại');
        elapsed = (performance.now() - started) / 1000;
      }
      if (elapsed >= nextSample) {
        nextSample = elapsed + plan.sample_s;
        const page = await pageSnapshot(), gpu = gpuProcesses();
        const serverMetrics = await (await fetch(`http://127.0.0.1:${options.port}/soak-metrics`, { signal: AbortSignal.timeout(5000) })).json();
        const ownedPids = new Set(processTree(server.pid));
        const moneyAudit = auditMoney(page, page.done, page.now_ms, 3000, [...moneyHistory.values()]);
        const sample = { elapsed_s: elapsed, generation: report.server_generations.length, generation_age_s: (performance.now() - generationAt) / 1000,
          server_rss_mib: rssTree(server.pid), browser_rss_mib: rssTree(browserPid),
          vram_mib: gpu.filter((p) => ownedPids.has(p.pid)).reduce((n, p) => n + p.mib, 0),
          whisper_vram_mib: gpu.find((p) => p.pid === server.pid)?.mib ?? 0,
          worker_vram_mib: gpu.find((p) => p.pid === serverMetrics.worker?.pid)?.mib ?? 0,
          serverMetrics, page, moneyAudit };
        report.samples.push(sample);
        if (gpu.some((p) => !ownedPids.has(p.pid))) throw new Error('Có tiến trình GPU ngoài slot QA');
        if (options.ttsMode === 'vieneu' && serverMetrics.worker?.state !== 'ready') report.violations.push({ elapsed_s: elapsed, type: 'worker_not_ready', state: serverMetrics.worker?.state });
        if (serverMetrics.worker_probe_error || (serverMetrics.worker_detail && serverMetrics.worker_detail.pid !== serverMetrics.worker?.pid)) report.violations.push({ elapsed_s: elapsed, type: 'worker_health_probe', error: serverMetrics.worker_probe_error, pid: serverMetrics.worker_detail?.pid });
        if (serverMetrics.tts.nonzero_cost || serverMetrics.tts.errors) report.violations.push({ elapsed_s: elapsed, type: 'tts_cost_or_error', tts: serverMetrics.tts });
        if (page.metrics.phien !== 'active') throw new Error('Trang tự dừng phiên');
        if (!auditPass(moneyAudit)) report.violations.push({ elapsed_s: elapsed, type: 'money', ...moneyAudit });
        console.log(JSON.stringify({ elapsed_s: Math.round(elapsed), samples: report.samples.length, done: page.done.length,
          visibility: page.visibility, server_rss_mib: sample.server_rss_mib, vram_mib: sample.vram_mib, money_ok: auditPass(moneyAudit) }));
        checkpoint();
      }
      if (elapsed >= nextAudio) {
        nextAudio = elapsed + plan.interval_s;
        const metrics = await jsonEval('window.__laSoDo()');
        if (metrics.ketNoi.sanSang) {
          const fixture = audio[index++ % audio.length];
          const played = await jsonEval(`window.__qaSoak.play(${JSON.stringify(fixture.pcm.toString('base64'))})`);
          report.utterances.push({ id: fixture.id, elapsed_s: elapsed, ...played });
        } else report.utterances.push({ elapsed_s: elapsed, skipped: 'recovering_connection' });
      }
      await sleep(1000);
    }
    await sleep(3500); // cho cost sau assistant_done kịp hiển thị; không gọi API.
    report.final_server_metrics = await (await fetch(`http://127.0.0.1:${options.port}/soak-metrics`, { signal: AbortSignal.timeout(5000) })).json();
    report.final_page = await pageSnapshot(); report.final_money_audit = auditMoney(report.final_page,
      report.final_page.done, report.final_page.now_ms, 3000, [...moneyHistory.values()]);
    report.completed_turns = report.final_page.done.length;
    report.audio_summary = {
      total_known: report.final_page.done.reduce((n, d) => n + (d.sentences_total ?? 0), 0),
      played_known: report.final_page.done.reduce((n, d) => n + (d.sentences_played ?? 0), 0),
      unknown_counts: report.final_page.done.filter((d) => d.sentences_total === null || d.sentences_played === null).length,
      interrupted_turns: report.final_page.done.filter((d) => d.interrupted).length,
    };
    const restarted = report.actions.find((a) => a.type === 'server_restart');
    report.final_audio_audit = auditAudio(report.final_page.done, restarted?.after_session);
    if (!audioAuditPass(report.final_audio_audit)) report.violations.push({ type: 'audio_delivery', ...report.final_audio_audit });
    if (report.final_server_metrics.tts.nonzero_cost || report.final_server_metrics.tts.errors) report.violations.push({ type: 'final_tts_cost_or_error', tts: report.final_server_metrics.tts });
    report.tts_generations = report.server_generations.map((_, i) => ({ generation: i + 1,
      metrics: i + 1 === report.server_generations.length ? report.final_server_metrics :
        report.samples.filter((s) => s.generation === i + 1).at(-1)?.serverMetrics ?? null }));
    const injected = report.utterances.filter((u) => !u.skipped).length;
    if (report.completed_turns < Math.max(60, Math.floor(injected * 0.75))) report.violations.push({ type: 'too_few_completed_turns', injected, completed: report.completed_turns });
    if (options.ttsMode === 'vieneu' && !report.tts_generations.some((g) => g.metrics?.tts.engines.vieneu_local > 0)) report.violations.push({ type: 'no_vieneu_audio_proven' });
    report.background_done = report.final_page.done.filter((d) => d.visibility === 'hidden').length;
    if (report.background_done < 10) report.violations.push({ type: 'background_sample_too_small', count: report.background_done });
    report.status = auditPass(report.final_money_audit) && !report.violations.length ? 'COMPLETED_REVIEW_REQUIRED' : 'FAILED';
  } catch (error) { report.status = 'FAILED'; report.error = String(error.message); }
  finally {
    if (ff) {
      try { await bounded(ff.chay("document.querySelector('#btn-dung-phien').click();true"), 5000, 'Không bấm được dừng phiên'); } catch { /* trang mất */ }
      try { await bounded(ff.dong(), 10000, 'Firefox chưa đóng'); } catch (error) { report.browser_cleanup_error = error.message; }
    }
    // Helper có thể lỗi trước khi trả handle. Chỉ dừng PID wrapper của run này,
    // xác nhận cmdline vẫn chứa profile của run để tránh đụng PID tái sử dụng.
    if (existsSync(join(runDir, 'firefox.pid'))) {
      const pid = Number(readFileSync(join(runDir, 'firefox.pid'), 'utf8'));
      const owned = () => { try { return readFileSync(`/proc/${pid}/cmdline`, 'utf8').includes(profileBase); } catch { return false; } };
      if (owned()) {
        try { process.kill(pid, 'SIGTERM'); } catch { /* đã exit */ }
        const deadline = performance.now() + 10000;
        while (owned() && performance.now() < deadline) await sleep(100);
        if (owned()) report.browser_cleanup_error = 'Firefox thuộc run chưa exit';
      }
    }
    if (!report.browser_cleanup_error) { rmSync(profileBase, { recursive: true, force: true }); report.firefox_profile_removed = !existsSync(profileBase); }
    try { await stopServer(); } catch (error) { report.cleanup_error = error.message; }
    try { await freePort(options.port); report.port_free_after = true; } catch { report.port_free_after = false; }
    report.browser_log = ff?.loiTrang ?? [];
    report.elapsed_s = started === null ? null : (performance.now() - started) / 1000;
    report.stopped_at = new Date().toISOString();
    try { report.gpu_after = gpuProcesses(); } catch (error) { report.gpu_probe_error = error.message; }
    report.server_resources = report.server_generations.map((_, i) => ({ generation: i + 1,
      rss: memoryTrend(report.samples.filter((s) => s.generation === i + 1).map((s) => ({ ...s, elapsed_s: s.generation_age_s })), 'server_rss_mib'),
      vram: memoryTrend(report.samples.filter((s) => s.generation === i + 1).map((s) => ({ ...s, elapsed_s: s.generation_age_s })), 'vram_mib') }));
    report.browser_resources = memoryTrend(report.samples, 'browser_rss_mib');
    if (report.cleanup_error || report.browser_cleanup_error || report.gpu_probe_error || report.gpu_after?.length || !report.port_free_after) report.status = 'FAILED';
    checkpoint();
  }
  return report;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const options = parseArgs(process.argv.slice(2));
  if (!options.execute) console.log(JSON.stringify(makePlan(options.duration, options.ttsMode), null, 2));
  else { const report = await execute(options); if (report.status === 'FAILED') process.exitCode = 1; }
}
