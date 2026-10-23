// T5.31: khả năng truy cập trên Firefox headless thật (voice/brain GIẢ, nguồn thử, không loa, không API/GPU).
// Kiểm: mốc trang, tên truy cập của mọi điều khiển đang hiện, tương phản và cỡ chữ của chữ đang hiện,
// thứ tự Tab, focus nhìn thấy được, thao tác bằng bàn phím (Enter/Space/Esc), vùng đọc cho lời nói và câu trả lời.
//
// Chạy:  node web/tests/smoke-a11y-firefox.mjs   (cổng SMOKE_CONG, mặc định 8775)
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { moFirefox, ngu } from './firefox-bidi.mjs';
// T5.96 (la-qa 9697236 + 459f8fc, bench/UI-REDESIGN-AUTO.md): vùng bấm 44 px, tên/aria-label, ID, trạng thái có chữ, Tab
import { scanUiRedesign, checkMainTab, MAIN_BUTTONS, STATUS_IDS } from '../../bench/ui_redesign_a11y.mjs';

const GOC = dirname(dirname(dirname(fileURLToPath(import.meta.url))));
const CONG = Number(process.env.SMOKE_CONG || 8775);
const thuMuc = mkdtempSync(join(tmpdir(), 'la-a11y-'));
const cauHinh = join(thuMuc, 'config.toml');
writeFileSync(cauHinh, `[app]\nhost = "127.0.0.1"\nport = ${CONG}\ncontrol_token_path = "${join(thuMuc, 'token')}"\ninhibit = false\nsettings_path = "${join(thuMuc, 'settings.json')}"\nturn_log_dir = "${join(thuMuc, 'logs')}"\nhealth_log_dir = "${join(thuMuc, 'logs')}"\ntrial_log_dir = "${join(thuMuc, 'logs')}"\n\n[voice]\nend_of_turn_silence_ms = 1500\n\n[brain.policy]\nobserve = true\nmemory = true\n`);
const may = spawn(join(GOC, '.venv', 'bin', 'python'), ['-m', 'server.app', '--config', cauHinh, '--fake'],
  { cwd: GOC, stdio: ['ignore', 'pipe', 'pipe'], env: { ...process.env, CUDA_VISIBLE_DEVICES: '' } });
await new Promise((ok, loi) => {
  const hen = setTimeout(() => loi(new Error('server/app không chạy sau 15 s')), 15000);
  may.stdout.on('data', (d) => { if (String(d).includes('http://127.0.0.1')) { clearTimeout(hen); ok(); } });
});
const ff = await moFirefox();
const { chay, loiTrang } = ff;
const kiem = [];
const ghi = (ten, dat) => { kiem.push([ten, dat]); console.log(`${dat ? 'ĐẠT ' : 'HỎNG'}  ${ten}`); };
const choDen = async (bt, giay = 10) => { for (let i = 0; i < giay * 10; i++) { if (await chay(bt)) return true; await ngu(100); } return false; };
const phim = async (...ds) => {   // WebDriver: Tab = \uE004
  const actions = ds.flatMap((v) => [{ type: 'keyDown', value: v }, { type: 'keyUp', value: v }]);
  await ff.lenh('input.performActions', { context: ff.ctx, actions: [{ type: 'key', id: 'banphim', actions }] });
};
const TAB = '';
const dangFocus = () => chay("(e => e ? (e.id || e.tagName.toLowerCase()) : '')(document.activeElement)");

// Hàm chạy trong trang: tên truy cập (giản lược theo accname), tương phản và cỡ chữ của phần tử đang hiện.
const KIEM_TRANG = `(() => {
  const hien = (e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && !e.closest('[hidden], .sr-only') && (!e.closest('details:not([open])') || e.tagName === 'SUMMARY'); };
  const ten = (e) => (e.getAttribute('aria-label') || (e.getAttribute('aria-labelledby') || '').split(' ').map((i) => document.getElementById(i)?.textContent).join(' ')
    || (e.id && document.querySelector('label[for="' + e.id + '"]')?.textContent) || e.closest('label')?.textContent
    || (!['INPUT', 'SELECT', 'TEXTAREA'].includes(e.tagName) && e.textContent) || e.getAttribute('title') || '').trim();
  const thieuTen = [...document.querySelectorAll('button, input, select, textarea, summary, [role=meter], [tabindex]')]
    .filter((e) => hien(e) && !ten(e)).map((e) => e.id || e.outerHTML.slice(0, 60));
  const rgb = (s) => (s.match(/[0-9.]+/g) || []).map(Number);
  const kenh = (c) => { c /= 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
  const L = ([r, g, b]) => 0.2126 * kenh(r) + 0.7152 * kenh(g) + 0.0722 * kenh(b);
  const nen = (e) => { for (let x = e; x; x = x.parentElement) { const c = rgb(getComputedStyle(x).backgroundColor); if (c.length >= 3 && (c[3] ?? 1) > 0.5) return c; } return [255, 255, 255]; };
  const kemTuongPhan = [], chuNho = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) {
    const e = n.parentElement;
    if (!n.textContent.trim() || !e || !hien(e) || e.closest('button:disabled, input:disabled, [aria-hidden=true]')) continue;
    const s = getComputedStyle(e);
    const a = L(rgb(s.color)), b = L(nen(e));
    const r = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const px = parseFloat(s.fontSize);
    const lon = px >= 24 || (px >= 18.66 && Number(s.fontWeight) >= 700);
    if (r < (lon ? 3 : 4.5)) kemTuongPhan.push((e.id || e.tagName) + ':' + r.toFixed(2));
    if (px < 13.5) chuNho.push((e.id || e.tagName) + ':' + px);
  }
  return JSON.stringify({ thieuTen, kemTuongPhan: [...new Set(kemTuongPhan)], chuNho: [...new Set(chuNho)],
    main: document.querySelectorAll('main').length, h1: document.querySelectorAll('h1').length });
})()`;

