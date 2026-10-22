// Prototype T1.4: chia sẻ cửa sổ (có con trỏ), lấy khung hình khi màn hình đổi, micro → PCM 16 kHz.
// Chưa nối máy chủ: khung và gói âm thanh chỉ được đếm và đo, không gửi đi đâu.
import { MAC_DINH, kichThuocGui, kichThuocThuNho, doSang, tiLeDoi, quyetDinhGui, demTrongCuaSo } from './frame-diff.js';

const thamSo = new URLSearchParams(location.search);
const GIA = thamSo.get('nguon') === 'gia';
const cfg = {
  ...MAC_DINH,
  chuKyMs: Number(thamSo.get('chu_ky')) || MAC_DINH.chuKyMs,
  nguongTiLe: Number(thamSo.get('nguong')) || MAC_DINH.nguongTiLe,
};

const $ = (id) => document.getElementById(id);
const t0 = performance.now();
const giay = () => ((performance.now() - t0) / 1000).toFixed(1);

function nhatKy(dong) {
  const gio = new Date().toLocaleTimeString('vi-VN', { hour12: false });
  const el = $('nhat-ky');
  el.textContent += `${gio}  ${dong}\n`;
  el.scrollTop = el.scrollHeight;
  console.info('[la]', dong);
}

const kb = (b) => `${(b / 1024).toFixed(1)} KB`;

// ---------- Màn hình ----------
const mh = {
  stream: null,
  video: null,
  tamNhin: false,
  dangXuLy: false,
  thuDaGui: null,
  thuTruoc: null,
  lucGui: -Infinity,
  lucBatDauDoi: null,    // lúc đầu tiên thấy màn hình khác khung đã gửi
  soMau: 0,
  soMauKhiAn: 0,
  cacKhung: [],          // {t, byte, rong, cao, doi, lyDo, msMaHoa}: chỉ số đo, không có ảnh
  thoiDiemGui: [],
  urlXemTruoc: null,
  henPhut: null,
  nguon: null,           // {rong, cao, displaySurface, cursor}: không giữ tên cửa sổ để file số đo không lộ tiêu đề
};
const canvasGui = document.createElement('canvas');
const ctxGui = canvasGui.getContext('2d');
const canvasThu = document.createElement('canvas');
const ctxThu = canvasThu.getContext('2d', { willReadFrequently: true });
const nhip = new Worker('tick-worker.js');
nhip.onmessage = () => layMau(false);

async function nguonGia() {
  const anh = new Image();
  anh.src = '/fixtures/terminal-error.jpg';
  await anh.decode();
  const c = document.createElement('canvas');
  c.width = 1600;
  c.height = 1000;
  const g = c.getContext('2d');
  // Nội dung đổi mỗi `doi_moi` ms (mặc định 10 s, giả cảnh cuộn trang).
  // Con trỏ giả chạy liên tục nhưng không được tính là đổi.
  const doiMoi = Number(thamSo.get('doi_moi')) || 10000;
  const ve = () => {
    const now = performance.now();
    const canh = Math.floor((now - t0) / doiMoi);
    g.fillStyle = '#202020';
    g.fillRect(0, 0, c.width, c.height);
    g.drawImage(anh, 40 + (canh % 5) * 90, 40 + (canh % 3) * 60, anh.width * 1.5, anh.height * 1.5);
    g.fillStyle = '#ffffff';
    g.font = '28px sans-serif';
    g.fillText(`nguồn giả · cảnh ${canh}`, 40, c.height - 40);
    const a = now / 700;
    const x = 800 + 300 * Math.cos(a);
    const y = 500 + 200 * Math.sin(a);
    g.beginPath();
    g.moveTo(x, y); g.lineTo(x, y + 22); g.lineTo(x + 6, y + 16); g.lineTo(x + 15, y + 15);
    g.closePath();
    g.fill();
  };
  ve();
  setInterval(ve, 100);
  return c.captureStream(10);
}

