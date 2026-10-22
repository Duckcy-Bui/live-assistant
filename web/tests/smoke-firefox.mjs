// Smoke test trên Firefox thật (headless) qua WebDriver BiDi, không cần thư viện ngoài.
// Dùng chế độ nguồn giả (?nguon=gia): hình lấy từ tests/fixtures, tiếng là âm 220 Hz.
// Không đụng màn hình hay micro thật.
//
// Chạy:  node web/tests/smoke-firefox.mjs        (mặc định chạy 35 s)
//        SMOKE_GIAY=70 node web/tests/smoke-firefox.mjs
//        SMOKE_DOI_MOI=500 node web/tests/smoke-firefox.mjs   (màn hình đổi liên tục, đo trường hợp xấu nhất)
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const WEB = dirname(dirname(fileURLToPath(import.meta.url)));
const CONG = Number(process.env.SMOKE_CONG || 8771);
const GIAY = Number(process.env.SMOKE_GIAY || 35);
const DOI_MOI = Number(process.env.SMOKE_DOI_MOI || 10000);
const FIREFOX = process.env.FIREFOX || '/usr/bin/firefox';
const ngu = (ms) => new Promise((r) => setTimeout(r, ms));

const hoSo = mkdtempSync(join(tmpdir(), 'la-ff-'));
writeFileSync(join(hoSo, 'user.js'), [
  'user_pref("media.autoplay.default", 0);',
  'user_pref("media.autoplay.blocking_policy", 0);',
  'user_pref("browser.shell.checkDefaultBrowser", false);',
  'user_pref("datareporting.policy.dataSubmissionEnabled", false);',
  'user_pref("toolkit.telemetry.enabled", false);',
].join('\n'));

const may = spawn('python3', [join(WEB, 'serve.py'), '--port', String(CONG)], { stdio: ['ignore', 'pipe', 'ignore'] });
const ff = spawn(FIREFOX, ['--headless', '--no-remote', '--profile', hoSo, '--remote-debugging-port=0'], { stdio: ['ignore', 'ignore', 'pipe'] });
const donDep = () => { ff.kill(); may.kill(); setTimeout(() => rmSync(hoSo, { recursive: true, force: true }), 500); };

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
const chay = async (ctx, expression) => {
  const r = await lenh('script.evaluate', { expression, target: { context: ctx }, awaitPromise: true });
  if (r.type === 'exception') throw new Error(`Lỗi JS trong trang: ${r.exceptionDetails.text}`);
  return r.result.value;
};

let ketQua = 1;
try {
  await lenh('session.new', { capabilities: {} });
  await lenh('session.subscribe', { events: ['log.entryAdded'] });
  const { contexts } = await lenh('browsingContext.getTree', {});
  const ctx = contexts[0].context;
  await lenh('browsingContext.navigate', { context: ctx, url: `http://127.0.0.1:${CONG}/?nguon=gia&tu_chay=1&doi_moi=${DOI_MOI}`, wait: 'complete' });
  await chay(ctx, 'window.__laSanSang.then(() => true)');
  console.log(`Đã bật nguồn giả, chờ ${GIAY} s…`);
  await ngu(GIAY * 1000);
  const sd = JSON.parse(await chay(ctx, 'JSON.stringify(window.__laSoDo())'));
  const { manHinh: m, micro } = sd;

  // Cảnh giả đổi mỗi DOI_MOI ms; con trỏ giả chạy liên tục nhưng không được tính là đổi.
  // Đổi chậm hơn chu kỳ lấy mẫu: mỗi cảnh một khung. Đổi liên tục: một khung mỗi ~4 s (chờ 3 s + 1 nhịp).
  const lienTuc = DOI_MOI < 1000;
  const khungMongDoi = lienTuc ? 1 + Math.floor((GIAY - 1) / 4) : Math.floor((GIAY * 1000) / DOI_MOI) + 1;
  const saiSo = lienTuc ? 2 : 1;
  const kiem = [
    [`khung gửi ${m.soKhungGui} ≈ ${khungMongDoi} (±${saiSo})${lienTuc ? ': đổi liên tục bị chặn trần' : ': con trỏ chạy không làm gửi thêm'}`, Math.abs(m.soKhungGui - khungMongDoi) <= saiSo],
    [`số lần lấy mẫu ${m.soMau} ≈ ${GIAY} (±3)`, Math.abs(m.soMau - GIAY) <= 3],
    [`JPEG cạnh dài ≤1280`, m.cacKhung.every((k) => Math.max(k.rong, k.cao) <= 1280)],
    [`JPEG có dữ liệu (tb ${m.jpegByte?.tb} byte)`, (m.jpegByte?.tb ?? 0) > 1000],
    [`micro AudioContext ${micro.tanSoAudioContext} Hz, ${micro.goiMoiGiay} gói/giây ≈ 50 (±3)`, Math.abs(micro.goiMoiGiay - 50) <= 3],
    [`âm thanh nhận ${micro.giayAmThanh} s ≈ ${GIAY} s (±2)`, Math.abs(micro.giayAmThanh - GIAY) <= 2],
    [`có tín hiệu (mức ${micro.dbCuoi} dBFS)`, micro.dbCuoi !== null],
    [`không có lỗi/cảnh báo trong console trang`, loiTrang.length === 0],
  ];
  // S3: tạm dừng nhìn và tạm dừng nghe phải ngừng lấy khung và ngừng gói âm thanh ngay.
  await chay(ctx, "document.getElementById('btn-tam-nhin').click(); document.getElementById('btn-tam-nghe').click(); true");
  await ngu(500);
  const truoc = JSON.parse(await chay(ctx, 'JSON.stringify(window.__laSoDo())'));
  await ngu(3000);
  const sau = JSON.parse(await chay(ctx, 'JSON.stringify(window.__laSoDo())'));
  kiem.push(
    [`tạm dừng nhìn: số lần lấy mẫu đứng yên (${truoc.manHinh.soMau} → ${sau.manHinh.soMau})`, sau.manHinh.soMau === truoc.manHinh.soMau],
    [`tạm dừng nghe: số gói đứng yên (${truoc.micro.soGoi20ms} → ${sau.micro.soGoi20ms})`, sau.micro.soGoi20ms === truoc.micro.soGoi20ms],
  );
  for (const [ten, dat] of kiem) console.log(`${dat ? 'ĐẠT ' : 'HỎNG'}  ${ten}`);
  if (loiTrang.length) console.log(loiTrang.join('\n'));
  console.log(JSON.stringify({ trinhDuyet: sd.trinhDuyet, giayChay: sd.giayChay, manHinh: { ...m, cacKhung: m.cacKhung }, micro }, null, 2));
  ketQua = kiem.every(([, dat]) => dat) ? 0 : 1;
} catch (e) {
  console.error(e);
} finally {
  try { await lenh('session.end'); } catch {}
  ws.close();
  donDep();
}
process.exitCode = ketQua;