let ketQua = 1;
try {
  // Không tự chạy: người dùng tự bấm bằng bàn phím
  await ff.mo(`http://127.0.0.1:${CONG}/?nguon=gia&tat_loa=1&mic_chu_ky=0`);
  await choDen("document.getElementById('den-ket-noi').textContent === 'Đã kết nối'", 10);
  const k = JSON.parse(await chay(KIEM_TRANG));
  ghi(`mốc: 1 <main> (${k.main}), 1 <h1> (${k.h1})`, k.main === 1 && k.h1 === 1);
  ghi(`mọi điều khiển đang hiện có tên truy cập ${JSON.stringify(k.thieuTen)}`, k.thieuTen.length === 0);
  ghi(`tương phản chữ ≥ 4.5 (chữ lớn ≥ 3) ${JSON.stringify(k.kemTuongPhan)}`, k.kemTuongPhan.length === 0);
  ghi(`cỡ chữ ≥ 13.5px ${JSON.stringify(k.chuNho)}`, k.chuNho.length === 0);

  // T5.96: quét UI L-53 và Tab/Shift+Tab qua mọi nút chính đang dùng được. Hỏng thì in errors/missing, không chỉ true/false.
  const kiemL53 = async (pha) => {
    const page = await scanUiRedesign(ff, { mainButtons: [...MAIN_BUTTONS, 'btn-thu-gon', 'btn-cai-dat', 'dai-nut', 'btn-gui-chu'],
      statusIds: [...STATUS_IDS], expectedStatusText: { 'den-ket-noi': 'Đã kết nối' } });
    ghi(`UI L-53 (${pha}): vùng bấm ≥ 44 px, tên/aria-label, ID, trạng thái có chữ${page.ok ? '' : ' ' + JSON.stringify(page.errors)}`, page.ok);
    for (const reverse of [false, true]) {
      const t = await checkMainTab(ff, { snapshot: page.snapshot, reverse });
      ghi(`UI L-53 (${pha}): ${reverse ? 'Shift+Tab' : 'Tab'} tới đủ nút chính đang dùng được (${t.expected?.length ?? 0} nút)${t.ok ? '' : ' ' + JSON.stringify({ missing: t.missing, reason: t.reason, errors: t.errors })}`, t.ok);
    }
  };
  await kiemL53('đầu trang');

  // Mở mọi mục (Cài đặt, Ghi nhớ, Đo đạc…) rồi kiểm lại tên, tương phản, cỡ chữ
  await chay("document.querySelectorAll('details').forEach((d) => { d.open = true; }); document.getElementById('gn-viet-tay').click(); true");
  await ngu(500);
  const k2 = JSON.parse(await chay(KIEM_TRANG));
  ghi(`mở mọi mục: tên truy cập ${JSON.stringify(k2.thieuTen)}`, k2.thieuTen.length === 0);
  ghi(`mở mọi mục: tương phản ${JSON.stringify(k2.kemTuongPhan)} · cỡ chữ ${JSON.stringify(k2.chuNho)}`, !k2.kemTuongPhan.length && !k2.chuNho.length);
  await chay("document.querySelectorAll('details').forEach((d) => { d.open = d.id === 'gioi-thieu' || d.id === 'kiem-tb'; }); true");

  // Thứ tự Tab: đi từ đầu trang theo thứ tự đọc; nút bị khoá bỏ qua; focus có viền nhìn thấy
  await chay('document.activeElement?.blur(); window.focus(); true');
  const thuTu = [];
  for (let i = 0; i < 8; i++) { await phim(TAB); thuTu.push(await dangFocus()); }
  const iBat = thuTu.indexOf('btn-bat-dau'), iChia = thuTu.indexOf('btn-chia-se');
  ghi(`Tab: ${thuTu.join(' → ')}`, iBat >= 0 && iChia > iBat && !thuTu.includes('btn-dung-phien'));
  // Firefox headless không có focus hệ điều hành: phím giả không kích hoạt nút và :focus-visible không khớp
  // (viền focus kiểm ở web/tests/a11y-style.test.mjs). Ở đây kiểm bộ bắt phím của trang KHÔNG chặn Enter/Space trên
  // nút/summary/ô chọn (để trình duyệt tự kích hoạt), còn trên nền trang thì Space gửi ngay và Esc hủy câu trả lời.
  const chan = (sel, key) => chay(`(e => { const ev = new KeyboardEvent('keydown', { key: ${JSON.stringify(key)}, bubbles: true, cancelable: true });
    e.dispatchEvent(ev); return ev.defaultPrevented; })(document.querySelector(${JSON.stringify(sel)}))`);
  await chay("document.getElementById('btn-chia-se').click(); true");
  ghi('chia sẻ (nút thật)', await choDen("document.getElementById('btn-chia-se').textContent === 'Chọn lại cửa sổ'", 5));
  await chay("document.getElementById('btn-bat-dau').click(); true");
  ghi('bắt đầu phiên (nút thật)', await choDen("document.getElementById('den-phien').textContent.startsWith('Phiên đang bật')", 5));
  await kiemL53('phiên đang chạy');
  await chay('document.activeElement?.blur(); true');

  // Vùng đọc: lời nói đã chốt và câu trả lời xong được đọc một lần, không đọc từng mẩu chữ
  await chay("document.getElementById('o-chu').value = 'thử bàn phím'; document.getElementById('form-chu').requestSubmit(); true");
  ghi('vùng đọc: "Trợ lý trả lời: …" khi câu trả lời xong',
    await choDen("document.getElementById('doc-hoi-thoai').textContent.startsWith('Trợ lý trả lời: Mình nghe: thử bàn phím')", 10));
  ghi('vùng đọc là aria-live polite, nguyên khối; danh sách hội thoại không tự đọc từng mẩu',
    await chay("(d => d.getAttribute('aria-live') === 'polite' && d.getAttribute('aria-atomic') === 'true')(document.getElementById('doc-hoi-thoai')) && !document.getElementById('hoi-thoai').hasAttribute('aria-live')"));
  // Đếm ngược chỉ còn ~1 s (end_silence 1500 − early_stt 450). Review la-qa d58be0e + b8d789d: kích nói giả, chờ đếm
  // ngược và bấm đều trong MỘT lần chạy trên trang (không có lượt BiDi nào xen giữa): thử 5 phím không bị chặn, bấm chuột
  // "Phát âm thử" (T4.65), Space từ chỗ focus hiện tại. Hết hạn thì báo HỎNG, không thử lại.
  const dn = JSON.parse(await chay(`new Promise((xong) => {
    const truocNoi = window.__laSoDo().dem;
    window.__laDieuKhien.noiGia(1500);
    const t0 = Date.now();
    const thu = () => {
      const d = window.__laSoDo().demNguoc;
      // vùng đọc đặt chữ sau 50 ms (docChoTrinhDoc): chờ cả chữ "Đang chờ bạn nói tiếp" trong cùng vòng chờ
      const docCho = document.getElementById('doc-hoi-thoai').textContent;
      if (d && d.conMs > 0 && !document.getElementById('dem-nguoc').hidden && docCho.startsWith('Đang chờ bạn nói tiếp')) {
        const truoc = window.__laSoDo().dem;
        const chanPhim = (e, key) => { const ev = new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }); e.dispatchEvent(ev); return ev.defaultPrevented; };
        const khongChan = [['#btn-tam-nghe', ' '], ['#btn-tam-nghe', 'Enter'], ['#kiem-tb > summary', ' '], ['#ho-so', 'Enter'], ['#tai-nghe', ' ']]
          .filter(([sel, key]) => chanPhim(document.querySelector(sel), key)).map(([sel, key]) => sel + '+' + key);
        const b = document.getElementById('btn-am-thu');
        b.focus(); b.dispatchEvent(new MouseEvent('click', { detail: 1, bubbles: true, cancelable: true }));
        const boFocus = document.activeElement !== b;
        const focus = document.activeElement?.id || document.activeElement?.tagName;
        const chanSpace = chanPhim(document.activeElement || document.body, ' ');
        const sau = window.__laSoDo().dem;
        xong(JSON.stringify({ turn: d.turn, conMs: d.conMs, docCho, khongChan, boFocus, focus, chanSpace,
          guiNgay: sau.guiNgay - truoc.guiNgay, xongTruoc: truocNoi.xong }));
      } else if (Date.now() - t0 > 6000) xong(JSON.stringify({ hetHan: true, demNguoc: d }));
      else setTimeout(thu, 10);
    };
    thu();
  })`));
  const coDem = !dn.hetHan;
  ghi(`vùng đọc: đọc một lần lúc bắt đầu chờ "${dn.docCho}"`, coDem && dn.docCho.startsWith('Đang chờ bạn nói tiếp'));
  ghi(`đang đếm ngược (lượt ${dn.turn}, còn ${dn.conMs} ms): không chặn Enter/Space trên nút, summary, ô chọn ${JSON.stringify(dn.khongChan ?? dn)}`,
    coDem && dn.khongChan.length === 0);
  ghi('T4.65: sau cú bấm chuột, nút "Phát âm thử" không còn giữ focus', coDem && dn.boFocus);
  ghi(`đang đếm ngược: Space từ chỗ focus hiện tại (${dn.focus}) → gửi ngay đúng 1 lần`, coDem && dn.chanSpace && dn.guiNgay === 1);
  // Lời của đúng lượt đó đã chốt: chữ final (span không có lớp .tam) của lượt này, và vùng đọc "Bạn nói: …"
  const daChot = coDem && await choDen(`(s => !!s && !!s.textContent)(document.querySelector('#hoi-thoai li.user[data-turn="${dn.turn}"] > span:not(.tam)'))
    && document.getElementById('doc-hoi-thoai').textContent.startsWith('Bạn nói: ')`, 8);
  ghi(`vùng đọc: "Bạn nói: …" khi lời nói của lượt ${dn.turn} được chốt`, daChot);

  // Esc: hủy câu trả lời; trên ô chọn thì để trình duyệt đóng danh sách. Lượt trước phải xong hẳn rồi mới hỏi tiếp.
  const truocXong = daChot && await choDen(`window.__laSoDo().dem.xong > ${dn.xongTruoc ?? 0} && !window.__laSoDo().loaDangKeu
    && document.getElementById('den-xu-ly').textContent !== 'Đang trả lời…'`, 15);
  ghi(`lượt ${dn.turn} trả lời xong trước khi hỏi câu dài`, truocXong);
  // Gửi câu dài, chờ lượt mới đang trả lời, rồi Esc trên ô chọn + chụp trạng thái + Esc trên nền trang trong cùng callback
  const esc = truocXong ? JSON.parse(await chay(`new Promise((xong) => {
    document.getElementById('o-chu').value = 'kể dài'; document.getElementById('form-chu').requestSubmit();
    const t0 = Date.now();
    const thu = () => {
      const luot = Math.max(0, ...[...document.querySelectorAll('#hoi-thoai li.user')].map((l) => Number(l.dataset.turn)));
      if (luot > ${dn.turn ?? 0} && document.getElementById('den-xu-ly').textContent.startsWith('Đang trả lời')) {
        const escTren = (e) => { const ev = new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }); e.dispatchEvent(ev); return ev.defaultPrevented; };
        const chanChon = escTren(document.getElementById('ho-so'));
        const xuLyChon = document.getElementById('den-xu-ly').textContent;
        const chanNen = escTren(document.body);
        xong(JSON.stringify({ luot, chanChon, xuLyChon, chanNen }));
      } else if (Date.now() - t0 > 8000) xong(JSON.stringify({ hetHan: true }));
      else setTimeout(thu, 10);
    };
    thu();
  })`)) : { hetHan: true };
  ghi(`Esc trên ô chọn hồ sơ không hủy câu trả lời (lượt ${esc.luot}) ${JSON.stringify(esc)}`, !esc.hetHan && !esc.chanChon && esc.xuLyChon.startsWith('Đang trả lời'));
  ghi(`Esc trên nền trang → "Đã hủy câu trả lời" (lượt ${esc.luot})`, !esc.hetHan && esc.chanNen
    && await choDen("document.getElementById('den-xu-ly').textContent === 'Đã hủy câu trả lời'", 5));
  ghi('meter mức micro có aria-valuenow/valuetext', await chay("(m => m.getAttribute('role') === 'meter' && m.hasAttribute('aria-valuenow') && /^(Chưa có số đo|Mức âm rất thấp|-?\\d+ đề xi ben so với mức tối đa)$/.test(m.getAttribute('aria-valuetext')))(document.getElementById('tb-vach-mic'))"));
  ghi(`không có lỗi trong console trang`, loiTrang.length === 0);
  if (loiTrang.length) console.log(loiTrang.join('\n'));
  ketQua = kiem.every(([, d]) => d) ? 0 : 1;
  console.log(`${kiem.filter(([, d]) => d).length}/${kiem.length} đạt`);
} catch (e) {
  console.error(e);
} finally {
  await ff.dong();
  may.kill();
}
process.exitCode = ketQua;