async function chiaSe() {
  try {
    mh.stream = GIA
      ? await nguonGia()
      : await navigator.mediaDevices.getDisplayMedia({
          video: { cursor: 'always', displaySurface: 'window', frameRate: { ideal: 5, max: 5 } },
          audio: false,
        });
  } catch (e) {
    nhatKy(`Không chia sẻ được: ${e.name}: ${e.message}`);
    return;
  }
  const track = mh.stream.getVideoTracks()[0];
  const st = track.getSettings();
  $('mh-nguon').textContent = `${track.label || '(không tên)'} · ${st.width}×${st.height} · ${st.displaySurface ?? 'displaySurface không rõ'}`;
  $('mh-con-tro').textContent = st.cursor ?? 'trình duyệt không báo (xem ảnh xem trước)';
  mh.nguon = { rong: st.width, cao: st.height, displaySurface: st.displaySurface ?? null, cursor: st.cursor ?? null, frameRate: st.frameRate ?? null };
  track.addEventListener('ended', () => { nhatKy('Nguồn chia sẻ đã dừng (từ hệ thống hoặc trình duyệt).'); dungChiaSe(); });

  mh.video = document.createElement('video');
  mh.video.muted = true;
  mh.video.playsInline = true;
  mh.video.style.cssText = 'position:fixed;left:0;bottom:0;width:2px;height:2px;opacity:0;pointer-events:none';
  document.body.append(mh.video);
  mh.video.srcObject = mh.stream;
  await mh.video.play();

  Object.assign(mh, { thuDaGui: null, thuTruoc: null, lucGui: -Infinity, lucBatDauDoi: null });
  nhip.postMessage({ chuKyMs: cfg.chuKyMs });
  mh.henPhut = setInterval(baoCaoPhut, 60000);
  nhatKy(`Bắt đầu chia sẻ: ${st.width}×${st.height}. Chu kỳ ${cfg.chuKyMs} ms, ngưỡng ${(cfg.nguongTiLe * 100).toFixed(1)}%.`);
  $('mh-trang-thai').textContent = 'đang nhìn';
  $('btn-chia-se').disabled = true;
  for (const id of ['btn-dung-chia-se', 'btn-tam-nhin', 'btn-gui-ngay']) $(id).disabled = false;
}

function dungChiaSe() {
  nhip.postMessage({ chuKyMs: 0 });
  clearInterval(mh.henPhut);
  mh.stream?.getTracks().forEach((t) => t.stop());
  mh.video?.remove();
  mh.stream = mh.video = null;
  $('mh-trang-thai').textContent = 'đã dừng chia sẻ';
  $('btn-chia-se').disabled = false;
  for (const id of ['btn-dung-chia-se', 'btn-tam-nhin', 'btn-gui-ngay']) $(id).disabled = true;
}

function tamNhin() {
  mh.tamNhin = !mh.tamNhin;
  $('btn-tam-nhin').textContent = mh.tamNhin ? 'Tiếp tục nhìn' : 'Tạm dừng nhìn';
  $('btn-tam-nhin').classList.toggle('dang-bat', mh.tamNhin);
  $('mh-trang-thai').textContent = mh.tamNhin ? 'tạm dừng nhìn' : 'đang nhìn';
  nhatKy(mh.tamNhin ? 'Tạm dừng nhìn: không lấy khung nữa.' : 'Tiếp tục nhìn.');
}

const maHoaJpeg = () => new Promise((ok) => canvasGui.toBlob(ok, 'image/jpeg', cfg.chatLuongJpeg));

