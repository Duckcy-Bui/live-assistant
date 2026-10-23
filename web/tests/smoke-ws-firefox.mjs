// Smoke đầu-cuối: Firefox headless (nguồn giả) ↔ /ws ↔ server/app với voice/brain GIẢ.
// Không gọi API, không dùng màn hình/micro thật, không phát ra loa (tat_loa=1, media.volume_scale=0).
//
// Chạy:  node web/tests/smoke-ws-firefox.mjs        (~60 s; cần .venv có fastapi/uvicorn)
//
// Micro giả im lặng (mic_chu_ky=0); test tự "nói" bằng window.__laDieuKhien.noiGia(ms).
import { spawn, execFileSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, readFileSync, statSync, readdirSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { moFirefox, ngu } from './firefox-bidi.mjs';
import { taoBoLocWs, locLoiWs } from './ws-loi-loc.mjs';

const GOC = dirname(dirname(dirname(fileURLToPath(import.meta.url))));
const CONG = Number(process.env.SMOKE_CONG || 8774);
const PY = join(GOC, '.venv', 'bin', 'python');

// Cấu hình tạm: cửa sổ chờ chốt lượt 1,5 s thay vì 5 s (L-17) cho test nhanh.
const thuMucCfg = mkdtempSync(join(tmpdir(), 'la-cfg-'));
const cauHinh = join(thuMucCfg, 'config.toml');
const fileToken = join(thuMucCfg, 'control-token');   // T5.4: token tạm, không đụng ~/.config
// half_duplex = true như L-09 (loa): chỉ nói chen được sau khi tick "Tôi đang dùng tai nghe" (T5.2).
// T5.50/T5.56: log turns/health của smoke vào thư mục tạm, không ghi lẫn vào data/logs của cây đang chạy.
const thuMucLog = join(thuMucCfg, 'logs');
const dsLog = () => (existsSync(join(GOC, 'data', 'logs')) ? readdirSync(join(GOC, 'data', 'logs')).sort().join('|') : '');
const logCayTruoc = dsLog();
writeFileSync(cauHinh, `[app]\nhost = "127.0.0.1"\nport = ${CONG}\ncontrol_token_path = "${fileToken}"\ninhibit = false\nsettings_path = "${join(thuMucCfg, 'settings.json')}"\nturn_log_dir = "${thuMucLog}"\nhealth_log_dir = "${thuMucLog}"\ntrial_log_dir = "${thuMucLog}"\ninhibit_test_cmd = ["sleep", "600"]\n\n[voice]\nend_of_turn_silence_ms = 1500\nhalf_duplex = true\n\n[brain.policy]\nobserve = true\nmemory = true\n\n[brain.observe]\nchange_bp_min = 300\n`);
// cảnh giả đổi ~5,9% (dưới ngưỡng spec 8%), nên hạ change_bp_min cho test; cũng kiểm ngưỡng đi từ config tới trang
const laCtl = (...a) => execFileSync('python3', [join(GOC, 'bin/la-ctl'), '--port', String(CONG), '--token-file', fileToken, ...a],
  { encoding: 'utf8' }).trim();
const khoiDongMay = () => spawn(PY, ['-m', 'server.app', '--config', cauHinh, '--fake'], { cwd: GOC, stdio: ['ignore', 'pipe', 'pipe'] });
const choMay = () => new Promise((ok, loi) => {
  const hen = setTimeout(() => loi(new Error('server/app không chạy sau 15 s')), 15000);
  may.stdout.on('data', (d) => { if (String(d).includes('http://127.0.0.1')) { clearTimeout(hen); ok(); } });
});
let may = khoiDongMay();
await choMay();
const ff = await moFirefox();
const { chay, loiTrang } = ff;
// Lỗi kết nối WS mà smoke CỐ Ý gây ra (tắt máy chủ giữa phiên; tải lại trang khi WS đang nối): xem ws-loi-loc.mjs.
const laLoiWs = taoBoLocWs(CONG);
const loiBoQua = [];
const soDo = async () => JSON.parse(await chay('JSON.stringify(window.__laSoDo())'));
const kiem = [];
const ghi = (ten, dat) => { kiem.push([ten, dat]); console.log(`${dat ? 'ĐẠT ' : 'HỎNG'}  ${ten}`); };
const choDen = async (bieuThuc, giay = 10) => {
  for (let i = 0; i < giay * 10; i++) { if (await chay(bieuThuc)) return true; await ngu(100); }
  return false;
};

let ketQua = 1;
try {
  await ff.mo(`http://127.0.0.1:${CONG}/?nguon=gia&tu_chay=1&tat_loa=1&mic_chu_ky=0`);
  await chay('window.__laSanSang.then(() => true)');
  const t0 = Date.now();
  const chu = (id) => chay(`document.getElementById('${id}').textContent`);
  ghi(`ui-copy: Hệ thống "${await chu('den-he-thong')}"`, (await chu('den-he-thong')) === 'Sẵn sàng');
  // T5.78 (ui-copy 24): nguồn giả (canvas) không có displaySurface → không đoán, không nhắc "cả màn hình"
  ghi('T5.78: nguồn không rõ displaySurface thì không hiện nhắc cả màn hình', await chay("document.getElementById('nhac-nguon').hidden && !document.getElementById('nhac-nguon').textContent"));
  // T5.83: không có ?do_g2=1 thì khung đánh dấu thẻ ẩn, trang không giữ trạng thái thẻ hay bản chép (như cũ)
  ghi('T5.83: không có ?do_g2=1 thì khung thẻ G2 ẩn, không có trạng thái thẻ/bản chép',
    await chay("document.getElementById('the-g2').hidden && window.__laSoDo().theG2 === null && window.__laBanChepG2() === null"));
  ghi(`ui-copy: nơi nhận dữ liệu "${await chu('noi-xu-ly')}" / "${await chu('rieng-tu-giong')}"`,
    (await chu('noi-xu-ly')).includes('chế độ giả') && (await chu('rieng-tu-giong')) === 'Không gửi ra ngoài (chế độ giả).');

  // 1) Lượt 1: nói 1,5 s rồi im → đếm ngược (L-17) → tự chốt sau 1,5 s
  await chay('window.__laDieuKhien.noiGia(1500)');
  ghi('L-17: hiện đếm ngược "Đang chờ bạn nói tiếp…"', await choDen("!document.getElementById('dem-nguoc').hidden", 5));
  const dn = (await soDo()).demNguoc;
  ghi(`L-17: còn ${dn?.conMs} ms (cửa sổ 1500 ms)`, dn && dn.conMs > 0 && dn.conMs <= 1500);
  ghi('ui-copy: đếm ngược "Đang chờ bạn nói tiếp — còn N giây."', /^Đang chờ bạn nói tiếp — còn \d giây\.$/.test(await chu('den-xu-ly')));
  ghi('ui-copy: dùng loa (half-duplex) thì hiện "Đang trả lời…", không hứa nói chen',
    await choDen("document.getElementById('den-xu-ly').textContent === 'Đang trả lời…'", 10));
  ghi('lượt 1 xong', await choDen('window.__laSoDo().dem.xong >= 1', 15));
  ghi(`ui-copy: chi phí "${await chu('den-chi-phi')}"`, (await chu('den-chi-phi')).startsWith('Chi phí tạm tính: 0đ'));
  ghi('L-17: chốt lượt thì ẩn đếm ngược', await chay("document.getElementById('dem-nguoc').hidden"));
  let s = await soDo();
  ghi(`đồng bộ đồng hồ qua ping: offset ${s.dongHo?.offset_ms?.toFixed(2)} ms, rtt ${s.dongHo?.rtt_ms?.toFixed(2)} ms`,
    s.dongHo && Math.abs(s.dongHo.offset_ms) < 50 && s.dongHo.rtt_ms < 50);
  ghi(`kết nối /ws, phiên active cả hai phía (${s.phien}/${s.mayChuPhien})`, s.ketNoi.sanSang && s.phien === 'active' && s.mayChuPhien === 'active');
  // L-13: màn hình giả chỉ đổi mỗi 10 s, nên lúc bắt đầu nói trang trả frame_unchanged thay vì gửi lại byte.
  ghi(`máy chủ xin khung khi bắt đầu nói (${s.dem.khungYeuCau} lần): trang gửi ${s.dem.khungGui} khung, trả unchanged ${s.dem.khungKhongDoi} lần`,
    s.dem.khungYeuCau >= 1 && s.dem.khungGui >= 1 && s.dem.khungKhongDoi + s.dem.khungGui - 1 >= s.dem.khungYeuCau);
  ghi(`gói TTS nhận ${s.dem.ttsNhan}, tts_state ${JSON.stringify(s.dem.ttsState)}`, s.dem.ttsNhan > 20 && s.dem.ttsState.start >= 3 && s.dem.ttsState.end >= 3);
  ghi(`lượt 1 không bị ngắt (biNgat=${s.dem.biNgat})`, s.dem.biNgat === 0);
  const ht = JSON.parse(await chay('JSON.stringify(window.__laHoiThoai())'));
  ghi(`hội thoại hiện chữ hai bên: ${JSON.stringify(ht.slice(0, 2))}`, ht.some((x) => x.startsWith('Bạn nói')) && ht.some((x) => x.startsWith('Trợ lý trả lời')));

  // T5.2: tick "Tôi đang dùng tai nghe" → máy chủ chuyển full-duplex
  await chay("const c = document.getElementById('tai-nghe'); c.checked = true; c.dispatchEvent(new Event('change')); true");
  ghi('T5.2: tai nghe → máy chủ xác nhận nói chen được (audio_device.barge_in)',
    await choDen("window.__laSoDo().dem.json.audio_device >= 1", 3));

  // T5.16 (L-35): bảng tiền từng lượt
  ghi('bảng tiền: lượt 1 có đúng một dòng, cập nhật đè từ "Đang cập nhật" sang "Ước tính"',
    await choDen("(b => b.dongs.filter(d => d.turn === 1).length === 1 && b.dongs.find(d => d.turn === 1).trangThai === 'Ước tính')(window.__laSoDo().bangTien)", 5));
  ghi(`bảng tiền: dòng tổng "${await chu('bt-tong-phien')}" / "${await chu('bt-gio')}"`,
    (await chu('bt-tong-phien')).startsWith('Phiên này: 0,0000 credit · 0đ') && (await chu('bt-gio')) === 'Mức dùng mỗi giờ: chưa đủ số liệu');
  const csvTien = await chay('window.__laCsvTien()');
  ghi('bảng tiền: CSV có tiêu đề cột và dòng lượt 1, không có chữ hội thoại',
    csvTien.startsWith('session_id,turn,model_thuc_te,') && csvTien.split('\n').some((l) => /^s_[0-9a-f]+,1,fake,/.test(l))
    && csvTien.trim().split('\n').pop().startsWith('# Mỗi ô trên trang làm tròn riêng') && !csvTien.includes('câu thử'));
  // ui-copy 13: lượt có request TTS shop → báo đã gửi chữ, đánh dấu dòng tiền (FakeBrain: câu có "giọng shop")
  const xongShop = (await soDo()).dem.xong;
  await chay("document.getElementById('o-chu').value='thử đọc bằng giọng shop'; document.getElementById('form-chu').requestSubmit(); true");
  await choDen(`window.__laSoDo().dem.xong > ${xongShop}`, 10);
  ghi('ui-copy 13: "Đã gửi chữ câu trả lời sang dịch vụ đọc dự phòng của shop." + dòng tiền có data-tts-text-sent',
    await choDen("document.getElementById('thong-bao').textContent === 'Đã gửi chữ câu trả lời sang dịch vụ đọc dự phòng của shop.' && document.querySelectorAll('#bt-bang tr[data-tts-text-sent]').length === 1 && document.querySelector('#bt-bang tr[data-tts-text-sent] td[data-cot=tts]').textContent.endsWith('Đã gửi chữ sang dịch vụ đọc của shop')", 5));
  ghi('T4.39: trang dùng jpeg_quality 0.9 từ welcome.frame', await chay('window.__laSoDo().cauHinh.chatLuongJpeg') === 0.9);
  ghi('T4.73: trang dùng max_edge 1280 mặc định từ welcome.frame', await chay('window.__laSoDo().cauHinh.canhDaiToiDa') === 1280);
  // T5.20: selector ổn định tr[data-session][data-turn] + td[data-cot], ảnh chụp tiền window.__laTien()
  const anh = await chay('JSON.stringify(window.__laTien())');
  const sel = await chay("(() => { const a = window.__laTien(); const tr = document.querySelector(`#bt-bang tr[data-session=\"${a.session_id}\"][data-turn=\"1\"]`); return !!tr && tr.querySelector('td[data-cot=tong]').textContent + '|' + tr.dataset.trangThai; })()");
  ghi(`T5.20: selector dòng tiền ${sel}; ảnh chụp có session_id/rows/tổng máy chủ`,
    typeof sel === 'string' && sel.endsWith('|uoc_tinh') && (j => j.session_id?.startsWith('s_') && j.dongs.some(d => d.turn === 1 && d.session_id === j.session_id && d.last) && 'session' in j.tong)(JSON.parse(anh)));
  // T5.21: "Kiểm con trỏ" với nguồn giả có con trỏ chạy vòng → thấy; không gửi khung nào thêm
  const khungTruocCT = (await soDo()).dem.khungGui;
  await chay("document.getElementById('btn-kiem-con-tro').click(); true");
  ghi(`T5.21: kiểm con trỏ "${await chu('con-tro-chu')}"`, (await chu('con-tro-chu')) === 'Di chuột qua lại trong cửa sổ đang chia sẻ trong 5 giây…');
  ghi('T5.21: nguồn giả có con trỏ → "Phát hiện chuyển động giống con trỏ…"',
    await choDen("document.getElementById('con-tro-chu').textContent.startsWith('Phát hiện chuyển động giống con trỏ.')", 8));
  const ct = (await soDo()).conTro;
  ghi(`T5.21: ${JSON.stringify(ct)}; khung gửi không tăng vì kiểm`, ct?.ketQua === 'thay' && (await soDo()).dem.khungGui - khungTruocCT <= 1);
  // ui-copy mục 11: dòng phiên; smoke tắt inhibit nên phải báo chưa giữ được máy thức (không báo thành công)
  ghi(`mục 11: "${await chu('den-phien')}" / "${await chu('giu-thuc')}"`,
    (await chu('den-phien')) === 'Phiên đang bật — chạy đến khi bạn bấm Dừng phiên.'
    && (await chu('giu-thuc')) === 'Chưa giữ được máy thức. Máy vẫn có thể tự ngủ hoặc tự khóa.');
  // T5.26: kiểm micro và loa trong trang (micro giả 220 Hz bật/tắt mỗi 0,5 s)
  ghi(`T5.26: micro im → "${await chu('tb-mic-chu')}"`, (await soDo()).kiemThietBi.ketQua === 'chua_ro_tieng');
  const xongTruocNoi = (await soDo()).dem.xong;
  await chay('window.__laDieuKhien.noiGia(1500)');
  ghi(`T5.26: tên micro "${await chu('tb-mic')}", vạch mức chạy khi có tiếng`,
    (await chu('tb-mic')) === 'nguồn thử' && await choDen('window.__laSoDo().kiemThietBi.vachPhanTram > 0', 2));
  await ngu(1000);
  const klMic = (await soDo()).kiemThietBi;
  ghi(`T5.26: đánh giá micro khi có tiếng ${JSON.stringify(klMic)} → "${await chu('tb-mic-chu')}"`,
    ['vua', 'hoi_nho', 'qua_to'].includes(klMic.ketQua) && klMic.noiDb > klMic.nenDb);
  await choDen(`window.__laSoDo().dem.xong > ${xongTruocNoi}`, 15);   // chờ lượt nói giả xong rồi mới kiểm tiếp
  const { audioGui: guiTruocAm, ttsNhan: ttsTruocAm } = (await soDo()).dem;
  const ttsStateTruoc = JSON.stringify((await soDo()).dem.ttsState);
  await chay("document.getElementById('btn-am-thu').click(); true");
  const daPhatAm = await choDen("document.getElementById('tb-loa-chu').textContent === 'Đã thử phát hai tiếng “ting”. Bạn có nghe thấy không?' && window.__laSoDo().kiemThietBi.amThu === 1", 3);
  ghi('T5.26: phát âm thử trong trang, không có gói TTS hay tts_state mới', daPhatAm
    && (await soDo()).dem.ttsNhan === ttsTruocAm && JSON.stringify((await soDo()).dem.ttsState) === ttsStateTruoc);
  await ngu(1200);
  ghi(`T5.26: micro gửi tiếp sau âm thử (${guiTruocAm} → ${(await soDo()).dem.audioGui})`, (await soDo()).dem.audioGui > guiTruocAm + 20);
  // T5.91 M2: nút Cài đặt ở header hiện theo panel, bấm thì mở panel trong cùng trang (không đổi URL)
  const urlTruoc = await chay('location.href');
  await chay("document.getElementById('cai-dat').open = false; document.getElementById('btn-cai-dat').click(); true");
  ghi('T5.91: nút Cài đặt ở header mở panel #cai-dat, không đổi URL',
    await chay("!document.getElementById('btn-cai-dat').hidden && document.getElementById('cai-dat').open && document.activeElement === document.querySelector('#cai-dat > summary')")
    && (await chay('location.href')) === urlTruoc);
  // T5.91 M2: bố cục artboard 1: hội thoại bên trái, điều khiển/xem trước/micro bên phải khi màn đủ rộng
  const boCuc = JSON.parse(await chay(`JSON.stringify((() => {
    const r = (sel) => document.querySelector(sel).getBoundingClientRect();
    return { rong: innerWidth, trai: r('.cot-chinh').left, phai: r('.cot-phu').left, trenTrai: r('.cot-chinh').top, trenPhai: r('.cot-phu').top,
      xemTruoc: !!document.querySelector('.cot-phu #khung-xem-truoc #xem-truoc'), dieuKhien: !!document.querySelector('.cot-phu #vung-dieu-khien'),
      micro: !!document.querySelector('.cot-phu #kiem-tb'), hoiThoai: !!document.querySelector('.cot-chinh #hoi-thoai') };
  })())`));
  ghi(`T5.91: bố cục hai cột (cửa sổ ${boCuc.rong}px: trái ${Math.round(boCuc.trai)}, phải ${Math.round(boCuc.phai)})`,
    boCuc.xemTruoc && boCuc.dieuKhien && boCuc.micro && boCuc.hoiThoai
    && (boCuc.rong < 900 ? boCuc.trenPhai > boCuc.trenTrai : boCuc.phai > boCuc.trai && Math.abs(boCuc.trenPhai - boCuc.trenTrai) < 2));
  // la-po R08 (la-voice 19842c2): câu riêng tư giọng trong Cài đặt lấy theo chuỗi giọng thật (ở đây: chế độ giả)
  ghi(`R08: riêng tư giọng trong Cài đặt "${await chu('cd-rieng-tu-giong')}"`,
    (await chu('cd-rieng-tu-giong')).includes('chế độ giả') && !(await chu('cd-rieng-tu-giong')).includes('ShopAIKey'));
  // T5.24: Cài đặt qua /ws, lưu file tạm (0600), giữ máy thức bằng lệnh giả
  ghi('T5.24: mục Cài đặt hiện, giọng giả từ voice, tự quan sát/nhớ theo cấu hình',
    await chay("!document.getElementById('cai-dat').hidden && document.getElementById('cd-giong').options.length === 3 && document.getElementById('cd-quan-sat').textContent === 'Đã sẵn sàng. Dùng nút riêng để bật hoặc tắt.'"));
  await chay(`(() => { document.getElementById('cd-giong').value = 'Hải Đăng'; document.getElementById('cd-lenh-noi').checked = true;
    document.querySelector('input[name=cd-giu-thuc][value="idle+suspend"]').checked = true; document.getElementById('cd-luu').click(); return true; })()`);
  ghi(`T5.24: lưu "${await chu('cd-thong-bao')}"`, await choDen("document.getElementById('cd-thong-bao').textContent === 'Đã lưu cài đặt.'", 5));
  ghi(`T5.24: đổi chế độ lúc chạy → "${await chu('giu-thuc')}"`,
    await choDen("document.getElementById('giu-thuc').textContent.startsWith('Đang giữ máy thức trong lúc phiên bật. Ngăn máy tự ngủ hoặc tự khóa')", 5));
  // T4.88: chọn model lượt thường; danh sách và tiền ước tính từ máy chủ (FakeBrain), Haiku 5.5 mờ vì thiếu key
  ghi(`T4.88: ô chọn model ${await chay("JSON.stringify([...document.getElementById('cd-model').options].map((o) => o.text + (o.disabled ? ' [mờ]' : '')))")}`,
    await chay("(o => o.length === 4 && o[2].text === 'Sonnet 5.5 — khoảng 19đ/lượt' && o[3].disabled && o[3].text.includes('chưa có khóa truy cập'))([...document.getElementById('cd-model').options])"));
  await chay("document.getElementById('cd-model').value = 'claude-sonnet-5-5'; document.getElementById('cd-luu').click(); true");
  ghi('T4.88: lưu model Sonnet 5.5 → "Theo cài đặt: Sonnet 5.5 — khoảng 19đ/lượt"',
    await choDen("document.getElementById('cd-thong-bao').textContent === 'Đã lưu cài đặt.' && document.getElementById('cd-model-chu').textContent === 'Theo cài đặt: Sonnet 5.5 — khoảng 19đ/lượt'", 5));
  // T5.44: thanh trạng thái hiện model lượt thường đang dùng (theo cài đặt máy chủ vừa lưu)
  ghi(`T5.44: mục Model "${await chu('den-model')}"`, await choDen("document.getElementById('den-model').textContent === 'Theo cài đặt: Sonnet 5.5'", 3));
  const fileCd = JSON.parse(readFileSync(join(thuMucCfg, 'settings.json'), 'utf8'));
  ghi(`T5.24: file ${JSON.stringify(fileCd)} quyền ${(statSync(join(thuMucCfg, 'settings.json')).mode & 0o777).toString(8)}`,
    (statSync(join(thuMucCfg, 'settings.json')).mode & 0o777) === 0o600 && fileCd.values.tts_voice === 'Hải Đăng' && fileCd.values.inhibit === 'idle+suspend' && fileCd.values.voice_commands === true
    && fileCd.values.light_model === 'claude-sonnet-5-5');

  // 2) Lượt 2 gửi ngay bằng Enter (L-17), rồi nói chen khi loa đang kêu
  await chay('window.__laDieuKhien.noiGia(1200)');
  await choDen("!document.getElementById('dem-nguoc').hidden", 5);
  const tEnter = Date.now();
  await chay("document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); true");
  ghi('Enter: gửi turn_commit, lượt chốt ngay (không chờ hết 1,5 s)',
    await choDen("window.__laSoDo().dem.guiNgay >= 1 && document.getElementById('dem-nguoc').hidden", 1) && Date.now() - tEnter < 1000);
  ghi('lượt 2: loa bắt đầu kêu', await choDen('window.__laSoDo().loaDangKeu', 15));
  ghi('ui-copy: tai nghe → "Đang trả lời — bạn có thể nói chen."',
    await choDen("document.getElementById('den-xu-ly').textContent === 'Đang trả lời — bạn có thể nói chen.'", 5));
  await ngu(800);
  const tChen = Date.now();
  await chay('window.__laDieuKhien.noiGia(1000)');
  ghi('nói chen: có tts_stop', await choDen(`window.__laSoDo().dem.ttsStop >= 1 && !window.__laSoDo().loaDangKeu`, 5));
  // R10 / review la-voice M3: tai nghe + tts_stop barge_in đúng lượt đang nói → dải "Bạn vừa nói chen" (khi người dùng còn nói)
  ghi(`T5.91: dải sau nói chen: "${await chu('dai-tieu-de')}" — "${await chu('dai-mo-ta')}"`,
    await choDen("document.getElementById('dai-tieu-de').textContent === 'Bạn vừa nói chen' && document.getElementById('dai-mo-ta').textContent === 'Đã ngừng câu trả lời trước. Bạn cứ nói tiếp.'", 2));
  const msChen = Date.now() - tChen;
  ghi(`nói chen: loa im sau ${msChen} ms kể từ lúc bắt đầu nói (gồm 300 ms VAD giả, đo theo vòng hỏi 100 ms) ≤ 500 ms`, msChen <= 500);
  ghi('nói chen: assistant_done bị ngắt', await choDen('window.__laSoDo().dem.biNgat >= 1', 5));
  const dl = (await soDo()).dem.dungLoaMs;
  ghi(`T5.2: nhận tts_stop → dừng mọi nguồn âm + gửi tts_state stopped: ${dl.join(', ')} ms (≤ 50 ms)`, dl.length >= 1 && Math.max(...dl) <= 50);
  s = await soDo();
  ghi(`trang báo tts_state stopped (${s.dem.ttsState.stopped ?? 0})`, (s.dem.ttsState.stopped ?? 0) >= 1);
  await choDen('window.__laSoDo().dem.xong >= 3', 15);   // chờ lượt 3 (câu nói chen) trả lời xong
  const giayChay = (Date.now() - t0) / 1000;
  s = await soDo();
  ghi(`micro gửi ${s.dem.audioGui} gói ≈ 50/s trong ${giayChay.toFixed(0)} s`, Math.abs(s.dem.audioGui / giayChay - 50) < 5);

  // 2b) assistant_done có failed_segs (TTS hỏng): giữ chữ đã stream, hiện câu ui-copy
  const xongTruoc = (await soDo()).dem.xong;
  await chay("document.getElementById('o-chu').value='thử lỗi giọng'; document.getElementById('form-chu').requestSubmit(); true");
  ghi('failed_segs: có assistant_done', await choDen(`window.__laSoDo().dem.xong > ${xongTruoc}`, 15));
  const htLoi = JSON.parse(await chay('JSON.stringify(window.__laHoiThoai())'));
  ghi(`failed_segs: giữ chữ trả lời để đọc ("${htLoi.at(-1)?.slice(0, 40)}…") và báo "${await chu('thong-bao')}"`,
    htLoi.at(-1)?.includes('Đây là câu trả lời giả') && (await chu('thong-bao')) === 'Chưa phát được giọng đọc. Bạn vẫn có thể đọc câu trả lời bên dưới.');

  // 3) Esc: chỉ huỷ câu trả lời, phiên vẫn chạy
  await chay("window.__laDieuKhien.datTamNghe(true, true); true");
  await ngu(1500);
  const truocEsc = await soDo();
  await chay("document.getElementById('o-chu').value='nghĩ kỹ giúp mình'; document.getElementById('form-chu').requestSubmit(); true");
  // L-36/T4.33: model nặng tạm là Haiku → không ghi "Đang nghĩ kỹ…"; chữ về model lấy từ notice thinking_deep
  ghi('L-36: lượt nghĩ kỹ hiện notice "Đang xử lý bằng model nhanh (Haiku). Sonnet đang tạm ngừng.", không nhận là Sonnet',
    await choDen("document.getElementById('thong-bao').textContent === 'Đang xử lý bằng model nhanh (Haiku). Sonnet đang tạm ngừng.' && !document.body.textContent.includes('Đang nghĩ kỹ')", 5));
  ghi('text_in: loa bắt đầu kêu', await choDen('window.__laSoDo().loaDangKeu', 10));
  await chay("document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); true");
  ghi(`ui-copy: Esc "${await chu('den-xu-ly')}"`, (await chu('den-xu-ly')) === 'Đã hủy câu trả lời');
  ghi('Esc: máy chủ trả tts_stop', await choDen(`window.__laSoDo().dem.ttsStop > ${truocEsc.dem.ttsStop}`, 5));
  s = await soDo();
  ghi(`Esc không dừng phiên (phiên ${s.phien}/${s.mayChuPhien}, micro mở ${s.micro.dangMo}, chia sẻ ${s.manHinh.dangChiaSe})`,
    s.phien === 'active' && s.mayChuPhien === 'active' && s.micro.dangMo && s.manHinh.dangChiaSe && !s.loaDangKeu);
  // T4.58: bấm đúng nút "Hủy câu trả lời" (L-10): chỉ hủy lượt, phiên/micro/chia sẻ giữ nguyên
  const truocNutHuy = await soDo();
  await chay("document.getElementById('o-chu').value='kể dài'; document.getElementById('form-chu').requestSubmit(); true");
  ghi('nút Hủy: loa bắt đầu kêu', await choDen('window.__laSoDo().loaDangKeu', 10));
  ghi('nút "Hủy câu trả lời" đang bật khi trợ lý trả lời', !(await chay("document.getElementById('btn-dung-tra-loi').disabled")));
  await chay("document.getElementById('btn-dung-tra-loi').click(); true");
  ghi('nút Hủy: "Đã hủy câu trả lời", máy chủ trả tts_stop',
    await choDen(`document.getElementById('den-xu-ly').textContent === 'Đã hủy câu trả lời' && window.__laSoDo().dem.ttsStop > ${truocNutHuy.dem.ttsStop}`, 5));
  s = await soDo();
  ghi(`nút Hủy không dừng phiên (phiên ${s.phien}/${s.mayChuPhien}, micro mở ${s.micro.dangMo}, chia sẻ ${s.manHinh.dangChiaSe}, loa ${s.loaDangKeu})`,
    s.phien === 'active' && s.mayChuPhien === 'active' && s.micro.dangMo && s.manHinh.dangChiaSe && !s.loaDangKeu);
  await chay("window.__laDieuKhien.datTamNghe(false, true); true");

  // T5.91 M3: dải trạng thái lượt (artboard 2, ui-copy 26). Cấu hình smoke: half_duplex (dùng loa), chốt câu 1,5 s.
  const dai = async () => JSON.parse(await chay(`JSON.stringify((d => ({ an: d.hidden, sac: d.dataset.sac,
    tieuDe: document.getElementById('dai-tieu-de').textContent, moTa: document.getElementById('dai-mo-ta').textContent,
    nut: document.getElementById('dai-nut').hidden ? null : document.getElementById('dai-nut').textContent }))(document.getElementById('dai-trang-thai')))`));
  const coNghe = await choDen("document.getElementById('dai-tieu-de').textContent === 'Đang nghe' && !window.__laSoDo().loaDangKeu", 10);
  const dNghe = await dai();
  ghi(`T5.91: dải "${dNghe.tieuDe}" — "${dNghe.moTa}"`, coNghe && !dNghe.an && dNghe.sac === 'nghe' && dNghe.nut === null
    && dNghe.moTa === 'Nói xong, im khoảng 1,5 giây để gửi. Muốn gửi sớm, bấm Gửi ngay.');
  await chay("document.getElementById('btn-tam-nghe').click(); true");
  const coTam = await choDen("document.getElementById('dai-tieu-de').textContent === 'Đã tạm dừng nghe'", 3);
  const dTam = await dai();
  await chay("document.getElementById('dai-nut').click(); true");
  ghi(`T5.91: dải "${dTam.tieuDe}" — "${dTam.moTa}", nút "${dTam.nut}" bật lại nghe`, coTam && dTam.sac === 'tam'
    && dTam.moTa === 'Lời nói lúc này không thành câu hỏi. Phiên vẫn bật.' && dTam.nut === 'Tiếp tục nghe'
    && await choDen("document.getElementById('btn-tam-nghe').textContent === 'Tạm dừng nghe' && document.getElementById('dai-tieu-de').textContent === 'Đang nghe'", 3));
  // Đang nói: thử cả dùng loa (la-po R01: ô Nghe "Tạm nghỉ khi trợ lý nói") và tai nghe (nói chen), rồi trả lại tai nghe
  const datTaiNghe = async (bat) => {
    await chay(`((c) => { c.checked = ${bat}; c.dispatchEvent(new Event('change')); return true; })(document.getElementById('tai-nghe'))`);
    return choDen(`window.__laSoDo().tinhNang.barge_in === ${bat}`, 5);
  };
  for (const [taiNghe, moTa, nghe] of [[false, 'Bấm Hủy câu trả lời hoặc Esc để ngừng lời này.', 'Tạm nghỉ khi trợ lý nói'],
    [true, 'Bạn có thể nói chen, hoặc bấm Hủy câu trả lời hay Esc.', 'Đang nghe']]) {
    const daDoi = await datTaiNghe(taiNghe);
    await choDen("!window.__laSoDo().loaDangKeu && document.getElementById('dai-tieu-de').textContent === 'Đang nghe'", 10);
    await chay("document.getElementById('o-chu').value = 'kể dài'; document.getElementById('form-chu').requestSubmit(); true");
    const coNoi = await choDen("document.getElementById('dai-tieu-de').textContent === 'Đang nói'", 10);
    const dNoi = await dai();
    const ngheKhiNoi = await chu('den-nghe');
    ghi(`T5.91: dải "${dNoi.tieuDe}" (${taiNghe ? 'tai nghe' : 'loa'}) — "${dNoi.moTa}"; ô Nghe "${ngheKhiNoi}"`, daDoi && coNoi && dNoi.sac === 'noi'
      && dNoi.moTa === moTa && dNoi.nut === 'Hủy câu trả lời' && ngheKhiNoi === nghe);
    await chay("document.getElementById('dai-nut').click(); true");
    ghi(`T5.91: nút Hủy câu trả lời trong dải (${taiNghe ? 'tai nghe' : 'loa'}) gọi đúng hàm Hủy, không dừng phiên`,
      await choDen("document.getElementById('den-xu-ly').textContent === 'Đã hủy câu trả lời' && window.__laSoDo().mayChuPhien === 'active'", 5)
      && await choDen("document.getElementById('den-nghe').textContent === 'Đang nghe'", 5));
  }

  // la-po audit 2fd0b6e: micro bị đóng, lần mở lại đầu lỗi → "Micro chưa sẵn sàng", phiên vẫn bật; mở lại được → "Đang nghe"
  const daGiaLap = await chay('window.__laDieuKhien.giaLapMatMicro(1)');
  const matMic = daGiaLap === true && await choDen("document.getElementById('dai-tieu-de').textContent === 'Micro chưa sẵn sàng.' && document.getElementById('den-nghe').textContent === 'Micro chưa sẵn sàng'", 3);
  const dMat = await dai();
  const phienKhiMat = (await soDo()).mayChuPhien;
  ghi(`mất micro, mở lại lỗi → dải "${dMat.tieuDe} ${dMat.moTa}", ô Nghe "${await chu('den-nghe')}", phiên ${phienKhiMat}`,
    matMic && dMat.sac === 'canh-bao' && dMat.moTa === 'Đang thử mở lại; phiên vẫn bật.' && phienKhiMat === 'active');
  ghi('mở lại micro được → dải và ô Nghe về "Đang nghe", micro mở',
    await choDen("document.getElementById('dai-tieu-de').textContent === 'Đang nghe' && document.getElementById('den-nghe').textContent === 'Đang nghe' && window.__laSoDo().micro.dangMo", 8));

  // T5.4: phím tắt GNOME qua bin/la-ctl → controls by "shortcut" → trang đổi trạng thái
  ghi(`la-ctl listen pause: "${laCtl('listen', 'pause')}"`, true);
  ghi('phím tắt: trang hiện "Đã tạm dừng nghe", nút "Tiếp tục nghe"',
    await choDen("document.getElementById('den-nghe').textContent === 'Đã tạm dừng nghe' && document.getElementById('btn-tam-nghe').textContent === 'Tiếp tục nghe'", 3));
  laCtl('listen', 'resume');
  ghi('phím tắt: tiếp tục nghe', await choDen("document.getElementById('den-nghe').textContent === 'Đang nghe'", 3));
  laCtl('vision', 'toggle');
  ghi('phím tắt: tạm dừng nhìn', await choDen("document.getElementById('den-nhin').textContent === 'Đã tạm dừng nhìn'", 3));
  laCtl('vision', 'toggle');
  laCtl('rechoose');
  ghi(`phím tắt rechoose: "${await chu('thong-bao')}" + nút được làm nổi`,
    await choDen("document.getElementById('btn-chia-se').classList.contains('nhac')", 3)
    && (await chu('thong-bao')).startsWith('Bấm “Chọn lại cửa sổ”'));

  // T5.6: tự quan sát (brain giả: xin khung observe rồi reset; không LLM/TTS)
  ghi(`tự quan sát: nút hiện khi available, chữ "${await chu('quan-sat-chu')}"`,
    !(await chay("document.getElementById('btn-quan-sat').hidden")) && (await chu('quan-sat-chu')) === 'Tự quan sát đang tắt.');
  await chay("document.getElementById('btn-quan-sat').click(); true");
  ghi('tự quan sát: brain xác nhận bật, ngưỡng lấy từ config', await choDen("window.__laSoDo().quanSat.enabled && window.__laSoDo().quanSat.change_bp_min === 300", 3)
    && (await chu('quan-sat-chu')) === 'Đã bật tự quan sát cho cửa sổ đang chia sẻ.');
  // màn hình giả đổi cảnh mỗi 10 s; sau khi ổn định ≥2 s trang gửi candidate
  ghi('tự quan sát: có candidate → máy chủ xin khung observe → observe_reset',
    await choDen("(d => d.qsUngVien >= 1 && d.qsYeuCau >= 1 && d.qsReset >= 1)(window.__laSoDo().dem)", 25));
  ghi(`tự quan sát: metadata của trang khớp ở máy chủ (observe_reset reason "${(await soDo()).dem.qsResetLyDo}")`,
    (await soDo()).dem.qsResetLyDo === 'handled');
  // T5.86: lần trả lời observe đầu tiên khớp bộ ba lập neo vào đúng khung trả lời; khung mới thì lần lập neo trả 0/0
  const tl = (await soDo()).dem.qsTraLoi;
  ghi(`T5.86: trả lời observe mang candidate_ref ${JSON.stringify(tl?.candidate_ref)}, đổi ${tl?.candidate_change_bp}/${tl?.candidate_tile_max_bp} bp (${tl?.khongDoi ? 'unchanged' : 'khung mới'})`,
    !!tl && JSON.stringify(tl.candidate_ref) === JSON.stringify({ seq: tl.frame_seq, source_epoch: tl.source_epoch, baseline_id: tl.baseline_id, revision: tl.revision })
    && [tl.candidate_change_bp, tl.candidate_tile_max_bp].every((v) => Number.isInteger(v) && v >= 0 && v <= 10000)
    && (tl.khongDoi || (tl.candidate_change_bp === 0 && tl.candidate_tile_max_bp === 0)));
  const qsd = (await soDo()).quanSat;
  ghi(`tự quan sát: sau reset lập mốc mới (baseline_id ${qsd.baseline_id}, revision ${qsd.revision})`, qsd.boMo === null && qsd.revision === 0);
  await chay("document.getElementById('btn-quan-sat').click(); true");
  ghi('tự quan sát: tắt lại', await choDen("!window.__laSoDo().quanSat.enabled && document.getElementById('quan-sat-chu').textContent === 'Tự quan sát đang tắt.'", 3));

  // T5.12: ghi nhớ qua các buổi (kho giả trong RAM, không LLM/TTS)
  await chay("document.getElementById('ghi-nho').open = true; true");
  ghi('ghi nhớ: mục hiện khi available, hồ sơ chưa có ghi chú',
    await choDen("!document.getElementById('ghi-nho').hidden && document.getElementById('gn-ds').textContent === 'Chưa có ghi chú cho hồ sơ này.'", 3));
  await chay("document.getElementById('gn-tom-tat').click(); true");
  ghi('ghi nhớ: có bản nháp "Chưa lưu"; đang tắt thì không lưu được',
    await choDen("!document.getElementById('gn-form').hidden && document.getElementById('gn-form-nhan').textContent === 'Nháp tóm tắt' && document.getElementById('gn-form-nhan-phu').textContent === 'Chưa lưu'", 3)
    && await chay("document.getElementById('gn-luu').disabled") && (await chu('gn-luu-ly-do')) === 'Bật ghi nhớ cho hồ sơ Chung để lưu bản nháp.');
  await chay("document.getElementById('gn-bat').click(); true");
  ghi('ghi nhớ: bật cho hồ sơ này', await choDen("document.getElementById('gn-bat').textContent === 'Ghi nhớ cho hồ sơ Chung: Bật' && document.getElementById('gn-thong-bao').textContent === 'Đã bật ghi nhớ cho hồ sơ Chung.'", 3));
  const HTML_DOC = '<img src=x onerror=alert(1)>Sửa lỗi';
  // bật xong thì nháp cũ mang epoch cũ: brain từ chối (conflict); tóm tắt lại để có nháp mới rồi lưu
  await chay("document.getElementById('gn-tom-tat').click(); true");
  await choDen("document.getElementById('gn-form-nhan-phu').textContent === 'Chưa lưu' && !document.getElementById('gn-luu').disabled", 3);
  await chay(`(() => { const t = document.getElementById('gn-title'); t.value = ${JSON.stringify(HTML_DOC)}; t.dispatchEvent(new Event('input', { bubbles: true }));
    document.getElementById('gn-next').value = 'Chạy pytest'; document.getElementById('gn-luu').click(); return true; })()`);
  ghi(`ghi nhớ: lưu xong "${await chu('gn-thong-bao')}"`, await choDen("document.getElementById('gn-thong-bao').textContent.startsWith('Đã lưu ghi chú cho hồ sơ')", 3));
  ghi('ghi nhớ: danh sách có 1 bản, tiêu đề hiện nguyên chữ (không chạy HTML)',
    await choDen(`document.querySelectorAll('#gn-ds li[data-id]').length === 1 && document.querySelector('#gn-ds li b').textContent === ${JSON.stringify(HTML_DOC)} && !document.querySelector('#ghi-nho img')`, 3));
  await chay("[...document.querySelectorAll('#gn-ds li button')].find(b => b.textContent === 'Xem / sửa').click(); true");
  ghi('ghi nhớ: Xem / sửa mở "Bản đã lưu" đúng nội dung', await choDen("document.getElementById('gn-form-nhan').textContent === 'Bản đã lưu' && document.getElementById('gn-next').value === 'Chạy pytest'", 3));
  await chay("const n = document.getElementById('gn-next'); n.value = 'Chạy lại toàn bộ test'; n.dispatchEvent(new Event('input', { bubbles: true })); true");
  ghi('ghi nhớ: sửa thì hiện "Chưa lưu thay đổi"', (await chu('gn-form-nhan-phu')) === 'Chưa lưu thay đổi');
  await chay("document.getElementById('gn-luu').click(); true");
  ghi('ghi nhớ: Sửa rồi lưu (revision mới)', await choDen("document.getElementById('gn-form').hidden && document.getElementById('gn-thong-bao').textContent.startsWith('Đã lưu')", 3));
  await chay("document.getElementById('gn-nhac').click(); true");
  ghi('ghi nhớ: "Lần trước mình dừng ở đâu?" nhắc từ ghi chú, không gọi model',
    await choDen("document.getElementById('gn-xem').textContent.includes('Bước tiếp theo: Chạy lại toàn bộ test')", 3));
  await chay("document.getElementById('gn-xoa-het').click(); true");
  await choDen("!document.getElementById('gn-xac-nhan').hidden", 3);
  ghi(`ghi nhớ: hỏi xác nhận "${await chu('gn-xac-nhan-chu')}" / nút "${await chu('gn-xac-nhan-co')}"`,
    (await chu('gn-xac-nhan-chu')) === 'Xóa 1 ghi chú của hồ sơ Chung? Các hồ sơ khác được giữ nguyên.' && (await chu('gn-xac-nhan-co')) === 'Xóa 1 ghi chú');
  await chay("document.getElementById('gn-xac-nhan-co').click(); true");
  const daXoa = await choDen("document.getElementById('gn-thong-bao').textContent === 'Đã xóa 1 ghi chú của hồ sơ Chung.' && document.getElementById('gn-ds').textContent === 'Chưa có ghi chú cho hồ sơ này.'", 3);
  ghi(`ghi nhớ: xóa xong "${await chu('gn-thong-bao')}"`, daXoa);

  // ---------- L-34 / T5.17: phiên chạy liên tục ----------
  // (a) tab nền: mở tab khác; micro, ping và một lượt hỏi đáp vẫn chạy
  const tabKhac = await ff.taoTab();
  await ff.kichHoat(tabKhac);
  ghi('L-34: trang Live Assistant chuyển sang nền', await choDen("document.visibilityState === 'hidden'", 3));
  const nen0 = await soDo();
  await chay("document.getElementById('o-chu').value='hỏi lúc tab nền'; document.getElementById('form-chu').requestSubmit(); true");
  await ngu(12000);
  const nen1 = await soDo();
  const goiNen = (nen1.dem.audioGui - nen0.dem.audioGui) / 12;
  ghi(`L-34 tab nền: micro ${goiNen.toFixed(1)} gói/s (≈50), pong ${nen1.dem.json.pong - nen0.dem.json.pong} lần trong 12 s, lượt xong ${nen1.dem.xong - nen0.dem.xong}`,
    goiNen > 45 && nen1.dem.json.pong - nen0.dem.json.pong >= 2 && nen1.dem.xong > nen0.dem.xong);
  await ff.kichHoat(ff.ctx);
  await choDen("document.visibilityState === 'visible'", 3);

  // (b) T5.44: tới 80% trần tiền ngày: cảnh báo hiện cố định ở thanh trạng thái (không chỉ dòng thông báo thoáng qua)
  await chay("document.getElementById('o-chu').value='giả lập gần trần'; document.getElementById('form-chu').requestSubmit(); true");
  ghi(`T5.44 80%: "${await chu('den-tran-tien')}" · "${await chu('den-chi-phi')}"`,
    await choDen("(e => !e.hidden && e.textContent === 'Đã tới mức cảnh báo chi phí. Phiên vẫn bật.')(document.getElementById('den-tran-tien'))", 3)
    && (await chu('den-chi-phi')).includes('Chi phí hôm nay: 16.000đ / 20.000đ') && await choDen("document.getElementById('thong-bao').textContent === 'Đã tới mức cảnh báo chi phí. Phiên vẫn bật.'", 3));
  // chạm trần tiền: chỉ ngừng gọi API trả tiền, phiên vẫn bật
  await chay("document.getElementById('o-chu').value='giả lập hết tiền'; document.getElementById('form-chu').requestSubmit(); true");
  await choDen("document.getElementById('den-xu-ly').textContent === 'Phiên vẫn bật — đã chạm trần tiền hôm nay, tạm ngừng trả lời.'", 3);
  ghi(`T5.44 chạm trần: "${await chu('den-tran-tien')}" · "${await chu('den-chi-phi')}" · gợi ý "${await chu('soan-nen')}"`,
    await choDen("(e => !e.hidden && e.textContent === 'Đã chạm trần tiền. Phiên vẫn bật nhưng chưa thể trả lời.')(document.getElementById('den-tran-tien'))", 3)
    && (await chu('den-chi-phi')).includes('Chi phí hôm nay: 20.000đ / 20.000đ') && (await chu('soan-nen')).includes('Không có cuộc gọi API trả tiền mới.'));
  const a0 = (await soDo()).dem.audioGui;
  await ngu(1000);
  const sauTran = await soDo();
  ghi('L-34 chạm trần tiền: phiên vẫn bật, micro vẫn gửi', sauTran.phien === 'active' && sauTran.micro.dangMo && sauTran.dem.audioGui > a0 + 30);
  // L-47: lúc chạm trần, câu báo 0đ vẫn phát bằng giọng trong máy; cảnh báo vẫn giữ sau lượt đó
  const { start: start47 = 0, end: end47 = 0 } = sauTran.dem.ttsState;
  await chay("document.getElementById('o-chu').value='hỏi lúc hết tiền'; document.getElementById('form-chu').requestSubmit(); true");
  ghi(`L-47 chạm trần: vẫn phát tiếng câu báo (tts_state ${JSON.stringify((await soDo()).dem.ttsState)}), cảnh báo giữ nguyên`,
    await choDen(`(s => (s.start ?? 0) > ${start47} && (s.end ?? 0) > ${end47})(window.__laSoDo().dem.ttsState)`, 10)
    && await choDen("[...document.querySelectorAll('#hoi-thoai li')].some((li) => li.textContent.includes('Đã chạm trần tiền hôm nay. Chưa thể trả lời câu hỏi mới.'))", 3)
    && await choDen("window.__laSoDo().tranTien === 'cham' && !document.getElementById('den-tran-tien').hidden", 3));
  // Tiền về dưới 80% (ngày mới): cảnh báo tự ẩn
  await chay("document.getElementById('o-chu').value='giả lập đặt lại tiền'; document.getElementById('form-chu').requestSubmit(); true");
  ghi('T5.44: tiền về 0 thì cảnh báo trần ẩn', await choDen("document.getElementById('den-tran-tien').hidden && window.__laSoDo().tranTien === null", 3));

  // (c) chia sẻ bị đóng: nhắc chọn lại (getDisplayMedia cần người bấm), phiên vẫn nghe
  await chay("window.__laDieuKhien.giaLapDongChiaSe(); true");
  ghi(`L-34 chia sẻ bị đóng: nhắc "${await chu('thong-bao')}", nút được làm nổi, phiên vẫn bật`,
    await choDen("document.getElementById('btn-chia-se').classList.contains('nhac') && document.title.startsWith('⚠')", 3)
    && (await soDo()).phien === 'active');
  await chay("document.getElementById('btn-chia-se').click(); true");    // nguồn giả: chọn lại được ngay
  await choDen("window.__laSoDo().manHinh.dangChiaSe", 5);

  // (d) máy chủ khởi động lại giữa phiên: tự nối lại; phiên cũ mất thì tự mở phiên mới cùng nghe/nhìn
  const truocRestart = await soDo();
  const luotCuMax = Math.max(...JSON.parse(await chay('JSON.stringify(window.__laTien().dongs.map((d) => d.turn))')));
  const loiTruocRestart = loiTrang.length;
  may.kill('SIGTERM');
  await new Promise((r) => may.once('exit', r));
  ghi('L-34: thấy mất kết nối', await choDen("document.getElementById('den-ket-noi').textContent.startsWith('Mất kết nối')", 20));
  may = khoiDongMay();
  await choMay();
  ghi('L-34: tự kết nối lại sau khi máy chủ khởi động lại', await choDen("document.getElementById('den-ket-noi').textContent.startsWith('Phiên mới — phiên trước không còn để nối lại.')", 20));
  locLoiWs(loiTrang, loiTruocRestart, laLoiWs, 'khởi động lại máy chủ', loiBoQua);
  const sauRestart = await soDo();
  ghi(`L-34: phiên mới tự bật với cùng nghe/nhìn (máy chủ: ${sauRestart.mayChuPhien}, micro ${sauRestart.micro.dangMo}, chia sẻ ${sauRestart.manHinh.dangChiaSe})`,
    sauRestart.phien === 'active' && sauRestart.mayChuPhien === 'active' && sauRestart.micro.dangMo && sauRestart.manHinh.dangChiaSe
    && JSON.parse(await chay('JSON.stringify(window.__laHoiThoai())')).includes('Phiên mới'));
  ghi('bảng tiền: sau khi máy chủ khởi động lại có vạch "Phiên mới", dòng cũ giữ nguyên',
    await chay("[...document.querySelectorAll('#bt-bang td.vach')].some(td => td.textContent === 'Phiên mới') && document.querySelectorAll('#bt-bang tbody tr[data-turn]').length >= 4"));
  const xongTruoc2 = sauRestart.dem.xong;
  const startTruoc2 = sauRestart.dem.ttsState.start ?? 0, endTruoc2 = sauRestart.dem.ttsState.end ?? 0;
  await chay("document.getElementById('o-chu').value='sau khi khởi động lại'; document.getElementById('form-chu').requestSubmit(); true");
  ghi('L-34: hỏi đáp tiếp được sau khi nối lại', await choDen(`window.__laSoDo().dem.xong > ${xongTruoc2}`, 15));
  // Lỗi soak 3: phiên mới đếm lượt lại từ 1 (≤ lượt cũ lớn nhất) mà Player còn giữ mốc phiên cũ nên bỏ hết audio.
  const luotMoi = JSON.parse(await chay('JSON.stringify(window.__laTien().dongs.filter((d) => d.session_id === window.__laTien().session_id).map((d) => d.turn))'));
  const ttsSau = (await soDo()).dem.ttsState;
  ghi(`L-34: phiên mới lượt ${luotMoi} (≤ lượt cũ lớn nhất ${luotCuMax}) vẫn phát tiếng: start ${startTruoc2}→${ttsSau.start}, end ${endTruoc2}→${ttsSau.end}`,
    luotMoi.length > 0 && Math.min(...luotMoi) <= luotCuMax && await choDen(`(s => (s.start ?? 0) > ${startTruoc2} && (s.end ?? 0) > ${endTruoc2})(window.__laSoDo().dem.ttsState)`, 10));
  ghi(`L-34: micro vẫn gửi sau nối lại (${truocRestart.dem.audioGui} → ${(await soDo()).dem.audioGui})`, (await soDo()).dem.audioGui > truocRestart.dem.audioGui + 50);

  // T5.24: cài đặt còn sau khi máy chủ khởi động lại; "Về mặc định" bỏ hết ghi đè
  const cdSau = (await soDo()).caiDat;
  ghi(`T5.24: sau khởi động lại vẫn dùng cài đặt đã lưu ${JSON.stringify(cdSau?.values)}`,
    cdSau?.values.tts_voice === 'Hải Đăng' && cdSau?.values.inhibit === 'idle+suspend' && cdSau?.applied?.tts_voice === 'now');
  await chay("document.getElementById('cd-mac-dinh').click(); true");
  ghi('T5.24: về mặc định → không giữ máy thức (cấu hình smoke inhibit=false)',
    await choDen("document.getElementById('cd-thong-bao').textContent === 'Đã lưu cài đặt.' && document.getElementById('giu-thuc').textContent.startsWith('Chưa giữ được máy thức') && window.__laSoDo().caiDat.overridden.length === 0", 5));

  // T5.92/T5.93: Nghe thử (voice giả theo voice.md mục 17): "Đang chuẩn bị mẫu…" → "Đang phát mẫu…" khi tts_start preview
  // → xoá chữ khi tts_end preview; lượt nghe thử không vào hội thoại hay bảng tiền. Tiền ngày hiện từ tin cost.
  await choDen("!window.__laSoDo().loaDangKeu && document.getElementById('den-xu-ly').textContent !== 'Đang trả lời…'", 10);
  await ngu(3200);   // qua khoảng chặn 3 s của lần bấm trước (nếu có)
  const truocNghe = JSON.parse(await chay("JSON.stringify({ ht: document.querySelectorAll('#hoi-thoai li').length, bt: document.querySelectorAll('#bt-bang tbody tr').length })"));
  const loaKhiNghe = await datTaiNghe(false);   // R09: nghe thử bằng loa
  await chay("document.getElementById('cai-dat').open = true; document.getElementById('cd-nghe-thu').click(); true");
  const chuanBi = await chu('cd-nghe-thu-chu');
  const dangPhat = await choDen("document.getElementById('cd-nghe-thu-chu').textContent === 'Đang phát mẫu…'", 5);
  const daiMau = await choDen("document.getElementById('dai-tieu-de').textContent === 'Tạm nghỉ khi trợ lý nói' && document.getElementById('den-nghe').textContent === 'Tạm nghỉ khi trợ lý nói'", 3);
  const xongPhat = await choDen("document.getElementById('cd-nghe-thu-chu').textContent === ''", 8);
  const sauNghe = JSON.parse(await chay("JSON.stringify({ ht: document.querySelectorAll('#hoi-thoai li').length, bt: document.querySelectorAll('#bt-bang tbody tr').length })"));
  ghi(`T5.93: Nghe thử "${chuanBi}" → "Đang phát mẫu…" → xong; hội thoại ${truocNghe.ht}→${sauNghe.ht}, bảng tiền ${truocNghe.bt}→${sauNghe.bt}`,
    chuanBi === 'Đang chuẩn bị mẫu…' && dangPhat && xongPhat && sauNghe.ht === truocNghe.ht && sauNghe.bt === truocNghe.bt);
  ghi('R09: nghe thử bằng loa → dải và ô Nghe "Tạm nghỉ khi trợ lý nói"; xong mẫu thì dải về "Đang nghe"', loaKhiNghe && daiMau
    && await choDen("document.getElementById('dai-tieu-de').textContent === 'Đang nghe'", 5));
  await datTaiNghe(true);
  ghi(`T5.92: tiền ngày trong Cài đặt từ tin cost: trần "${await chu('cd-tran')}", đã dùng "${await chu('cd-da-dung')}"`,
    /^[0-9.]+đ$/.test(await chu('cd-tran')) && /^[0-9.]+đ \(\d+%\)$/.test(await chu('cd-da-dung')));
  await chay("document.getElementById('cd-ve-phien').click(); true");
  ghi('T5.92: "Về phiên" đóng panel Cài đặt, focus về nút Cài đặt ở header',
    await chay("!document.getElementById('cai-dat').open && document.activeElement === document.getElementById('btn-cai-dat')"));

  // T5.94: Thu gọn → cửa sổ phụ cùng origin (window.open), trạng thái/lệnh qua BroadcastChannel, không WS phụ
  await ff.lenh('script.evaluate', { expression: "document.getElementById('btn-thu-gon').click(); true", target: { context: ff.ctx },
    awaitPromise: true, userActivation: true });
  const nhoSan = await choDen("(w => !!w && !w.closed && !!w.document.getElementById('mn-tieu-de') && w.document.getElementById('mn-tieu-de').textContent === 'Đang nghe')(window.__laCuaSoNho())", 6);
  const nhoChu = nhoSan ? JSON.parse(await chay("(d => JSON.stringify({ tieuDe: d.getElementById('mn-tieu-de').textContent, cau: d.getElementById('mn-cau').textContent, tien: d.getElementById('mn-tien').textContent, hoSo: d.getElementById('mn-ho-so').textContent }))(window.__laCuaSoNho().document)")) : null;
  const kieuThuGon = await chay('window.__laKieuThuGon()');
  ghi(`T5.94/T5.97: khung thu gọn (${kieuThuGon}) mở, nhận trạng thái ${JSON.stringify(nhoChu)}`, nhoSan && ['pip', 'popup'].includes(kieuThuGon) && /^Phiên [0-9.,]+đ/.test(nhoChu.tien) && nhoChu.cau.length > 0);
  const wsTruoc = (await soDo()).ketNoi;
  await chay("window.__laCuaSoNho().document.getElementById('mn-nghe').click(); true");
  const daTamNghe = await choDen("document.getElementById('btn-tam-nghe').textContent === 'Tiếp tục nghe' && window.__laCuaSoNho().document.getElementById('mn-tieu-de').textContent === 'Đã tạm dừng nghe'", 5);
  await chay("window.__laCuaSoNho().document.getElementById('mn-nghe').click(); true");
  const daNgheLai = await choDen("document.getElementById('btn-tam-nghe').textContent === 'Tạm dừng nghe'", 5);
  ghi('T5.94: nút nghe ở cửa sổ thu gọn gọi đúng hàm của trang chính (tạm dừng rồi tiếp tục nghe), cùng một phiên',
    daTamNghe && daNgheLai && JSON.stringify((await soDo()).ketNoi) === JSON.stringify(wsTruoc) && (await soDo()).mayChuPhien === 'active');
  await chay("window.__laCuaSoNho().document.getElementById('mn-mo-rong').click(); true");
  ghi('T5.94: Mở rộng đóng cửa sổ thu gọn, phiên vẫn chạy',
    await choDen("!window.__laCuaSoNho() && window.__laSoDo().mayChuPhien === 'active'", 5));

  // 4) Dừng phiên bằng nút
  await chay("document.getElementById('btn-dung-phien').click(); true");
  ghi('Dừng phiên: máy chủ xác nhận stopped', await choDen("window.__laSoDo().mayChuPhien === 'stopped'", 5));
  const sauDung = await soDo();
  ghi(`Dừng phiên: micro tắt (${sauDung.micro.dangMo}), chia sẻ tắt (${sauDung.manHinh.dangChiaSe}), loa im (${sauDung.loaDangKeu})`,
    !sauDung.micro.dangMo && !sauDung.manHinh.dangChiaSe && !sauDung.loaDangKeu);
  await ngu(2000);
  const sau2s = await soDo();
  ghi(`Dừng phiên: không gửi thêm âm thanh/khung (${sauDung.dem.audioGui}→${sau2s.dem.audioGui}, ${sauDung.dem.khungGui}→${sau2s.dem.khungGui})`,
    sau2s.dem.audioGui === sauDung.dem.audioGui && sau2s.dem.khungGui === sauDung.dem.khungGui);
  ghi('Dừng phiên: ô chữ bị khoá', await chay("document.getElementById('o-chu').disabled"));
  ghi(`ui-copy: "${await chu('den-xu-ly')}"`, (await chu('den-xu-ly')) === 'Đã dừng phiên. Bấm Bắt đầu để mở lại.');

  // 5) Bắt đầu lại bằng nút
  await chay("document.getElementById('btn-bat-dau').click(); true");
  ghi('Bắt đầu: máy chủ xác nhận active', await choDen("window.__laSoDo().mayChuPhien === 'active'", 5));
  const a1 = (await soDo()).dem.audioGui;
  await ngu(1000);
  ghi('Bắt đầu: micro gửi lại âm thanh', (await soDo()).dem.audioGui > a1 + 30);

  // 6) Lệnh "dừng phiên" từ máy chủ (bản giả coi câu gõ là lệnh nói)
  await chay("document.getElementById('o-chu').value='dừng phiên'; document.getElementById('form-chu').requestSubmit(); true");
  ghi('lệnh "dừng phiên": trang tự tắt micro', await choDen("window.__laSoDo().phien === 'stopped' && !window.__laSoDo().micro.dangMo", 5));

  // T5.60: tổng khung đếm riêng (soKhungGui) phải khớp số khung trong danh sách khi chưa tới trần 300, như trước khi
  // cắt cacKhung; lấy mẫu ≥ khung đã mã hoá ≥ khung gửi máy chủ; ô #mh-gui hiện đúng tổng; nhật ký có trần.
  const mhCuoi = (await soDo()).manHinh;
  const dKhung = (await soDo()).dem.khungGui;
  const soDongNk = await chay("document.getElementById('nhat-ky').textContent.split('\\n').filter(Boolean).length");
  ghi(`T5.60: soKhungLay ${mhCuoi.soKhungLay} = cacKhung ${mhCuoi.cacKhung.length} (≤300), soMau ${mhCuoi.soMau}, gửi máy chủ ${dKhung}, #mh-gui "${await chu('mh-gui')}", nhật ký ${soDongNk} dòng`,
    mhCuoi.soKhungLay >= 1 && mhCuoi.soKhungLay === mhCuoi.cacKhung.length && mhCuoi.cacKhung.length <= 300
    && mhCuoi.soMau >= mhCuoi.soKhungLay && mhCuoi.soKhungLay >= dKhung && (await chu('mh-gui')) === String(mhCuoi.soKhungLay)
    && soDongNk >= 1 && soDongNk <= 500);

  // T5.83: trước pha ?do_g2=1, mọi dòng log lượt có acceptance null (trang như cũ thì máy chủ không gắn nhãn)
  const fileTurns = () => readdirSync(thuMucLog).filter((f) => /^turns-.*\.jsonl$/.test(f)).map((f) => join(thuMucLog, f));
  const dongTurns = () => fileTurns().flatMap((f) => readFileSync(f, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l)));
  const truocG2 = dongTurns();
  ghi(`T5.83: trước khi bật ?do_g2=1, ${truocG2.length} dòng log lượt đều có acceptance null, v=1`,
    truocG2.length > 0 && truocG2.every((d) => 'acceptance' in d && d.acceptance === null && d.v === 1));
  // T5.83: tải lại trang với ?do_g2=1 (nguồn giả tự chạy), đánh dấu thẻ cho câu kế tiếp
  const loiTruocTai = loiTrang.length;
  await ff.mo(`http://127.0.0.1:${CONG}/?nguon=gia&tu_chay=1&tat_loa=1&mic_chu_ky=0&do_g2=1&run_id=smoke-t583`);
  await chay('window.__laSanSang.then(() => true)');
  locLoiWs(loiTrang, loiTruocTai, laLoiWs, 'tải lại trang ?do_g2=1', loiBoQua);
  ghi(`T5.83 ?do_g2=1: hiện khung, 35 mục (30 thẻ chính + 5 lượt phụ), "${await chu('g2-ma-buoi')}", "${await chu('g2-cau-tiep')}"`,
    await chay(`(() => { const s = document.getElementById('g2-the');
      return !document.getElementById('the-g2').hidden && s.options.length === 35 && s.labels[0].textContent === 'Thẻ hoặc lượt phụ'
        && [...s.querySelectorAll('optgroup')].map((g) => g.label + ':' + g.children.length).join() === '30 thẻ chính:30,Lượt phụ:5'
        && s.value === 'card:R1-A'; })()`)
    && (await chu('g2-ma-buoi')) === 'Mã buổi: smoke-t583' && (await chu('g2-cau-tiep')) === 'Chưa đánh dấu');
  ghi('T5.83: phiên chạy và đã kết nối thì nút Xác nhận thẻ bấm được',
    await choDen("window.__laSoDo().mayChuPhien === 'active' && !document.getElementById('g2-xac-nhan').disabled", 10));
  // lead 16:30/16:39: loại nguồn = displaySurface, thiếu thì mediaSource chỉ khi là window/browser. Chỉ chặn khi
  // displaySurface 'monitor'; mediaSource 'screen' (GNOME Wayland portal) hay không rõ thì cho bấm và cảnh báo; nhắc
  // T5.78 khẳng định cả màn hình chỉ với monitor, 'screen' thì nhắc chung. Ca cuối là cửa sổ để bấm Xác nhận ở dưới.
  const nutXN = "document.getElementById('g2-xac-nhan').disabled";
  const CA_NGUON = [['ds_monitor', { displaySurface: 'monitor' }], ['ms_screen', { mediaSource: 'screen' }], ['khong_ro', {}],
    ['ms_window', { mediaSource: 'window' }], ['ds_browser', { displaySurface: 'browser', mediaSource: 'screen' }],
    ['ds_window', { displaySurface: 'window' }]];
  const kqNguon = {};
  for (const [ten, st] of CA_NGUON) {
    await chay(`window.__laDieuKhien.giaLapLoaiNguon(${JSON.stringify(st)}); true`);
    kqNguon[ten] = { khoa: await chay(nutXN), chu: await chu('g2-nguon'), an: await chay("document.getElementById('g2-nguon').hidden"),
      nhac: await chu('nhac-nguon') };
  }
  const CHU_CHAN = 'Không thể xác nhận thẻ G2 khi đang chia sẻ cả màn hình. Chọn lại cửa sổ viewer rồi xác nhận.';
  const CHU_KHONG_RO = 'Không xác định được kiểu nguồn; chỉ chia sẻ cửa sổ viewer.';
  ghi(`T5.83: displaySurface monitor → khoá nút + "${kqNguon.ds_monitor.chu}" + nhắc cả màn hình; mediaSource screen → mở nút + "${kqNguon.ms_screen.chu}" + nhắc chung "${kqNguon.ms_screen.nhac.slice(0, 40)}…"; không rõ → mở nút + cảnh báo, không nhắc; cửa sổ/tab → mở nút, không báo`,
    kqNguon.ds_monitor.khoa === true && kqNguon.ds_monitor.chu === CHU_CHAN && !kqNguon.ds_monitor.an
    && kqNguon.ds_monitor.nhac.startsWith('Bạn đang chia sẻ cả màn hình.')
    && kqNguon.ms_screen.khoa === false && kqNguon.ms_screen.chu === CHU_KHONG_RO && !kqNguon.ms_screen.an
    && kqNguon.ms_screen.nhac.startsWith('Trình duyệt chưa cho biết')
    && kqNguon.khong_ro.khoa === false && kqNguon.khong_ro.chu === CHU_KHONG_RO && !kqNguon.khong_ro.an && kqNguon.khong_ro.nhac === ''
    && ['ms_window', 'ds_browser', 'ds_window'].every((k) => kqNguon[k].khoa === false && kqNguon[k].an && kqNguon[k].nhac === ''));
  await chay("document.getElementById('g2-xac-nhan').click(); true");
  const coAckG2 = await choDen("!!window.__laSoDo().theG2.arm?.marker_id", 5);   // đọc chữ sau khi ACK đã về
  ghi(`T5.83: ACK card_mark_result → "${await chu('g2-cau-tiep')}" / "${await chu('g2-trang-thai')}"; ô chọn về trống, không còn mã`,
    coAckG2
    && (await chu('g2-cau-tiep')) === 'Đã đánh dấu câu tiếp' && (await chu('g2-trang-thai')) === 'Đã đánh dấu câu tiếp (lần 1). Bây giờ hãy hỏi.'
    && await chay(`document.getElementById('g2-the').selectedIndex === -1 && ${nutXN}
      && ![...document.querySelectorAll('#the-g2 *')].some((e) => !e.closest('select') && !e.children.length && /R1-A/.test(e.textContent))`));
  const markerG2 = (await soDo()).theG2.arm.marker_id;
  await chay('window.__laDieuKhien.noiGia(1500)');
  ghi('T5.83: bắt đầu nói → card_turn gắn nhãn vào lượt, nhãn dùng hết ("Chưa đánh dấu")',
    await choDen(`(t => t.suKien?.loai === 'gan' && t.suKien.acc.marker_id === '${markerG2}' && !t.arm)(window.__laSoDo().theG2)`, 10)
    && (await chu('g2-cau-tiep')) === 'Chưa đánh dấu');
  const luotG2 = (await soDo()).theG2.suKien.turn;
  ghi(`T5.83: lượt ${luotG2} trả lời xong, bản chép có câu hỏi và câu trả lời`,
    await choDen(`window.__laBanChepG2().messages.filter((m) => m.turn === ${luotG2}).map((m) => m.role).join() === 'user,assistant'`, 15));
  const xongG2 = (await soDo()).dem.xong;
  await choDen("document.getElementById('den-xu-ly').textContent !== 'Đang trả lời…'", 10);   // loa (half-duplex) im đã
  await ngu(500);
  await chay('window.__laDieuKhien.noiGia(1500)');                       // câu sau, không xác nhận lại
  await choDen(`window.__laSoDo().dem.xong > ${xongG2}`, 15);
  const banG2 = JSON.parse(await chay('JSON.stringify(window.__laBanChepG2())'));
  const luotSau = Math.max(...banG2.messages.map((m) => m.turn));
  const accG2 = banG2.messages.filter((m) => m.turn === luotG2).map((m) => m.acceptance);
  ghi(`T5.83: bản chép schema 1; lượt ${luotG2} mang cùng nhãn 6 khoá ở user và assistant; lượt ${luotSau} không xác nhận lại thì null`,
    banG2.schema_version === 1 && luotSau > luotG2
    && banG2.messages.every((m) => Object.keys(m).join() === 'session_id,turn,role,text,acceptance')
    && accG2.length === 2 && accG2.every((a) => JSON.stringify(a) === JSON.stringify({ run_id: 'smoke-t583', kind: 'card', card_id: 'R1-A',
      auxiliary_id: null, card_attempt_id: accG2[0].card_attempt_id, marker_id: markerG2 }))
    && /^R1-A-\d+$/.test(accG2[0].card_attempt_id)
    && banG2.messages.filter((m) => m.turn === luotSau).every((m) => m.acceptance === null));
  // Lượt phụ rồi Bỏ nhãn: chỉ báo đã bỏ sau ACK
  await chay("const s = document.getElementById('g2-the'); s.value = 'aux:think_ky'; s.dispatchEvent(new Event('change')); document.getElementById('g2-xac-nhan').click(); true");
  await choDen("window.__laSoDo().theG2.arm?.chon === 'aux:think_ky'", 5);
  const cauTiepPhu = await chu('g2-cau-tiep');
  await chay("document.getElementById('g2-bo-nhan').click(); true");
  ghi(`T5.83: lượt phụ "${cauTiepPhu}" rồi Bỏ nhãn → "${await chu('g2-trang-thai')}"`,
    cauTiepPhu === 'Đã đánh dấu câu tiếp'
    && await choDen("window.__laSoDo().theG2.suKien?.loai === 'da_bo' && !window.__laSoDo().theG2.arm", 5)
    && (await chu('g2-trang-thai')) === 'Đã bỏ nhãn. Câu hỏi tiếp theo sẽ không có nhãn.' && (await chu('g2-cau-tiep')) === 'Chưa đánh dấu');
  // Chép hội thoại (JSON): bấm có user activation (clipboard thật của Firefox headless); trình duyệt chặn thì phải hiện ô chữ
  const bamChep = "document.getElementById('g2-chep').click(); true";
  try {
    await ff.lenh('script.evaluate', { expression: bamChep, target: { context: ff.ctx }, awaitPromise: true, userActivation: true });
  } catch { await chay(bamChep); }
  await choDen("!!window.__laSoDo().theG2.chep", 5);
  const cachChep = (await soDo()).theG2.chep;
  const nG2 = (await chay('window.__laBanChepG2().messages.length'));
  ghi(`T5.83: Chép hội thoại (${cachChep}) → "${await chu('g2-chep-chu')}"`,
    cachChep === 'clipboard' ? (await chu('g2-chep-chu')) === `Đã chép ${nG2} mục hội thoại (JSON). Dán vào tệp QA đã tạo sẵn; chỉ lưu trong máy.`
      && await chay("document.getElementById('g2-ban-chep').hidden")
      : cachChep === 'o_chu' && await chay("(o => !o.hidden && JSON.stringify(JSON.parse(o.value)) === JSON.stringify(window.__laBanChepG2()))(document.getElementById('g2-ban-chep'))")
      && (await chu('g2-chep-chu')) === 'Chưa chép tự động được. Bấm Ctrl+C để chép phần đã chọn, rồi dán vào tệp QA đã tạo sẵn.');
  // Đối chiếu bằng reader của QA (bench/owner_content.py, T5.81): bản chép và log lượt cùng nhãn, không xung đột
  const sidG2 = banG2.messages.find((m) => m.turn === luotG2).session_id;
  const logG2 = fileTurns().map((f) => readFileSync(f, 'utf8')).join('');
  const rd = JSON.parse(execFileSync(PY, ['-c', `import sys, json
from bench.owner_content import parse_conversation, log_markers
d = json.loads(sys.stdin.read())
rows, fmt = parse_conversation(d["conv"].encode())
found, bad = log_markers(d["log"].encode(), d["sid"])
print(json.dumps({"fmt": fmt, "rows": [[r["session_id"], r["turn"], r["acceptance"], r["issues"]] for r in rows],
                  "log": {str(k): v for k, v in found.items()}, "bad": bad}))`],
  { cwd: GOC, input: JSON.stringify({ conv: JSON.stringify(banG2), log: logG2, sid: sidG2 }), encoding: 'utf8' }));
  const hangG2 = rd.rows.find(([s, t]) => s === sidG2 && t === luotG2);
  const hangSau = rd.rows.find(([s, t]) => s === sidG2 && t === luotSau);
  ghi(`T5.83: reader QA đọc được bản chép (${rd.fmt}, ${rd.rows.length} lượt) và log (${Object.keys(rd.log).length} lượt, ${rd.bad.length} dòng hỏng); lượt ${luotG2} khớp marker, lượt ${luotSau} UNMARKED`,
    rd.fmt === 'json' && rd.bad.length === 0 && hangG2?.[2]?.marker_id === markerG2 && hangG2[3].length === 0
    && rd.log[String(luotG2)]?.acceptance?.marker_id === markerG2 && rd.log[String(luotG2)].conflict === false
    && hangSau?.[2] === null && rd.log[String(luotSau)]?.acceptance === null);
  ghi(`không có lỗi/cảnh báo trong console trang${loiTrang.length ? ': ' + loiTrang.join(' | ') : ''}`
    + `${loiBoQua.length ? ` (bỏ qua ${loiBoQua.length} lỗi WS mong đợi: ${JSON.stringify(loiBoQua)})` : ''}`, loiTrang.length === 0);
  // T5.50/T5.56: log lượt và sức khoẻ ghi vào thư mục tạm của smoke; data/logs của cây không thêm file nào.
  const fileLog = existsSync(thuMucLog) ? readdirSync(thuMucLog) : [];
  ghi(`log smoke ở thư mục tạm: ${fileLog.join(', ')}; data/logs của cây không đổi`,
    fileLog.some((f) => /^turns-.*\.jsonl$/.test(f)) && fileLog.some((f) => /^health-.*\.jsonl$/.test(f)) && dsLog() === logCayTruoc);
  ketQua = kiem.every(([, d]) => d) ? 0 : 1;
  console.log(`${kiem.filter(([, d]) => d).length}/${kiem.length} đạt`);
} catch (e) {
  console.error(e);
} finally {
  await ff.dong();
  may.kill();
}
process.exitCode = ketQua;
