// T5.94 smoke "Thu gọn nổi": Firefox headless thật ↔ server/app --fake (CSP thật của máy chủ), trang chính GIẢ.
// Trang chính giả = mini.html với sid rỗng (cầu nối bất động) rồi import mini-bridge.js và tạo taoNguon với các lệnh ghi
// lại lời gọi; app.js chưa nối nên không dùng. T5.97: moThuGon có hai đường, kiểm cả hai:
//   A) Document Picture-in-Picture (chính): nạp mini.html/mini.css vào cửa sổ PiP, state/lệnh qua BroadcastChannel, đóng
//      PiP thì trang chính được báo.
//   B) window.open (dự phòng, PiP bị từ chối): CSP không chặn mini.css, state, lệnh, ack, chống lặp, đóng popup thì
//      trang chính được báo, mất trang chính (bye và im lặng > 3,5 s).
// Headless không chứng minh khung "luôn nổi trên" cửa sổ khác: chủ dự án phải xem trên màn hình thật.
// Không gọi API, không GPU, không micro/loa thật.
//
// Chạy:  node web/tests/smoke-mini-firefox.mjs        (cổng SMOKE_CONG, mặc định 8779; ~20 s)
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync, existsSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { moFirefox, ngu } from './firefox-bidi.mjs';

const GOC = dirname(dirname(dirname(fileURLToPath(import.meta.url))));
const CONG = Number(process.env.SMOKE_CONG || 8779);
if (CONG === 8770) throw new Error('không dùng cổng 8770 (cổng của phiên thật)');
// worktree có thể không có .venv riêng: dùng .venv của cây chính
const PY = process.env.LA_PY || [join(GOC, '.venv', 'bin', 'python'), join(GOC, '..', '..', '.venv', 'bin', 'python')]
  .find((p) => existsSync(p));
const SID = 'smoke-mini-1';

const thuMuc = mkdtempSync(join(tmpdir(), 'la-mini-'));
const cauHinh = join(thuMuc, 'config.toml');
writeFileSync(cauHinh, `[app]\nhost = "127.0.0.1"\nport = ${CONG}\ncontrol_token_path = "${join(thuMuc, 'control-token')}"\n`
  + `inhibit = false\nsettings_path = "${join(thuMuc, 'settings.json')}"\nturn_log_dir = "${join(thuMuc, 'logs')}"\n`
  + `health_log_dir = "${join(thuMuc, 'logs')}"\ntrial_log_dir = "${join(thuMuc, 'logs')}"\ninhibit_test_cmd = ["sleep", "600"]\n`);
const may = spawn(PY, ['-m', 'server.app', '--config', cauHinh, '--fake'], { cwd: GOC, stdio: ['ignore', 'pipe', 'pipe'] });
await new Promise((ok, loi) => {
  const hen = setTimeout(() => loi(new Error('server/app không chạy sau 15 s')), 15000);
  may.stdout.on('data', (d) => { if (String(d).includes('http://127.0.0.1')) { clearTimeout(hen); ok(); } });
  may.on('exit', (c) => loi(new Error(`server/app thoát ${c}`)));
});

const ff = await moFirefox();
const { lenh, loiTrang } = ff;
const kiem = [];
const ghi = (ten, dat) => { kiem.push([ten, dat]); console.log(`${dat ? 'ĐẠT ' : 'HỎNG'}  ${ten}`); };
const chayO = async (ctx, expression, userActivation = false) => {
  const r = await lenh('script.evaluate', { expression, target: { context: ctx }, awaitPromise: true, userActivation });
  if (r.type === 'exception') throw new Error(`Lỗi JS: ${r.exceptionDetails.text}`);
  return r.result.value;
};
const choDen = async (ctx, bieuThuc, giay = 5) => {
  for (let i = 0; i < giay * 10; i++) { if (await chayO(ctx, bieuThuc)) return true; await ngu(100); }
  return false;
};
const goc = `http://127.0.0.1:${CONG}`;
const ghiChu = {};