async function layMau(ep) {
  const v = mh.video;
  if (!v || v.readyState < 2 || !v.videoWidth || mh.dangXuLy) return;
  if (mh.tamNhin) return;
  mh.dangXuLy = true;
  try {
    mh.soMau++;
    if (document.visibilityState === 'hidden') mh.soMauKhiAn++;
    const gui = kichThuocGui(v.videoWidth, v.videoHeight, cfg.canhDaiToiDa);
    if (canvasGui.width !== gui.rong || canvasGui.height !== gui.cao) Object.assign(canvasGui, { width: gui.rong, height: gui.cao });
    ctxGui.imageSmoothingQuality = 'high';
    ctxGui.drawImage(v, 0, 0, gui.rong, gui.cao);

    const tn = kichThuocThuNho(gui.rong, gui.cao, cfg.rongThuNho);
    if (canvasThu.width !== tn.rong || canvasThu.height !== tn.cao) Object.assign(canvasThu, { width: tn.rong, height: tn.cao });
    ctxThu.imageSmoothingQuality = 'high';
    ctxThu.drawImage(canvasGui, 0, 0, tn.rong, tn.cao);
    const thu = doSang(ctxThu.getImageData(0, 0, tn.rong, tn.cao).data);

    const bayGio = performance.now();
    const doiVoiDaGui = tiLeDoi(thu, mh.thuDaGui, cfg.nguongDiemAnh);
    const doiVoiMauTruoc = tiLeDoi(thu, mh.thuTruoc, cfg.nguongDiemAnh);
    mh.thuTruoc = thu;
    if (doiVoiDaGui < cfg.nguongTiLe) mh.lucBatDauDoi = null;
    else mh.lucBatDauDoi ??= bayGio;
    const msDangDoi = mh.lucBatDauDoi === null ? 0 : bayGio - mh.lucBatDauDoi;
    const qd = quyetDinhGui({ doiVoiDaGui, doiVoiMauTruoc, msTuLanGui: bayGio - mh.lucGui, msDangDoi, ep }, cfg);
    $('mh-doi').textContent = `${(doiVoiDaGui * 100).toFixed(1)}% so với khung đã gửi · ${qd.lyDo}`;
    if (qd.gui) {
      const batDau = performance.now();
      const blob = await maHoaJpeg();
      const msMaHoa = performance.now() - batDau;
      mh.thuDaGui = thu;
      mh.lucGui = bayGio;
      mh.lucBatDauDoi = null;
      mh.thoiDiemGui.push(bayGio);
      mh.cacKhung.push({ t: Number(giay()), byte: blob.size, rong: gui.rong, cao: gui.cao, doi: Number(doiVoiDaGui.toFixed(4)), lyDo: qd.lyDo, msMaHoa: Math.round(msMaHoa) });
      if (mh.urlXemTruoc) URL.revokeObjectURL(mh.urlXemTruoc);
      mh.urlXemTruoc = URL.createObjectURL(blob);
      $('xem-truoc').src = mh.urlXemTruoc;
      if (ep) nhatKy(`Ép gửi khung: ${gui.rong}×${gui.cao}, ${kb(blob.size)}.`);
    }
    capNhatManHinh(bayGio);
  } finally {
    mh.dangXuLy = false;
  }
}

function thongKeJpeg() {
  const b = mh.cacKhung.map((k) => k.byte);
  if (!b.length) return null;
  return { tb: Math.round(b.reduce((s, x) => s + x, 0) / b.length), lonNhat: Math.max(...b), nhoNhat: Math.min(...b) };
}

function capNhatManHinh(bayGio = performance.now()) {
  $('mh-mau').textContent = `${mh.soMau}${mh.soMauKhiAn ? ` (${mh.soMauKhiAn} lúc tab ẩn)` : ''}`;
  $('mh-gui').textContent = mh.cacKhung.length;
  $('mh-phut').textContent = demTrongCuaSo(mh.thoiDiemGui, bayGio);
  const cuoi = mh.cacKhung.at(-1);
  if (cuoi) $('mh-jpeg').textContent = `${cuoi.rong}×${cuoi.cao} · ${kb(cuoi.byte)} · mã hoá ${cuoi.msMaHoa} ms`;
  const tk = thongKeJpeg();
  if (tk) $('mh-jpeg-tb').textContent = `${kb(tk.tb)} / ${kb(tk.lonNhat)}`;
}

let soPhut = 0;
function baoCaoPhut() {
  soPhut++;
  const n = demTrongCuaSo(mh.thoiDiemGui, performance.now());
  const tk = thongKeJpeg();
  nhatKy(`Phút ${soPhut}: ${n} khung gửi trong 60 s qua; tổng ${mh.cacKhung.length} khung / ${mh.soMau} lần lấy mẫu; JPEG tb ${tk ? kb(tk.tb) : '–'}; tab ${document.visibilityState}.`);
}

document.addEventListener('visibilitychange', () => nhatKy(`Tab chuyển sang ${document.visibilityState}.`));

// ---------- Micro ----------
const mc = {
  ctx: null,
  node: null,
  stream: null,
  tamNghe: false,
  soGoi: 0,
  goiGiayTruoc: 0,
  goiMoiGiay: 0,
  tongBinhPhuong: 0,
  soMauDo: 0,
  dbCuoi: -Infinity,
  ghi: null,             // Int16Array[] khi đang ghi thử
  urlWav: null,
};

