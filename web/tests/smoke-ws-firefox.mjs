// Smoke đầu-cuối: Firefox headless (nguồn giả) ↔ /ws ↔ server/app với voice/brain GIẢ.
// Không gọi API, không dùng màn hình/micro thật, không phát ra loa (tat_loa=1, media.volume_scale=0).
//
// Chạy:  node web/tests/smoke-ws-firefox.mjs        (~60 s; cần .venv có fastapi/uvicorn)
//
// Micro giả im lặng (mic_chu_ky=0); test tự "nói" bằng window.__laDieuKhien.noiGia(ms).
import { spawn } from 'node:child_process';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { moFirefox, ngu } from './firefox-bidi.mjs';

const GOC = dirname(dirname(dirname(fileURLToPath(import.meta.url))));
const CONG = Number(process.env.SMOKE_CONG || 8774);
const PY = join(GOC, '.venv', 'bin', 'python');

const may = spawn(PY, ['-m', 'server.app', '--port', String(CONG)], { cwd: GOC, stdio: ['ignore', 'pipe', 'pipe'] });
await new Promise((ok, loi) => {
  const hen = setTimeout(() => loi(new Error('server/app không chạy sau 15 s')), 15000);
  may.stdout.on('data', (d) => { if (String(d).includes('http://127.0.0.1')) { clearTimeout(hen); ok(); } });
});
const ff = await moFirefox();
const { chay, loiTrang } = ff;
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

  // 1) Lượt 1 trọn vẹn: nói 1,5 s rồi im
  await chay('window.__laDieuKhien.noiGia(1500)');
  ghi('lượt 1 xong', await choDen('window.__laSoDo().dem.xong >= 1', 15));
  let s = await soDo();
  ghi(`kết nối /ws, phiên active cả hai phía (${s.phien}/${s.mayChuPhien})`, s.ketNoi.sanSang && s.phien === 'active' && s.mayChuPhien === 'active');
  ghi(`máy chủ xin khung khi bắt đầu nói (${s.dem.khungYeuCau} lần), trang đã gửi ${s.dem.khungGui} khung`, s.dem.khungYeuCau >= 1 && s.dem.khungGui >= 2);
  ghi(`gói TTS nhận ${s.dem.ttsNhan}, tts_state ${JSON.stringify(s.dem.ttsState)}`, s.dem.ttsNhan > 20 && s.dem.ttsState.start >= 3 && s.dem.ttsState.end >= 3);
  ghi(`lượt 1 không bị ngắt (biNgat=${s.dem.biNgat})`, s.dem.biNgat === 0);
  const ht = JSON.parse(await chay('JSON.stringify(window.__laHoiThoai())'));
  ghi(`hội thoại hiện chữ hai bên: ${JSON.stringify(ht.slice(0, 2))}`, ht.some((x) => x.startsWith('Bạn nói')) && ht.some((x) => x.startsWith('Trợ lý trả lời')));

  // 2) Nói chen: lượt 2, chờ loa kêu rồi nói tiếp
  await chay('window.__laDieuKhien.noiGia(1500)');
  ghi('lượt 2: loa bắt đầu kêu', await choDen('window.__laSoDo().loaDangKeu', 15));
  await ngu(800);
  const tChen = Date.now();
  await chay('window.__laDieuKhien.noiGia(1000)');
  ghi('nói chen: có tts_stop', await choDen(`window.__laSoDo().dem.ttsStop >= 1 && !window.__laSoDo().loaDangKeu`, 5));
  const msChen = Date.now() - tChen;
  ghi(`nói chen: loa im sau ${msChen} ms kể từ lúc bắt đầu nói (gồm 300 ms VAD giả, đo theo vòng hỏi 100 ms) ≤ 500 ms`, msChen <= 500);
  ghi('nói chen: assistant_done bị ngắt', await choDen('window.__laSoDo().dem.biNgat >= 1', 5));
  s = await soDo();
  ghi(`trang báo tts_state stopped (${s.dem.ttsState.stopped ?? 0})`, (s.dem.ttsState.stopped ?? 0) >= 1);
  await choDen('window.__laSoDo().dem.xong >= 3', 15);   // chờ lượt 3 (câu nói chen) trả lời xong
  const giayChay = (Date.now() - t0) / 1000;
  s = await soDo();
  ghi(`micro gửi ${s.dem.audioGui} gói ≈ 50/s trong ${giayChay.toFixed(0)} s`, Math.abs(s.dem.audioGui / giayChay - 50) < 5);

  // 3) Esc: chỉ huỷ câu trả lời, phiên vẫn chạy
  await chay("window.__laDieuKhien.datTamNghe(true, true); true");
  await ngu(1500);
  const truocEsc = await soDo();
  await chay("document.getElementById('o-chu').value='kể dài'; document.getElementById('form-chu').requestSubmit(); true");
  ghi('text_in: loa bắt đầu kêu', await choDen('window.__laSoDo().loaDangKeu', 10));
  await chay("document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); true");
  ghi('Esc: máy chủ trả tts_stop', await choDen(`window.__laSoDo().dem.ttsStop > ${truocEsc.dem.ttsStop}`, 5));
  s = await soDo();
  ghi(`Esc không dừng phiên (phiên ${s.phien}/${s.mayChuPhien}, micro mở ${s.micro.dangMo}, chia sẻ ${s.manHinh.dangChiaSe})`,
    s.phien === 'active' && s.mayChuPhien === 'active' && s.micro.dangMo && s.manHinh.dangChiaSe && !s.loaDangKeu);
  await chay("window.__laDieuKhien.datTamNghe(false, true); true");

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

  // 5) Bắt đầu lại bằng nút
  await chay("document.getElementById('btn-bat-dau').click(); true");
  ghi('Bắt đầu: máy chủ xác nhận active', await choDen("window.__laSoDo().mayChuPhien === 'active'", 5));
  const a1 = (await soDo()).dem.audioGui;
  await ngu(1000);
  ghi('Bắt đầu: micro gửi lại âm thanh', (await soDo()).dem.audioGui > a1 + 30);

  // 6) Lệnh "dừng phiên" từ máy chủ (bản giả coi câu gõ là lệnh nói)
  await chay("document.getElementById('o-chu').value='dừng phiên'; document.getElementById('form-chu').requestSubmit(); true");
  ghi('lệnh "dừng phiên": trang tự tắt micro', await choDen("window.__laSoDo().phien === 'stopped' && !window.__laSoDo().micro.dangMo", 5));

  ghi(`không có lỗi/cảnh báo trong console trang${loiTrang.length ? ': ' + loiTrang.join(' | ') : ''}`, loiTrang.length === 0);
  ketQua = kiem.every(([, d]) => d) ? 0 : 1;
  console.log(`${kiem.filter(([, d]) => d).length}/${kiem.length} đạt`);
} catch (e) {
  console.error(e);
} finally {
  await ff.dong();
  may.kill();
}
process.exitCode = ketQua;
