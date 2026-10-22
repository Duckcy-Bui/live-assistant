// Điều khiển Firefox thật (headless) qua WebDriver BiDi, không cần thư viện ngoài.
// Hồ sơ tạm, tắt tiếng hoàn toàn (media.volume_scale=0) để test không phát ra loa của máy.
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

export const ngu = (ms) => new Promise((r) => setTimeout(r, ms));

export async function moFirefox(firefox = process.env.FIREFOX || '/usr/bin/firefox') {
  const hoSo = mkdtempSync(join(tmpdir(), 'la-ff-'));
  writeFileSync(join(hoSo, 'user.js'), [
    'user_pref("media.autoplay.default", 0);',
    'user_pref("media.autoplay.blocking_policy", 0);',
    'user_pref("media.volume_scale", "0.0");',
    'user_pref("browser.shell.checkDefaultBrowser", false);',
    'user_pref("datareporting.policy.dataSubmissionEnabled", false);',
    'user_pref("toolkit.telemetry.enabled", false);',
  ].join('\n'));
  const ff = spawn(firefox, ['--headless', '--no-remote', '--profile', hoSo, '--remote-debugging-port=0'], { stdio: ['ignore', 'ignore', 'pipe'] });
  const diaChi = await new Promise((ok, loi) => {
    let buf = '';
    const hen = setTimeout(() => loi(new Error('Firefox không mở cổng BiDi sau 30 s')), 30000);
    ff.stderr.on('data', (d) => {
      buf += d;
      const m = buf.match(/WebDriver BiDi listening on (ws:\/\/\S+)/);
      if (m) { clearTimeout(hen); ok(m[1]); }
    });
  });

  const ws = new WebSocket(`${diaChi}/session`);
  await new Promise((ok, loi) => { ws.onopen = ok; ws.onerror = loi; });
  let soLenh = 0;
  const cho = new Map();
  const loiTrang = [];
  ws.onmessage = (e) => {
    const m = JSON.parse(e.data);
    if (m.id && cho.has(m.id)) { cho.get(m.id)(m); cho.delete(m.id); return; }
    if (m.method === 'log.entryAdded') {
      const { level, text } = m.params;
      if (level === 'error' || level === 'warn') loiTrang.push(`${level}: ${text}`);
    }
  };
  const lenh = (method, params = {}) => new Promise((ok, loi) => {
    const id = ++soLenh;
    cho.set(id, (m) => (m.type === 'error' ? loi(new Error(`${method}: ${m.error} ${m.message}`)) : ok(m.result)));
    ws.send(JSON.stringify({ id, method, params }));
  });
  await lenh('session.new', { capabilities: {} });
  await lenh('session.subscribe', { events: ['log.entryAdded'] });
  const { contexts } = await lenh('browsingContext.getTree', {});
  const ctx = contexts[0].context;

  return {
    loiTrang,
    ctx,
    lenh,
    // Mở tab mới và chuyển sang đó (tab cũ thành tab nền); trả id tab mới.
    taoTab: async () => (await lenh('browsingContext.create', { type: 'tab' })).context,
    kichHoat: (c) => lenh('browsingContext.activate', { context: c }),
    mo: (url) => lenh('browsingContext.navigate', { context: ctx, url, wait: 'complete' }),
    chay: async (expression) => {
      const r = await lenh('script.evaluate', { expression, target: { context: ctx }, awaitPromise: true });
      if (r.type === 'exception') throw new Error(`Lỗi JS trong trang: ${r.exceptionDetails.text}`);
      return r.result.value;
    },
    dong: async () => {
      try { await lenh('session.end'); } catch { /* đã đóng */ }
      ws.close();
      ff.kill();
      setTimeout(() => rmSync(hoSo, { recursive: true, force: true }), 500);
    },
  };
}