async function nguonMicroGia() {
  // Tiếng giả: âm 220 Hz bật/tắt mỗi 0,5 s, giống nhịp nói.
  const ctx = new AudioContext();
  const osc = new OscillatorNode(ctx, { frequency: 220 });
  const gain = new GainNode(ctx, { gain: 0 });
  const lfo = new OscillatorNode(ctx, { type: 'square', frequency: 1 });
  const lfoGain = new GainNode(ctx, { gain: 0.15 });
  lfo.connect(lfoGain).connect(gain.gain);
  const dich = new MediaStreamAudioDestinationNode(ctx);
  osc.connect(gain).connect(dich);
  osc.start();
  lfo.start();
  return dich.stream;
}

async function batMicro() {
  try {
    mc.stream = GIA
      ? await nguonMicroGia()
      : await navigator.mediaDevices.getUserMedia({
          audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
        });
    mc.ctx = new AudioContext();
    await mc.ctx.audioWorklet.addModule('pcm-worklet.js');
    const src = mc.ctx.createMediaStreamSource(mc.stream);
    mc.node = new AudioWorkletNode(mc.ctx, 'pcm-16k', { numberOfInputs: 1, numberOfOutputs: 1, channelCount: 1, channelCountMode: 'explicit' });
    mc.node.port.onmessage = (e) => nhanGoi(e.data.goi);
    // Nối ra loa qua gain 0 để đồ thị âm thanh chắc chắn chạy; không phát gì ra loa.
    src.connect(mc.node).connect(new GainNode(mc.ctx, { gain: 0 })).connect(mc.ctx.destination);
    await mc.ctx.resume();
  } catch (e) {
    nhatKy(`Không bật được micro: ${e.name}: ${e.message}`);
    return;
  }
  const st = mc.stream.getAudioTracks()[0].getSettings();
  $('mc-tan-so').textContent = `${mc.ctx.sampleRate} Hz → 16000 Hz`;
  $('mc-loc').textContent = GIA ? 'nguồn giả' : `echoCancellation=${st.echoCancellation} · noiseSuppression=${st.noiseSuppression} · autoGainControl=${st.autoGainControl}`;
  $('mc-trang-thai').textContent = 'đang nghe';
  $('btn-micro').disabled = true;
  $('btn-tam-nghe').disabled = false;
  $('btn-ghi-thu').disabled = false;
  nhatKy(`Bật micro: AudioContext ${mc.ctx.sampleRate} Hz, ${mc.stream.getAudioTracks()[0].label || 'nguồn giả'}.`);
}

function nhanGoi(goi) {
  mc.soGoi++;
  for (let i = 0; i < goi.length; i++) {
    const x = goi[i] / 32768;
    mc.tongBinhPhuong += x * x;
  }
  mc.soMauDo += goi.length;
  if (mc.soMauDo >= 1600) {
    mc.dbCuoi = 10 * Math.log10(mc.tongBinhPhuong / mc.soMauDo + 1e-12);
    $('muc-am').value = Math.max(-60, mc.dbCuoi);
    mc.tongBinhPhuong = 0;
    mc.soMauDo = 0;
  }
  if (mc.ghi) {
    mc.ghi.push(goi);
    if (mc.ghi.length >= 250) ketThucGhi();
  }
}

setInterval(() => {
  mc.goiMoiGiay = mc.soGoi - mc.goiGiayTruoc;
  mc.goiGiayTruoc = mc.soGoi;
  if (!mc.ctx) return;
  $('mc-goi').textContent = `${mc.goiMoiGiay} (mong đợi 50)`;
  $('mc-db').textContent = Number.isFinite(mc.dbCuoi) ? `${mc.dbCuoi.toFixed(1)} dBFS` : '–';
  $('mc-tong').textContent = `${((mc.soGoi * 320) / 16000).toFixed(1)} s`;
}, 1000);

function tamNghe() {
  mc.tamNghe = !mc.tamNghe;
  mc.stream.getAudioTracks().forEach((t) => (t.enabled = !mc.tamNghe));
  mc.node.port.postMessage({ loai: 'nghe', bat: !mc.tamNghe });
  $('btn-tam-nghe').textContent = mc.tamNghe ? 'Tiếp tục nghe' : 'Tạm dừng nghe';
  $('btn-tam-nghe').classList.toggle('dang-bat', mc.tamNghe);
  $('mc-trang-thai').textContent = mc.tamNghe ? 'tạm dừng nghe' : 'đang nghe';
  nhatKy(mc.tamNghe ? 'Tạm dừng nghe.' : 'Tiếp tục nghe.');
}

function ghiThu() {
  mc.ghi = [];
  $('btn-ghi-thu').disabled = true;
  $('mc-tai').textContent = 'Đang ghi 5 giây…';
}