// Trang chính giả: lệnh ghi vào window.__goi; trạng thái ở window.__st.
const TAO_NGUON = `(async () => {
  const B = await import('./mini-bridge.js');
  window.__B = B;
  window.__goi = [];
  window.__st = { phien: 'dang_chay', nghe: 'dang_nghe', luot: 'noi', tai_nghe: false, nhin: 'on', ho_so: 'Chung',
    model: 'Haiku 5.5', cau: { text: 'Bạn bấm nút Lưu ở góc phải. Rồi đóng hộp thoại.', interrupted: false },
    tien: { vnd: 12.5, uoc_tinh: true } };
  const lenh = {
    listen_toggle: () => { window.__goi.push('listen_toggle');
      window.__st = { ...window.__st, nghe: window.__st.nghe === 'tam_dung' ? 'dang_nghe' : 'tam_dung' }; },
    vision_toggle: () => { window.__goi.push('vision_toggle'); },
    interrupt: () => { window.__goi.push('interrupt'); window.__st = { ...window.__st, luot: 'nghe' }; },
    expand: () => { window.__goi.push('expand'); },
  };
  window.__nguon = B.taoNguon({ sid: '${SID}', layTrangThai: () => window.__st, lenh });
  return true;
})()`;

let ketQua = 1;
try {
  const chinh = ff.ctx;
  await lenh('browsingContext.navigate', { context: chinh, url: `${goc}/mini.html?sid=`, wait: 'complete' });
  {
    ghiChu.pip = await chayO(chinh, 'typeof window.documentPictureInPicture');
    ghiChu.pipCtor = await chayO(chinh, 'typeof window.DocumentPictureInPicture');
    if (ghiChu.pip === 'object') {
      ghiChu.pipMo = await chayO(chinh, `documentPictureInPicture.requestWindow({ width: 380, height: 260 })
        .then((w) => {
          if (!w) return 'null';
          // cửa sổ PiP có BroadcastChannel cùng origin không (dùng chung JS context với trang mở nó)
          const coBC = typeof w.BroadcastChannel === 'function';
          const kq = 'mở được, ' + w.innerWidth + 'x' + w.innerHeight + ', BroadcastChannel: ' + coBC;
          w.close();
          return kq;
        }, (e) => 'lỗi: ' + e.name + ' ' + e.message)`, true);
      ghiChu.pipKhongKichHoat = await chayO(chinh, `documentPictureInPicture.requestWindow({ width: 380, height: 260 })
        .then((w) => { w.close(); return 'mở được'; }, (e) => 'lỗi: ' + e.name)`);
    }
    console.log(`GHI   documentPictureInPicture: ${ghiChu.pip}; DocumentPictureInPicture: ${ghiChu.pipCtor}${ghiChu.pipMo ? `; requestWindow (có kích hoạt): ${ghiChu.pipMo}; không kích hoạt: ${ghiChu.pipKhongKichHoat}` : ''}`);
  }
  // CSP: mini.css tải được (nền #0B0D0F), trang chính giả với sid rỗng hiện mất kết nối
  ghi('CSP style-src self: mini.css được áp dụng (nền rgb(11, 13, 15))',
    (await chayO(chinh, 'getComputedStyle(document.body).backgroundColor')) === 'rgb(11, 13, 15)');
  ghi('sid rỗng: cầu nối bất động, hiện "Mất kết nối với cửa sổ chính"',
    (await chayO(chinh, "document.getElementById('mn-tieu-de').textContent")) === 'Mất kết nối với cửa sổ chính');
  await chayO(chinh, TAO_NGUON);

  await chayO(chinh, 'window.__dong = []; true');

  // ===== A) Document PiP (đường chính) =====
  const tgA = JSON.parse(await chayO(chinh, `window.__B.moThuGon('${SID}', { khiDong: (e) => window.__dong.push(e.kieu) })
    .then((h) => { window.__tg = h; return JSON.stringify(h && { kieu: h.kieu, loiPip: h.loiPip }); })`, true));
  ghi(`A: moThuGon trong cú bấm mở PiP (kieu=${tgA?.kieu}, loiPip=${tgA?.loiPip})`, tgA?.kieu === 'pip' && tgA.loiPip === null);
  const P = (bieuThuc) => `(() => { const W = window.__tg.cuaSo; const d = W.document; return ${bieuThuc}; })()`;
  ghi('A: cửa sổ PiP 380x260, mini.css áp dụng (link, không <style>)', await chayO(chinh, P(
    "W.innerWidth === 380 && W.innerHeight === 260 && W.getComputedStyle(d.body).backgroundColor === 'rgb(11, 13, 15)' && !d.querySelector('style') && !!d.querySelector('link[href$=\"mini.css\"]')")));
  ghi('A: state trong PiP: "Đang nói", câu đầu', await choDen(chinh, P(
    "d.getElementById('mn-tieu-de').textContent === 'Đang nói' && d.getElementById('mn-cau').textContent === 'Bạn bấm nút Lưu ở góc phải.'")));
  await chayO(chinh, P("(d.getElementById('mn-nghe').click(), true)"));
  ghi('A: bấm Tạm dừng nghe trong PiP → trang chính gọi listen_toggle → "Đã tạm dừng nghe"',
    await choDen(chinh, `window.__goi.join() === 'listen_toggle' && ${P("d.getElementById('mn-tieu-de').textContent === 'Đã tạm dừng nghe'")}`));
  await chayO(chinh, "window.__st = { ...window.__st, nghe: 'dang_nghe', luot: 'noi' }; window.__nguon.phat(); true");
  await choDen(chinh, P("d.getElementById('mn-tieu-de').textContent === 'Đang nói'"));
  await chayO(chinh, P("(d.dispatchEvent(new W.KeyboardEvent('keydown', { key: 'Escape' })), true)"));
  ghi('A: Esc trong PiP gửi interrupt', await choDen(chinh, "window.__goi.at(-1) === 'interrupt'"));
  await chayO(chinh, 'window.__tg.cuaSo.close(); true');               // như người dùng đóng khung PiP
  ghi('A: đóng PiP thì trang chính được báo (khiDong pip, một lần)', await choDen(chinh, "window.__dong.join() === 'pip'", 3));
  await chayO(chinh, "window.__goi = []; window.__st = { ...window.__st, nghe: 'dang_nghe', luot: 'noi' }; window.__nguon.phat(); true");

  // ===== B) window.open (dự phòng): PiP bị từ chối =====
  const MO_DU_PHONG = `window.__B.moThuGon('${SID}', {
      w: { documentPictureInPicture: { requestWindow: () => Promise.reject(new DOMException('từ chối', 'NotAllowedError')) },
           open: (...a) => window.open(...a), fetch: (...a) => window.fetch(...a), DOMParser, focus: () => window.focus() },
      khiDong: (e) => window.__dong.push(e.kieu) })
    .then((h) => { window.__tg = h; return JSON.stringify(h && { kieu: h.kieu, loiPip: h.loiPip }); })`;
  const moPopup = async () => {
    const truoc = new Set((await lenh('browsingContext.getTree', {})).contexts.map((c) => c.context));
    const tg = JSON.parse(await chayO(chinh, MO_DU_PHONG, true));
    let ctx = null;
    for (let i = 0; i < 50 && !ctx; i++) {
      const { contexts } = await lenh('browsingContext.getTree', {});
      ctx = contexts.find((c) => !truoc.has(c.context) && c.url.includes('mini.html'))?.context ?? null;
      if (!ctx) await ngu(100);
    }
    if (ctx) await choDen(ctx, "document.readyState === 'complete'");
    return { tg, ctx };
  };
  const { tg: tgB, ctx: nhoB } = await moPopup();
  ghi(`B: PiP bị từ chối thì rơi về window.open (kieu=${tgB?.kieu}, loiPip=${tgB?.loiPip}); vẫn còn kích hoạt người dùng sau await`,
    tgB?.kieu === 'popup' && tgB.loiPip === 'NotAllowedError');
  let nho = nhoB;
  ghi('B: cửa sổ mini.html xuất hiện', !!nho);
  if (!nho) throw new Error('không thấy cửa sổ mini');
  ghi('cửa sổ nhỏ: mini.css áp dụng', (await chayO(nho, 'getComputedStyle(document.body).backgroundColor')) === 'rgb(11, 13, 15)');
  ghiChu.kichThuoc = await chayO(nho, '`${innerWidth}x${innerHeight}`');
  ghiChu.opener = await chayO(nho, '!!window.opener');

  // state qua BroadcastChannel
  const chu = (id) => chayO(nho, `document.getElementById('${id}').textContent`);
  ghi('state: tiêu đề "Đang nói"', await choDen(nho, "document.getElementById('mn-tieu-de').textContent === 'Đang nói'"));
  ghi(`state: câu đầu "${await chu('mn-cau')}"`, (await chu('mn-cau')) === 'Bạn bấm nút Lưu ở góc phải.');
  ghi(`state: hồ sơ · model "${await chu('mn-ho-so')}", tiền "${await chu('mn-tien')}"`,
    (await chu('mn-ho-so')) === 'Chung · Haiku 5.5' && (await chu('mn-tien')) === 'Phiên 12,5đ (ước tính)');
  ghi('nút Hủy bật khi đang nói, có tên "Hủy câu trả lời"',
    await chayO(nho, "!document.getElementById('mn-huy').disabled && document.getElementById('mn-huy').getAttribute('aria-label') === 'Hủy câu trả lời'"));

  // lệnh → hàm trang chính → ack → state mới
  await chayO(nho, "document.getElementById('mn-nghe').click()");
  ghi('lệnh listen_toggle gọi đúng hàm trang chính', await choDen(chinh, "window.__goi.join() === 'listen_toggle'"));
  ghi('ack + state mới: "Đã tạm dừng nghe", nút "Tiếp tục nghe" mở lại',
    await choDen(nho, "document.getElementById('mn-tieu-de').textContent === 'Đã tạm dừng nghe' && document.getElementById('mn-nghe').textContent === 'Tiếp tục nghe' && !document.getElementById('mn-nghe').disabled"));
  await chayO(chinh, "window.__st = { ...window.__st, nghe: 'dang_nghe' }; window.__nguon.phat(); true");
  await choDen(nho, "document.getElementById('mn-tieu-de').textContent === 'Đang nói'");
  await chayO(nho, "document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); true");
  ghi('Esc trong cửa sổ nhỏ gửi interrupt', await choDen(chinh, "window.__goi.at(-1) === 'interrupt'"));
  ghi('sau interrupt: Hủy khoá (đang nghe)', await choDen(nho, "document.getElementById('mn-huy').disabled"));

  // phát mẫu Nghe thử (state preview): tiêu đề riêng, Hủy bật và gửi interrupt
  await chayO(chinh, "window.__st = { ...window.__st, luot: 'phat_mau' }; window.__nguon.phat(); true");
  ghi('phát mẫu: tiêu đề "Đang phát mẫu…", Hủy bật', await choDen(nho,
    "document.getElementById('mn-tieu-de').textContent === 'Đang phát mẫu…' && !document.getElementById('mn-huy').disabled"));
  await chayO(nho, "document.getElementById('mn-huy').click(); true");
  ghi('phát mẫu: bấm Hủy gửi interrupt', await choDen(chinh, "window.__goi.at(-1) === 'interrupt'"));
  await chayO(chinh, "window.__st = { ...window.__st, luot: 'nghe' }; window.__nguon.phat(); true");

  // C03: phiên bật mà chưa có micro
  await chayO(chinh, "window.__st = { ...window.__st, nghe: 'chua_san_sang' }; window.__nguon.phat(); true");
  ghi('C03: "Micro chưa sẵn sàng", nút nghe khoá, màu cảnh báo', await choDen(nho,
    "document.getElementById('mn-tieu-de').textContent === 'Micro chưa sẵn sàng' && document.getElementById('mn-nghe').disabled && document.body.dataset.sacThai === 'canh-bao'"));
  await chayO(chinh, "window.__st = { ...window.__st, nghe: 'dang_nghe' }; window.__nguon.phat(); true");
  await choDen(nho, "document.getElementById('mn-tieu-de').textContent !== 'Micro chưa sẵn sàng'");

  // chống lặp: gửi lại cùng (client, id) từ một kênh khác trong trang chính giả → không gọi hàm lần nữa
  const lap = JSON.parse(await chayO(chinh, `(async () => {
    const k = new BroadcastChannel(window.__B.tenKenh('${SID}'));
    const acks = [];
    k.onmessage = ({ data }) => { if (data.type === 'ack' && data.client === 'lap') acks.push(data); };
    const n0 = window.__goi.length;
    const m = { type: 'cmd', v: 1, sid: '${SID}', client: 'lap', id: 'm1', cmd: 'vision_toggle' };
    k.postMessage(m); k.postMessage(m);
    // kênh ngoài phiên: không được gọi hàm
    const k2 = new BroadcastChannel(window.__B.tenKenh('${SID}'));
    k2.postMessage({ ...m, sid: 'phien-khac', id: 'm2' });
    await new Promise((r) => setTimeout(r, 300));
    k.close(); k2.close();
    return JSON.stringify({ goi: window.__goi.length - n0, acks: acks.length, ok: acks.every((a) => a.ok && a.cmd === 'vision_toggle') });
  })()`));
  ghi(`chống lặp: 2 lần cùng (client, id) gọi hàm ${lap.goi} lần, ${lap.acks} ack; sai sid không gọi`,
    lap.goi === 1 && lap.acks === 2 && lap.ok);

  // mất trang chính: bye
  await chayO(chinh, 'window.__nguon.dong(); true');
  ghi('bye: hiện "Mất kết nối với cửa sổ chính", khoá nút',
    await choDen(nho, "document.getElementById('mn-tieu-de').textContent === 'Mất kết nối với cửa sổ chính' && document.getElementById('mn-nghe').disabled && document.getElementById('mn-huy').disabled", 2));
  // trang chính quay lại thì hồi phục
  await chayO(chinh, TAO_NGUON);
  ghi('trang chính phát lại: hồi phục', await choDen(nho, "document.getElementById('mn-tieu-de').textContent === 'Đang nói'", 3));
  // đóng popup (người dùng bấm X) thì trang chính được báo qua nhịp kiểm closed 500 ms
  await lenh('browsingContext.close', { context: nho });
  ghi('B: đóng popup thì trang chính được báo (khiDong popup)', await choDen(chinh, "window.__dong.join() === 'pip,popup'", 3));
  nho = (await moPopup()).ctx;
  ghi('B: mở lại popup, state về', !!nho && await choDen(nho, "document.getElementById('mn-tieu-de').textContent === 'Đang nói'", 3));
  // im lặng: đóng trang chính không gửi bye → sau > 3,5 s mới báo mất
  const t0 = Date.now();
  await lenh('browsingContext.close', { context: chinh });
  const mat = await choDen(nho, "document.getElementById('mn-tieu-de').textContent === 'Mất kết nối với cửa sổ chính'", 8);
  const ms = Date.now() - t0;
  ghi(`đóng trang chính không bye: báo mất sau ${ms} ms (ngưỡng 3500 ms, nhịp kiểm 500 ms)`, mat && ms >= 3000 && ms <= 6000);

  const csp = loiTrang.filter((l) => /Content-Security-Policy|Content Security Policy|CSP/i.test(l));
  ghi(`không có cảnh báo CSP trong log (${csp.length})`, csp.length === 0);
  if (loiTrang.length) console.log(`GHI   log trang: ${loiTrang.slice(0, 5).join(' | ')}`);
  console.log(`GHI   ${JSON.stringify(ghiChu)}`);
  const hong = kiem.filter(([, d]) => !d);
  console.log(`\n${kiem.length - hong.length}/${kiem.length} đạt`);
  ketQua = hong.length ? 1 : 0;
} catch (e) {
  console.error('LỖI', e);
} finally {
  await ff.dong();
  may.kill();
  setTimeout(() => rmSync(thuMuc, { recursive: true, force: true }), 300);
}
process.exitCode = ketQua;