function ketThucGhi() {
  const goi = mc.ghi;
  mc.ghi = null;
  const soMau = goi.reduce((s, g) => s + g.length, 0);
  const buf = new ArrayBuffer(44 + soMau * 2);
  const dv = new DataView(buf);
  const chu = (o, s) => [...s].forEach((c, i) => dv.setUint8(o + i, c.charCodeAt(0)));
  chu(0, 'RIFF'); dv.setUint32(4, 36 + soMau * 2, true); chu(8, 'WAVE');
  chu(12, 'fmt '); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 1, true);
  dv.setUint32(24, 16000, true); dv.setUint32(28, 32000, true); dv.setUint16(32, 2, true); dv.setUint16(34, 16, true);
  chu(36, 'data'); dv.setUint32(40, soMau * 2, true);
  let o = 44;
  for (const g of goi) for (const x of g) { dv.setInt16(o, x, true); o += 2; }
  if (mc.urlWav) URL.revokeObjectURL(mc.urlWav);
  mc.urlWav = URL.createObjectURL(new Blob([buf], { type: 'audio/wav' }));
  const p = $('mc-tai');
  p.textContent = '';
  const audio = Object.assign(document.createElement('audio'), { controls: true, src: mc.urlWav });
  const a = Object.assign(document.createElement('a'), { href: mc.urlWav, download: 'ghi-thu-16k.wav', textContent: 'Tải WAV' });
  p.append(audio, ' ', a);
  $('btn-ghi-thu').disabled = false;
  nhatKy(`Ghi thử xong: ${(soMau / 16000).toFixed(2)} s, ${kb(buf.byteLength)} (chỉ trong trang, chưa lưu file).`);
}

// ---------- Số đo ----------
function soDo() {
  const tk = thongKeJpeg();
  const giayChay = (performance.now() - t0) / 1000;
  return {
    thoiGian: new Date().toISOString(),
    trinhDuyet: navigator.userAgent,
    nguonGia: GIA,
    cauHinh: cfg,
    giayChay: Number(giayChay.toFixed(1)),
    manHinh: {
      nguon: mh.nguon,
      soMau: mh.soMau,
      soMauKhiAn: mh.soMauKhiAn,
      soKhungGui: mh.cacKhung.length,
      khungTrong60sGanNhat: demTrongCuaSo(mh.thoiDiemGui, performance.now()),
      jpegByte: tk,
      cacKhung: mh.cacKhung,
    },
    micro: {
      tanSoAudioContext: mc.ctx?.sampleRate ?? null,
      soGoi20ms: mc.soGoi,
      goiMoiGiay: mc.goiMoiGiay,
      giayAmThanh: Number(((mc.soGoi * 320) / 16000).toFixed(1)),
      dbCuoi: Number.isFinite(mc.dbCuoi) ? Number(mc.dbCuoi.toFixed(1)) : null,
    },
  };
}
window.__laSoDo = soDo;

function taiSoDo() {
  const url = URL.createObjectURL(new Blob([JSON.stringify(soDo(), null, 2)], { type: 'application/json' }));
  const ten = `so-do-frontend-${new Date().toISOString().replace(/[:.]/g, '-')}.json`;
  Object.assign(document.createElement('a'), { href: url, download: ten }).click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

// ---------- Nối nút ----------
$('btn-chia-se').onclick = chiaSe;
$('btn-dung-chia-se').onclick = dungChiaSe;
$('btn-tam-nhin').onclick = tamNhin;
$('btn-gui-ngay').onclick = () => layMau(true);
$('btn-micro').onclick = batMicro;
$('btn-tam-nghe').onclick = tamNghe;
$('btn-ghi-thu').onclick = ghiThu;
$('btn-tai-so-do').onclick = taiSoDo;

$('che-do').textContent = GIA
  ? 'Chế độ NGUỒN GIẢ: hình từ tests/fixtures, tiếng là âm 220 Hz. Không dùng màn hình hay micro thật.'
  : 'Chưa nối máy chủ: khung hình và âm thanh chỉ được đo trong trang, không gửi đi đâu, không lưu xuống đĩa.';
nhatKy(`Trang sẵn sàng${GIA ? ' (nguồn giả)' : ''}. ${navigator.userAgent}`);

if (thamSo.get('tu_chay') === '1') {
  window.__laSanSang = Promise.all([chiaSe(), batMicro()]);
}
