// Trang Live Assistant: chia sẻ cửa sổ, micro → PCM 16 kHz, nối /ws (docs/contracts/websocket.md), phát TTS.
// Hai mức dừng (L-10): "Dừng câu trả lời"/Esc → interrupt; "Dừng phiên" → session_stop (tắt micro, chia sẻ, loa).
import { MAC_DINH, kichThuocGui, kichThuocThuNho, rongThuNhoTheo, doSang, tiLeDoi, mucDoi, laDoi, boNhapNhay, canKhungMoiKhiXin, quyetDinhGui, demTrongCuaSo, doiTheoO, coDoiBatKy } from './frame-diff.js';
import { encodeAudioIn, encodeFrameIn, REASON } from './protocol.js';
import { KetNoi } from './ws-client.js';
import { Player } from './player.js';
import { taoGhiNho } from './memory.js';
import { chuQuanSat } from './observe-copy.js';
import { taoBangTien } from './cost-table.js';
import { KIEM_CON_TRO, doiTheoONho, ketLuanConTro, CHU_CON_TRO } from './cursor-check.js';
import { taoCaiDat, MAU_CHO_TOI_DA_MS } from './settings.js';
import { canBoFocus, laPhimGuiNgay } from './ban-phim.js';
import { KIEM_MIC, mucGoi, danhGiaMic, phanTramVach, CHU_THIET_BI } from './device-check.js';
import { CAU_TRAN, mucTheoChiPhi, mucTheoThongBao, mucCaoNhat, chuModel, chuNguonDuPhong } from './canh-bao-tien.js';
import { nhacMucThu, phanTram } from './mic-level.js';
import { cauGiongRiengTu } from './privacy-copy.js';
import { nhacNguon, loaiNguon, chuLoaiNguon } from './share-warn.js';
import { GIOI_HAN, themCoGioiHan, themSetCoGioiHan, boMocCu, catHoiThoai } from './gioi-han.js';
import { taoNhatKyDungThu } from './trial.js';
import { taoNguon, moThuGon, CHU as CHU_MINI } from './mini-bridge.js';
import { chuSoGiay } from './so-giay.js';
import { batTheG2, maLanChay, taoTheG2, cacLuaChon, chuCauTiep, chuTrangThai, chanXacNhan, CHU_CHEP, CHO_ACK_MS } from './g2-card.js';
import { mucDoiSoVoi, vuotCong, metaNeo, nenLapNeo } from './observe-anchor.js';

const thamSo = new URLSearchParams(location.search);
const GIA = thamSo.get('nguon') === 'gia';
const AEC = thamSo.get('aec') !== '0';   // aec=0: tắt khử vọng/lọc ồn/tự chỉnh mức để đo đối chứng (GĐ3)
// T5.48 (GĐ3): đo nói chen. Bật thì sau mỗi tts_stop trang gửi thêm tts_stop_timing (mốc nhận, mốc tiếng im).
const DO_NOI_CHEN = thamSo.get('do_noi_chen') === '1';
const cfg = {
  ...MAC_DINH,
  chuKyMs: Number(thamSo.get('chu_ky')) || MAC_DINH.chuKyMs,
  nguongTiLe: Number(thamSo.get('nguong')) || MAC_DINH.nguongTiLe,
  chatLuongJpeg: Number(thamSo.get('jpeg')) || MAC_DINH.chatLuongJpeg,   // ?jpeg=0.7 để đo đối chứng
  canhDaiToiDa: Number(thamSo.get('canh_dai')) || MAC_DINH.canhDaiToiDa,  // ?canh_dai=1456 để đo đối chứng (T4.73)
};

const $ = (id) => document.getElementById(id);
const t0 = performance.now();
const giay = () => ((performance.now() - t0) / 1000).toFixed(1);
const kb = (b) => `${(b / 1024).toFixed(1)} KB`;

const dongNhatKy = [];   // T5.60: giữ GIOI_HAN.nhatKyDong dòng gần nhất (trước đây chuỗi dài mãi, nối O(n) mỗi dòng)
function nhatKy(dong) {
  const gio = new Date().toLocaleTimeString('vi-VN', { hour12: false });
  const el = $('nhat-ky');
  themCoGioiHan(dongNhatKy, `${gio}  ${dong}`, GIOI_HAN.nhatKyDong);
  el.textContent = `${dongNhatKy.join('\n')}\n`;
  el.scrollTop = el.scrollHeight;
  console.info('[la]', dong);
}

function thongBao(chu) {
  $('thong-bao').textContent = chu;
}

// T5.31: vùng đọc riêng cho trình đọc màn hình: lời nói đã chốt, câu trả lời xong, lúc bắt đầu đếm ngược.
// Không đọc từng mẩu chữ đang stream hay mỗi giây đếm ngược. Xoá rồi ghi lại để câu trùng vẫn được đọc.
let henDoc = null;
function docChoTrinhDoc(chu) {
  const el = $('doc-hoi-thoai');
  el.textContent = '';
  clearTimeout(henDoc);
  henDoc = setTimeout(() => { el.textContent = chu; }, 50);
}

// Đếm cho smoke test và file số đo.
const dem = { qsUngVien: 0, qsHuy: 0, qsYeuCau: 0, qsReset: 0, dungLoaMs: [], audioGui: 0, khungGui: 0, khungYeuCau: 0, khungKhongDoi: 0, ttsNhan: 0, ttsState: {}, ttsStop: 0, xong: 0, biNgat: 0, guiNgay: 0, json: {} };

// ---------- Trạng thái phiên ----------
let phien = 'stopped';   // 'active' | 'stopped' (trang là nơi biết micro có bật thật hay không)
// keep_awake đã xác nhận của máy chủ (websocket.md 4.16); cho = đang chờ xác nhận sau Bắt đầu/Dừng phiên.
const giuThuc = { active: false, supported: false, mode: null, cho: false, daGiu: false };
let mayChuPhien = null;  // trạng thái máy chủ xác nhận gần nhất
let phienMayChuId = null;   // session_id của welcome gần nhất (đổi = phiên mới, số lượt đếm lại từ 1)

// ---------- Màn hình ----------
const mh = {
  stream: null, video: null, tamNhin: false, dangXuLy: false,
  thuDaGui: null, thuTruoc: null, lucGui: -Infinity, lucBatDauDoi: null,
  soMau: 0, soMauKhiAn: 0, cacKhung: [], soKhungGui: 0, thoiDiemGui: [], urlXemTruoc: null, henPhut: null,
  nguon: null, daGuiLanNao: false, seq: 0,
  seqDaGui: null,   // seq của FRAME_IN gần nhất đã gửi trên kết nối này (L-13 frame_unchanged); máy chủ xoá cache thì về null
};
const canvasGui = document.createElement('canvas');
const ctxGui = canvasGui.getContext('2d');
const canvasThu = document.createElement('canvas');
const ctxThu = canvasThu.getContext('2d', { willReadFrequently: true });
const nhip = new Worker('tick-worker.js');
nhip.onmessage = () => layMau({});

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
    g.fillText(`nguồn thử · cảnh ${canh}`, 40, c.height - 40);
    if (thamSo.get('con_tro') === '0') return;   // giả hệ thống không vẽ con trỏ vào khung (T5.21)
    const a = now / 700;
    const x = 800 + 300 * Math.cos(a);
    const y = 500 + 200 * Math.sin(a);
    g.beginPath();
    g.moveTo(x, y); g.lineTo(x, y + 22); g.lineTo(x + 6, y + 16); g.lineTo(x + 15, y + 15);
    g.closePath();
    g.fill();
  };
  ve();
  const hen = setInterval(ve, 100);
  const stream = c.captureStream(10);
  stream.getVideoTracks()[0].addEventListener('ended', () => clearInterval(hen));
  // T5.60: track.stop() không phát 'ended', nên dừng chia sẻ phải tự dừng vòng vẽ (nếu không mỗi lần chọn lại rò 1 timer)
  stream.dungVe = () => clearInterval(hen);
  return stream;
}

function trangThaiNhin() {
  if (!mh.stream) return 'off';
  return mh.tamNhin ? 'paused' : 'on';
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
    // ui-copy 16: hủy hộp thoại không phải lỗi; lỗi khác dùng câu chung, không hiện lỗi trình duyệt nguyên văn
    const chu = e?.name === 'NotAllowedError' ? 'Bạn chưa chia sẻ cửa sổ. Có thể thử chia sẻ lại hoặc tiếp tục hỏi bằng lời.'
      : 'Chưa chia sẻ được cửa sổ. Chọn lại nguồn và kiểm tra quyền Firefox.';
    nhatKy(chu);
    thongBao(chu);
    return;
  }
  const track = mh.stream.getVideoTracks()[0];
  const st = track.getSettings();
  const ln = loaiNguon(st);   // lead 16:30: displaySurface, thiếu thì mediaSource của Firefox
  $('mh-nguon').textContent = `${track.label || '(không tên)'} · ${st.width}×${st.height} · ${chuLoaiNguon(ln)}`;
  veNhacNguon(ln);
  $('mh-con-tro').textContent = { always: 'Luôn hiện', motion: 'Hiện khi di chuyển', never: 'Không hiện' }[st.cursor]
    ?? 'Trình duyệt chưa báo; kiểm tra ảnh xem trước';
  // Không giữ tên cửa sổ để file số đo và giao thức không lộ tiêu đề.
  mh.nguon = { rong: st.width, cao: st.height, displaySurface: st.displaySurface ?? null, mediaSource: st.mediaSource ?? null,
    loai: ln.loai, loaiTu: ln.tu, cursor: st.cursor ?? null, frameRate: st.frameRate ?? null };
  mh.tenNguon = GIA ? 'nguồn thử' : track.label;
  track.addEventListener('ended', chiaSeBiDong);

  mh.video = document.createElement('video');
  mh.video.muted = true;
  mh.video.playsInline = true;
  mh.video.style.cssText = 'position:fixed;left:0;bottom:0;width:2px;height:2px;opacity:0;pointer-events:none';
  document.body.append(mh.video);
  mh.video.srcObject = mh.stream;
  await mh.video.play();

  Object.assign(mh, { thuDaGui: null, thuTruoc: null, lucGui: -Infinity, lucBatDauDoi: null, tamNhin: false, biDong: false });
  nhip.postMessage({ chuKyMs: cfg.chuKyMs });
  mh.henPhut = setInterval(baoCaoPhut, 60000);
  qsDoiNguon();
  nhatKy(`Bắt đầu chia sẻ: ${st.width}×${st.height}. Chu kỳ ${cfg.chuKyMs} ms, ngưỡng ${(cfg.nguongTiLe * 100).toFixed(1)}%.`);
  ketNoi.guiJson({ type: 'controls', vision: 'on', by: 'page' });
  capNhatNut();
  veTheG2();
}

// Hệ thống/Firefox đóng chia sẻ (vd bấm "Dừng chia sẻ" của GNOME). getDisplayMedia cần người bấm nên chỉ nhắc;
// phiên (nghe) vẫn chạy (L-34).
function chiaSeBiDong() {
  if (!mh.stream) return;
  nhatKy('Nguồn chia sẻ đã dừng (từ hệ thống hoặc trình duyệt).');
  dungChiaSe();
  mh.biDong = true;   // nút giữ nhãn "Chọn lại cửa sổ" (ui-copy mục 11)
  capNhatNut();
  thongBao('Cửa sổ đã ngừng chia sẻ. Bấm Chọn lại cửa sổ để nhìn tiếp.');
  $('btn-chia-se').classList.add('nhac');
  if (phien === 'active') document.title = '⚠ Chọn lại cửa sổ · Live Assistant';
}

// T5.21 (G2-05): "di chuột để kiểm". So ảnh xám 640 px của nguồn đang chia sẻ mỗi 200 ms trong 5 s, chỉ trong
// trang (không gửi khung, không gọi model). Thấy vùng nhỏ đổi rồi dời qua ≥3 chỗ → hình có con trỏ.
const kiemCT = { dangChay: false, canvas: document.createElement('canvas'), ketQua: null };
const ctxCT = kiemCT.canvas.getContext('2d', { willReadFrequently: true });
function baoConTro(chu) {
  $('con-tro-chu').textContent = chu;
  $('con-tro-chu').hidden = !chu;
}
async function kiemConTro() {
  if (kiemCT.dangChay) return;
  if (!mh.stream || !mh.video) { baoConTro(CHU_CON_TRO.chuaChiaSe); return; }
  if (mh.tamNhin) { baoConTro(CHU_CON_TRO.tamNhin); return; }
  kiemCT.dangChay = true;
  capNhatNut();
  baoConTro(CHU_CON_TRO.dangKiem);
  const v = mh.video;
  const mau = [];
  let truoc = null;
  const t = performance.now();
  try {
    while (performance.now() - t < KIEM_CON_TRO.thoiGianMs && mh.stream && !mh.tamNhin) {
      if (v.videoWidth) {
        const tn = kichThuocThuNho(v.videoWidth, v.videoHeight, Math.min(KIEM_CON_TRO.rong, v.videoWidth));
        if (kiemCT.canvas.width !== tn.rong || kiemCT.canvas.height !== tn.cao) Object.assign(kiemCT.canvas, { width: tn.rong, height: tn.cao });
        ctxCT.drawImage(v, 0, 0, tn.rong, tn.cao);
        const xam = doSang(ctxCT.getImageData(0, 0, tn.rong, tn.cao).data);
        if (truoc) mau.push(doiTheoONho(truoc, xam, tn.rong, tn.cao));
        truoc = xam;
      }
      await new Promise((ok) => setTimeout(ok, KIEM_CON_TRO.chuKyMs));
    }
    const kl = !mh.stream ? { ketQua: 'chua_du' } : ketLuanConTro(mau);
    kiemCT.ketQua = { ...kl, soMau: mau.length };
    const moTa = { thay: 'có chuyển động giống con trỏ', khong_thay: 'chưa thấy', man_hinh_doi: 'nội dung đang đổi', chua_du: 'chưa đủ hình' }[kl.ketQua];
    nhatKy(`Kiểm con trỏ: ${moTa} (${mau.length} mẫu, ${kl.viTri ?? 0} vị trí, ${kl.mauLon ?? 0} mẫu đổi lớn).`);
    baoConTro(CHU_CON_TRO[kl.ketQua]);
  } finally {
    kiemCT.dangChay = false;
    capNhatNut();
  }
}

// T5.78 (ui-copy 24): nhắc khi nguồn hiện tại là cả màn hình; mediaSource 'screen' thì nhắc chung (lead 16:39). Không chặn,
// không tự đổi nguồn. null = dọn lời nhắc.
function veNhacNguon(ln) {
  const chu = nhacNguon(ln);
  $('nhac-nguon').textContent = chu ?? '';
  $('nhac-nguon').hidden = !chu;
}

function dungChiaSe() {
  nhip.postMessage({ chuKyMs: 0 });
  clearInterval(mh.henPhut);
  const s = mh.stream;
  mh.stream = null;
  mh.seqDaGui = null;
  qsDoiNguon();
  s?.getTracks().forEach((t) => t.stop());
  s?.dungVe?.();
  mh.video?.remove();
  mh.video = null;
  veNhacNguon(null);
  ketNoi.guiJson({ type: 'controls', vision: 'off', by: 'page' });
  capNhatNut();
  veTheG2();
}

function datTamNhin(tam, guiDi) {
  if (!mh.stream || mh.tamNhin === tam) return;
  mh.tamNhin = tam;
  if (tam) mh.seqDaGui = null;   // máy chủ xoá khung khi tạm dừng nhìn
  if (tam) qsLapMoc(); else qsDoiNguon();   // 4.14: tạm dừng giữ enabled nhưng lập mốc mới; tiếp tục nhìn = đổi nguồn
  nhatKy(tam ? 'Tạm dừng nhìn: không lấy khung nữa.' : 'Tiếp tục nhìn.');
  if (guiDi) ketNoi.guiJson({ type: 'controls', vision: tam ? 'paused' : 'on', by: 'page' });
  if (!tam) layMau({ ep: true, ma: REASON.visionResumed });
  capNhatNut();
}

const maHoaJpeg = () => new Promise((ok) => canvasGui.toBlob(ok, 'image/jpeg', cfg.chatLuongJpeg));

// ep: gửi kể cả khi không đổi; ma: reason khi ép; reqId: trả lời frame_request
// khongLoc (T5.76, lead 14:22): frame_request cho câu hỏi — so với khung đã gửi bằng luật ô, không lọc dấu nháy.
// yeuCau (T5.86): {reason, source_epoch, baseline_id, revision} của frame_request, để lập neo tự quan sát.
async function layMau({ ep = false, ma = REASON.button, reqId = 0, khongLoc = false, yeuCau = null }) {
  const v = mh.video;
  if (mh.dangXuLy) return 'ban';
  if (!v || v.readyState < 2 || !v.videoWidth || mh.tamNhin) return false;
  mh.dangXuLy = true;
  try {
    mh.soMau++;
    if (document.visibilityState === 'hidden') mh.soMauKhiAn++;
    const gui = kichThuocGui(v.videoWidth, v.videoHeight, cfg.canhDaiToiDa);
    // T5.76 (review la-voice 3, 5): ảnh so vẽ thẳng từ video với ~12 px gốc mỗi điểm (con trỏ còn thấy ở 2560/3840);
    // canvas gửi 1280 chỉ vẽ khi thật sự gửi khung.
    const tn = kichThuocThuNho(v.videoWidth, v.videoHeight, rongThuNhoTheo(v.videoWidth, cfg));
    if (canvasThu.width !== tn.rong || canvasThu.height !== tn.cao) Object.assign(canvasThu, { width: tn.rong, height: tn.cao });
    ctxThu.imageSmoothingQuality = 'high';
    ctxThu.drawImage(v, 0, 0, tn.rong, tn.cao);
    const thu = doSang(ctxThu.getImageData(0, 0, tn.rong, tn.cao).data);

    const bayGio = performance.now();
    qsMau(thu, tn.rong, tn.cao, bayGio);
    // T5.76: so theo ô, nên con trỏ di chuyển trên nội dung đứng yên cũng là "đổi" (trước đây < 1% → không đổi).
    // Lịch sử ảnh lấy mẫu trong nhapNhayMs để bỏ ô bật/tắt tại chỗ (dấu nháy), lead 14:18.
    mh.lichSuThu = (mh.lichSuThu ?? []).filter((h) => bayGio - h.t <= cfg.nhapNhayMs);
    const cu = mh.lichSuThu.map((h) => h.thu);
    const mDaGui = boNhapNhay(mucDoi(thu, mh.thuDaGui, tn.rong, tn.cao, cfg), thu, cu, tn.rong, tn.cao, cfg);
    const mTruoc = boNhapNhay(mucDoi(thu, mh.thuTruoc, tn.rong, tn.cao, cfg), thu, cu, tn.rong, tn.cao, cfg);
    mh.lichSuThu.push({ t: bayGio, thu });
    const doiVoiDaGui = Math.min(1, mDaGui.tiLe);
    mh.thuTruoc = thu;
    if (!laDoi(mDaGui, cfg)) mh.lucBatDauDoi = null;
    else mh.lucBatDauDoi ??= bayGio;
    const msDangDoi = mh.lucBatDauDoi === null ? 0 : bayGio - mh.lucBatDauDoi;
    // L-13: máy chủ xin khung mà màn hình không đổi so với khung đã gửi thì không gửi lại byte.
    const doiKhiXin = khongLoc ? canKhungMoiKhiXin(thu, mh.thuDaGui, tn.rong, tn.cao, cfg) : laDoi(mDaGui, cfg);
    if (reqId && mh.seqDaGui !== null && !doiKhiXin) {
      // T5.86: lần trả lời observe đầu tiên khớp bộ ba là unchanged → neo vào khung cache với mẫu đã lưu khi gửi nó
      if (nenLapNeo(qs.neo, yeuCau, boBa()) && thuTheoSeq.has(mh.seqDaGui)) {
        qs.neo = { seq: mh.seqDaGui, thu: thuTheoSeq.get(mh.seqDaGui), ...boBa() };
      }
      const meta = qsMeta();
      ketNoi.guiJson({ type: 'frame_unchanged', id: reqId, frame_seq: mh.seqDaGui, t_ms: Date.now(), ...meta });
      if (yeuCau?.reason === 'observe') dem.qsTraLoi = { frame_seq: mh.seqDaGui, khongDoi: true, ...meta };   // cho smoke
      dem.khungKhongDoi++;
      return false;
    }
    const qd = quyetDinhGui({ doiVoiDaGui: mDaGui, doiVoiMauTruoc: mTruoc, msTuLanGui: bayGio - mh.lucGui, msDangDoi, ep }, cfg);
    $('mh-doi').textContent = `${(doiVoiDaGui * 100).toFixed(1)}% so với khung đã gửi, ${Number.isFinite(mDaGui.soO) ? mDaGui.soO : 'mọi'} ô đổi · ${qd.lyDo}`;
    if (!qd.gui) return false;

    if (canvasGui.width !== gui.rong || canvasGui.height !== gui.cao) Object.assign(canvasGui, { width: gui.rong, height: gui.cao });
    ctxGui.imageSmoothingQuality = 'high';
    ctxGui.drawImage(v, 0, 0, gui.rong, gui.cao);
    const batDau = performance.now();
    const blob = await maHoaJpeg();
    const msMaHoa = performance.now() - batDau;
    mh.thuDaGui = thu;
    mh.lucGui = bayGio;
    mh.lucBatDauDoi = null;
    boMocCu(mh.thoiDiemGui, bayGio, GIOI_HAN.cuaSoKhungMs).push(bayGio);   // T5.60: chỉ cần cửa sổ 60 s
    let lyDo = ep ? ma : qd.ma;
    if (lyDo === REASON.first && mh.daGuiLanNao) lyDo = REASON.changedStable;
    mh.soKhungGui++;
    themCoGioiHan(mh.cacKhung, { t: Number(giay()), byte: blob.size, rong: gui.rong, cao: gui.cao, doi: Number(doiVoiDaGui.toFixed(4)), lyDo: qd.lyDo, ma: lyDo, msMaHoa: Math.round(msMaHoa) }, GIOI_HAN.khung);
    if (mh.urlXemTruoc) URL.revokeObjectURL(mh.urlXemTruoc);
    mh.urlXemTruoc = URL.createObjectURL(blob);
    $('xem-truoc').src = mh.urlXemTruoc;
    if (phien === 'active') {
      const seq = mh.seq++;
      // T5.6: frame_meta ngay trước FRAME_IN trả lời frame_request (websocket.md 4.14)
      // T5.86: khung mới trả lời observe đầu tiên khớp bộ ba → neo vào seq này (lần lập neo trả 0/0)
      if (nenLapNeo(qs.neo, yeuCau, boBa())) qs.neo = { seq, thu, ...boBa() };
      if (reqId) {
        const meta = qsMeta();
        ketNoi.guiJson({ type: 'frame_meta', req_id: reqId, frame_seq: seq, ...meta });
        if (yeuCau?.reason === 'observe') dem.qsTraLoi = { frame_seq: seq, khongDoi: false, ...meta };   // cho smoke
      // T5.86: khung tự gửi khi đang có neo: frame_meta req_id 0 ngay trước FRAME_IN để brain biết mức đổi so với neo
      } else if (qs.neo) ketNoi.guiJson({ type: 'frame_meta', req_id: 0, frame_seq: seq, ...qsMeta() });
      const buf = encodeFrameIn(seq, await blob.arrayBuffer(), { width: gui.rong, height: gui.cao, diffBp: doiVoiDaGui * 10000, reason: lyDo, reqId });
      if (ketNoi.guiKhung(buf)) { dem.khungGui++; mh.daGuiLanNao = true; mh.seqDaGui = seq; luuThuSeq(seq, thu); }
      else if (qs.neo?.seq === seq) qs.neo = null;   // T5.86: khung không tới máy chủ thì không làm neo
    }
    capNhatManHinh(bayGio);
    return true;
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
  $('mh-gui').textContent = mh.soKhungGui;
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
  nhatKy(`Phút ${soPhut}: ${n} khung trong 60 s qua; tổng ${mh.soKhungGui} khung / ${mh.soMau} lần lấy mẫu; JPEG tb ${tk ? kb(tk.tb) : '–'}; ${document.visibilityState === 'hidden' ? 'trang đang chạy nền' : 'trang đang hiển thị'}.`);
}

document.addEventListener('visibilitychange', () => nhatKy(document.visibilityState === 'hidden' ? 'Trang đang chạy nền.' : 'Trang đang hiển thị.'));

// ---------- Tự quan sát (T5.6, websocket.md 4.14) ----------
// Trang đo và báo; máy chủ quyết định có xin khung. Mặc định tắt; chỉ chạy khi brain trả observe_config enabled.
const qs = {
  available: false, enabled: false, paused_reason: null, retry_at_ms: null, dangCapNhat: false,
  cfg: { change_bp_min: 800, small_total_bp_min: 100, tile_bp_min: 2500, grid: 4, stable_ms_min: 2000,
    stable_delta_bp: 100, stable_samples: 2, candidate_min_gap_ms: 2000 },
  soMauOnDinh: 0,                        // số lần lấy mẫu liền nhau đổi < stable_delta_bp
  source_epoch: 0, baseline_id: 0, revision: 0,
  moc: null, thuTruoc: null, rong: 0, cao: 0,
  lucDoiLon: 0, lucDoiBatKy: null,      // performance.now() của lần đổi ≥1% / đổi bất kỳ gần nhất
  boMo: null, anhUngVien: null,         // ca mở: bộ ba đã gửi candidate mà chưa reset
  neo: null,                            // T5.86: {seq, thu, source_epoch, baseline_id, revision} — ảnh đã đưa vào LLM
  daGuiBo: new Set(), lucGuiUngVien: -Infinity, yeuCauCho: 0,
};
const boBa = () => ({ source_epoch: qs.source_epoch, baseline_id: qs.baseline_id, revision: qs.revision });
const khoaBo = () => `${qs.source_epoch}:${qs.baseline_id}:${qs.revision}`;
const qsDuDieuKien = () => qs.enabled && phien === 'active' && !!mh.stream && !mh.tamNhin && !mc.tamNghe
  && document.visibilityState === 'visible';

function qsLapMoc(moc = null) {
  qs.baseline_id++;
  qs.revision = 0;
  qs.moc = moc;
  qs.boMo = null;
  qs.anhUngVien = null;
  qs.neo = null;            // T5.86: reset hợp lệ / đổi nguồn / bộ ba mới xoá neo
}

function qsHuy(reason) {
  qs.revision++;
  qs.boMo = null;
  qs.anhUngVien = null;
  qs.neo = null;
  dem.qsHuy++;
  ketNoi.guiJson({ type: 'observe_invalidate', ...boBa(), reason, t_ms: Date.now() });
}

// Đổi nguồn (chia sẻ mới, chọn lại, đổi kích thước, tiếp tục nhìn, session_start, kết nối lại).
function qsDoiNguon() {
  const dangMo = qs.boMo !== null || qs.yeuCauCho > 0;
  qs.source_epoch++;
  qsLapMoc();
  if (qs.enabled && dangMo) {
    dem.qsHuy++;
    ketNoi.guiJson({ type: 'observe_invalidate', ...boBa(), reason: 'source', t_ms: Date.now() });
  }
}

function qsSoDo(bayGio = performance.now()) {
  const t = qs.thuTruoc;
  const o = qs.moc && t ? doiTheoO(t, qs.moc, qs.rong, qs.cao, qs.cfg.grid, qs.cfg.tile_bp_min) : null;
  return {
    change_bp: qs.moc && t ? Math.round(tiLeDoi(t, qs.moc) * 10000) : null,
    tile_max_bp: o ? o.maxBp : null,
    tiles_changed: o ? o.soO : null,
    stable_ms: t ? Math.round(bayGio - qs.lucDoiLon) : null,
    visual_idle_ms: qs.lucDoiBatKy === null ? null : Math.round(bayGio - qs.lucDoiBatKy),
    visible: document.visibilityState === 'visible',
  };
}

// Metadata gửi kèm mọi lần trả lời frame_request (frame_meta / frame_unchanged).
function qsMeta() {
  const { change_bp, tile_max_bp, stable_ms, visual_idle_ms, visible } = qsSoDo();
  // T5.86: candidate_ref + mức đổi so với neo (null khi chưa có neo của bộ ba hiện tại)
  return { ...boBa(), change_bp, tile_max_bp, stable_ms, visual_idle_ms, visible,
    ...metaNeo(qs.neo, boBa(), qs.thuTruoc, qs.rong, qs.cao, qs.cfg) };
}

// T5.86: mẫu xám của các khung đã gửi theo seq (để lập neo khi lần trả lời observe đầu là frame_unchanged).
const thuTheoSeq = new Map();
function luuThuSeq(seq, thu) {
  thuTheoSeq.set(seq, thu);
  while (thuTheoSeq.size > 8) thuTheoSeq.delete(thuTheoSeq.keys().next().value);
}

// Gọi ở mỗi lần lấy mẫu với ảnh xám thu nhỏ hiện tại.
function qsMau(thu, rong, cao, bayGio) {
  if (!qs.enabled) { qs.thuTruoc = thu; return; }
  if (qs.thuTruoc && (rong !== qs.rong || cao !== qs.cao)) qsDoiNguon();   // đổi kích thước nguồn
  qs.rong = rong; qs.cao = cao;
  const truoc = qs.thuTruoc && qs.thuTruoc.length === thu.length ? qs.thuTruoc : null;
  if (!truoc || coDoiBatKy(thu, truoc)) qs.lucDoiBatKy = bayGio;
  if (!truoc || tiLeDoi(thu, truoc) * 10000 >= qs.cfg.stable_delta_bp) { qs.lucDoiLon = bayGio; qs.soMauOnDinh = 0; }
  else qs.soMauOnDinh++;
  qs.thuTruoc = thu;
  if (!qsDuDieuKien()) return;
  const onDinh = bayGio - qs.lucDoiLon >= qs.cfg.stable_ms_min && qs.soMauOnDinh >= qs.cfg.stable_samples;
  if (!qs.moc) { if (onDinh) qs.moc = thu; return; }               // mốc chuẩn: không gửi, không gọi model
  if (qs.boMo !== null) {
    // T5.86: huỷ khi đổi NỘI DUNG vượt cổng (800 bp, hoặc 100 bp kèm ô 2500 bp), so với neo; chưa có neo thì so với
    // mẫu lúc gửi candidate. Con trỏ di chuyển ở dưới cổng nên không huỷ quan sát.
    const goc = qs.neo?.thu ?? qs.anhUngVien;
    if (goc && vuotCong(mucDoiSoVoi(thu, goc, rong, cao, qs.cfg), qs.cfg)) qsHuy('changed');
    return;
  }
  if (!onDinh || bayGio - qs.lucGuiUngVien < qs.cfg.candidate_min_gap_ms || qs.daGuiBo.has(khoaBo())) return;
  const sd = qsSoDo(bayGio);
  const du = sd.change_bp >= qs.cfg.change_bp_min
    || (sd.change_bp >= qs.cfg.small_total_bp_min && sd.tile_max_bp >= qs.cfg.tile_bp_min);
  if (!du) return;
  themSetCoGioiHan(qs.daGuiBo, khoaBo(), GIOI_HAN.boDaGui);   // T5.60: trước đây lớn dần cả phiên
  qs.boMo = khoaBo();
  qs.anhUngVien = thu;
  qs.lucGuiUngVien = bayGio;
  dem.qsUngVien++;
  ketNoi.guiJson({ type: 'observe_candidate', ...boBa(), ...sd, frame_seq: mh.seqDaGui, t_ms: Date.now() });
}

function qsCauHinh(c) {
  if (!c) return;
  const bat = !!c.enabled && !!c.available;
  qs.available = !!c.available;
  qs.paused_reason = c.paused_reason ?? null;
  qs.retry_at_ms = typeof c.retry_at_ms === 'number' ? c.retry_at_ms : null;
  qs.dangCapNhat = false;
  for (const k of Object.keys(qs.cfg)) if (typeof c[k] === 'number') qs.cfg[k] = c[k];
  if (bat && !qs.enabled) qsLapMoc();
  if (!bat) { qs.boMo = null; qs.anhUngVien = null; qs.neo = null; }
  qs.enabled = bat;
  veQuanSat();
}

function veQuanSat() {
  const nut = $('btn-quan-sat');
  nut.hidden = !qs.available;
  nut.textContent = qs.enabled ? 'Tự quan sát: Bật' : 'Tự quan sát: Tắt';
  nut.classList.toggle('dang-bat', qs.enabled);
  const { chu, goiY } = chuQuanSat({
    available: qs.available, enabled: qs.enabled, dangCapNhat: qs.dangCapNhat, paused_reason: qs.paused_reason,
    // giờ máy chủ → giờ trang; chưa căn được đồng hồ bằng ping thì bỏ dòng hẹn (ui-copy mục 8)
    retry_at_trang: qs.retry_at_ms === null || !ketNoi.dongHo ? null : ketNoi.sangGioTrang(qs.retry_at_ms),
    phienChay: phien === 'active', coNguon: !!mh.stream, tamNhin: mh.tamNhin, tamNghe: mc.tamNghe,
    hien: document.visibilityState === 'visible',
    dangTroChuyen: cho.turn !== null || ['user_speaking', 'thinking', 'speaking'].includes(trangThaiXuLy),
  });
  $('quan-sat-chu').textContent = [chu, goiY].filter(Boolean).join(' ');
  $('quan-sat-chu').hidden = !chu;
}

document.addEventListener('visibilitychange', () => {
  veQuanSat();
  if (document.visibilityState === 'hidden' && qs.enabled && (qs.boMo !== null || qs.yeuCauCho > 0)) qsHuy('hidden');
});

// ---------- Micro ----------
const mc = {
  ctx: null, node: null, stream: null, nguonGiaCtx: null, tamNghe: false,
  soGoi: 0, goiGiayTruoc: 0, goiMoiGiay: 0, tongBinhPhuong: 0, soMauDo: 0, dbCuoi: -Infinity,
  ghi: null, urlWav: null, seq: 0,
};

async function nguonMicroGia() {
  // Tiếng giả: âm 220 Hz, bật/tắt theo chu kỳ `mic_chu_ky` giây (nửa có tiếng, nửa im), giống nhịp hỏi đáp.
  // `mic_chu_ky=0`: im, chỉ có tiếng khi gọi window.__laDieuKhien.noiGia(ms) (cho smoke test chắc chắn).
  const chuKy = Number(thamSo.get('mic_chu_ky') ?? 8);
  const ctx = new AudioContext();
  const osc = new OscillatorNode(ctx, { frequency: 220 });
  const gain = new GainNode(ctx, { gain: chuKy > 0 ? 0.15 : 0 });
  if (chuKy > 0) {
    const lfo = new OscillatorNode(ctx, { type: 'square', frequency: 1 / chuKy });
    lfo.connect(new GainNode(ctx, { gain: 0.15 })).connect(gain.gain);
    lfo.start();
  }
  const dich = new MediaStreamAudioDestinationNode(ctx);
  osc.connect(gain).connect(dich);
  osc.start();
  mc.nguonGiaCtx = ctx;
  mc.gainGia = gain;
  return dich.stream;
}

function noiGia(ms) {
  const g = mc.gainGia?.gain;
  if (!g) return false;
  const t = mc.nguonGiaCtx.currentTime;
  g.setValueAtTime(0.3, t);
  g.setValueAtTime(0, t + ms / 1000);
  return true;
}

async function batMicro() {
  // Chỉ cho smoke (giaLapMoMicroLoi): giả lập lần mở micro bị lỗi để kiểm trạng thái "Micro chưa sẵn sàng".
  if (mc.thuLoiMo > 0) { mc.thuLoiMo--; throw new DOMException('giả lập', 'NotReadableError'); }
  mc.stream = GIA
    ? await nguonMicroGia()
    : await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: AEC, noiseSuppression: AEC, autoGainControl: AEC, channelCount: 1 },
      });
  mc.ctx = new AudioContext();
  // L-34: máy thức dậy/đổi thiết bị có thể làm AudioContext treo; phiên còn bật thì cho chạy lại.
  mc.ctx.onstatechange = () => { if (phien === 'active' && mc.ctx && mc.ctx.state !== 'running' && mc.ctx.state !== 'closed') mc.ctx.resume().catch(() => {}); };
  mc.stream.getAudioTracks()[0].addEventListener('ended', () => micBiDong());
  await mc.ctx.audioWorklet.addModule('pcm-worklet.js');
  const src = mc.ctx.createMediaStreamSource(mc.stream);
  mc.node = new AudioWorkletNode(mc.ctx, 'pcm-16k', { numberOfInputs: 1, numberOfOutputs: 1, channelCount: 1, channelCountMode: 'explicit' });
  mc.node.port.onmessage = (e) => nhanGoi(e.data.goi);
  // Nối ra loa qua gain 0 để đồ thị âm thanh chắc chắn chạy; không phát gì ra loa.
  src.connect(mc.node).connect(new GainNode(mc.ctx, { gain: 0 })).connect(mc.ctx.destination);
  await mc.ctx.resume();
  mc.tamNghe = false;
  const st = mc.stream.getAudioTracks()[0].getSettings();
  $('tb-mic').textContent = GIA ? 'nguồn thử' : mc.stream.getAudioTracks()[0].label || CHU_THIET_BI.micKhongTen;
  kiemTB.mau = [];
  $('mc-tan-so').textContent = `${mc.ctx.sampleRate} Hz → 16000 Hz`;
  // ui-copy 16: theo số thật trình duyệt báo; undefined là "Chưa rõ", không phải Tắt
  const bt = (v) => (v === true ? 'Bật' : v === false ? 'Tắt' : 'Chưa rõ');
  $('mc-loc').textContent = GIA ? 'nguồn thử'
    : `Khử vọng: ${bt(st.echoCancellation)} · Giảm ồn: ${bt(st.noiseSuppression)} · Tự chỉnh mức micro: ${bt(st.autoGainControl)}`;
  nhatKy(`Micro đã bật (${mc.ctx.sampleRate} Hz).${AEC ? '' : ' Đã tắt khử vọng, giảm ồn và tự chỉnh mức micro để đo đối chứng.'}`);
}

// L-34: micro bị đóng ngoài ý muốn (rút tai nghe, đổi thiết bị, máy thức dậy) mà phiên còn bật: tự mở lại.
let lanMoLaiMic = 0;
let dangMoLaiMic = false;
async function micBiDong() {
  if (phien !== 'active' || !mc.stream) return;
  const tamNghe = mc.tamNghe;
  lanMoLaiMic = 0;
  dangMoLaiMic = true;
  nhatKy('Micro bị đóng; đang mở lại…');
  tatMicro();
  veNghe(); veDai(); nguonNho?.phat();
  try {
    for (; phien === 'active' && lanMoLaiMic < 20; lanMoLaiMic++) {
      try {
        await batMicro();
        if (phien !== 'active') { tatMicro(); return; }
        lanMoLaiMic = 0;
        if (tamNghe) datTamNghe(true, false);
        nhatKy('Đã mở lại micro.');
        capNhatNut();
        return;
      } catch (e) {
        tatMicro();   // lần mở mới có thể lỗi sau getUserMedia; không để stream dở dang thành "Đang nghe"
        thongBao(cauLoiMicro(e));
        veNghe(); veDai(); nguonNho?.phat();
        if (lanMoLaiMic + 1 < 20 && phien === 'active') await new Promise((r) => setTimeout(r, 3000));
      }
    }
  } finally {
    dangMoLaiMic = false;
    veNghe(); veDai(); nguonNho?.phat();   // hết thử: bỏ lời hứa "Đang thử", không tạm dừng thay người dùng
  }
}

function tatMicro() {
  mc.stream?.getTracks().forEach((t) => t.stop());   // tắt hẳn: đèn micro của hệ thống tắt
  mc.ctx?.close();
  mc.nguonGiaCtx?.close();
  Object.assign(mc, { stream: null, ctx: null, node: null, nguonGiaCtx: null, gainGia: null, ghi: null });
  $('muc-am').value = -60;
  Object.assign(kiemTB, { mau: [], cuoi: null, dinhGiu: -90 });
  $('tb-vach').style.width = '0%';
  $('tb-dinh').style.left = '0%';
}

// T5.26: kiểm micro và loa trong trang (không gửi đi, không gọi TTS).
const kiemTB = { mau: [], cuoi: null, cho: false, dinhGiu: -90, amThu: 0, chanGuiDen: 0 };
function veVachMic() {
  kiemTB.cho = false;
  const m = kiemTB.cuoi;
  if (!m) return;
  kiemTB.dinhGiu = Math.max(m.dinhDb, kiemTB.dinhGiu - 1.5);   // đỉnh tụt chậm cho dễ nhìn
  $('tb-vach').style.width = `${phanTramVach(m.rmsDb)}%`;
  $('tb-dinh').style.left = `${phanTramVach(kiemTB.dinhGiu)}%`;
}
function veKiemMic() {
  const kl = danhGiaMic(kiemTB.mau);
  $('tb-mic-chu').textContent = !mc.stream ? CHU_THIET_BI.chuaBatMic : mc.tamNghe ? CHU_THIET_BI.tamNghe : CHU_THIET_BI[kl.ketQua];
  kiemTB.ketLuan = kl;
  // T5.31: meter cho trình đọc màn hình (cập nhật 2 lần/giây, không phải mỗi khung hình)
  const m = kiemTB.cuoi;
  const vm = $('tb-vach-mic');
  vm.setAttribute('aria-valuenow', String(m ? Math.max(-60, Math.round(m.rmsDb)) : -60));
  // ui-copy 18: tín hiệu thấp không có nghĩa là hoàn toàn không có tiếng; số cùng giá trị aria-valuenow
  vm.setAttribute('aria-valuetext', !m ? 'Chưa có số đo' : m.rmsDb <= -60 ? 'Mức âm rất thấp'
    : `${Math.round(m.rmsDb)} đề xi ben so với mức tối đa`);
}
setInterval(veKiemMic, 500);

async function phatAmThu() {
  $('tb-loa-chu').textContent = CHU_THIET_BI.dangPhat;
  try {
    player.chuanBi();
    const ctx = player.ctx;
    $('tb-loa').textContent = ctx.sinkId ? 'thiết bị đã chọn trong trình duyệt' : CHU_THIET_BI.loaMacDinh;
    const t = ctx.currentTime + 0.05;
    for (const [i, f] of [[0, 880], [1, 1320]]) {
      const o = new OscillatorNode(ctx, { frequency: f });
      const g = new GainNode(ctx, { gain: 0 });
      g.gain.setValueAtTime(0, t + i * 0.25);
      g.gain.linearRampToValueAtTime(0.25, t + i * 0.25 + 0.01);
      g.gain.exponentialRampToValueAtTime(0.001, t + i * 0.25 + 0.2);
      o.connect(g).connect(player.ra);
      o.start(t + i * 0.25);
      o.stop(t + i * 0.25 + 0.22);
    }
    // Micro sẽ nghe lại âm thử qua loa: không gửi gói micro trong lúc phát để không thành lượt nói.
    kiemTB.chanGuiDen = performance.now() + 900;
    kiemTB.amThu++;
    await new Promise((ok) => setTimeout(ok, 600));
    $('tb-loa-chu').textContent = CHU_THIET_BI.daPhat;
  } catch (e) {
    nhatKy(CHU_THIET_BI.loiPhat);   // ui-copy 17: không hiện e.name
    $('tb-loa-chu').textContent = CHU_THIET_BI.loiPhat;
  }
}

function nhanGoi(goi) {
  mc.soGoi++;
  kiemTB.cuoi = mucGoi(goi);
  kiemTB.mau.push(kiemTB.cuoi);
  if (kiemTB.mau.length > KIEM_MIC.cuaSoGoi) kiemTB.mau.shift();
  if (!kiemTB.cho) { kiemTB.cho = true; requestAnimationFrame(veVachMic); }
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
  if (phien === 'active' && !mc.tamNghe && ketNoi.sanSang && performance.now() >= kiemTB.chanGuiDen) {
    ketNoi.guiAmThanh(encodeAudioIn(mc.seq++, goi));
    dem.audioGui++;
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

function datTamNghe(tam, guiDi) {
  if (!mc.stream || mc.tamNghe === tam) return;
  mc.tamNghe = tam;
  mc.stream.getAudioTracks().forEach((t) => (t.enabled = !tam));
  mc.node?.port.postMessage({ loai: 'nghe', bat: !tam });
  qsLapMoc();
  veQuanSat();
  if (guiDi) ketNoi.guiJson({ type: 'controls', listen: tam ? 'paused' : 'on', by: 'page' });
  nhatKy(tam ? 'Tạm dừng nghe.' : 'Tiếp tục nghe.');
  capNhatNut();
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
  capNhatNut();
  nhatKy(`Ghi thử xong: ${(soMau / 16000).toFixed(2)} s (chỉ trong trang, chưa lưu file).`);
}

// ---------- Phiên: Bắt đầu / Dừng phiên / Dừng câu trả lời ----------
function trangThaiTrang() {
  const latency = mc.stream?.getAudioTracks()[0]?.getSettings().latency;
  return {
    audio_in: { format: 's16le', rate: 16000, frame_ms: 20, input_latency_ms: typeof latency === 'number' ? Math.round(latency * 10000) / 10 : null },
    audio_out: player.doTre(),
    audio_device: { headphones: $('tai-nghe').checked },   // T5.2: tai nghe → full-duplex; loa → half-duplex (L-09)
    session: phien,
    controls: { vision: trangThaiNhin(), listen: mc.tamNghe ? 'paused' : 'on' },
    sharing: mh.stream ? { active: true, width: mh.nguon?.rong, height: mh.nguon?.cao, surface: mh.nguon?.displaySurface } : { active: false },
  };
}

// ui-copy 16: chỉ nói thiếu quyền khi trình duyệt báo đúng nguyên nhân đó.
function cauLoiMicro(e) {
  return e?.name === 'NotAllowedError' || e?.name === 'SecurityError'
    ? 'Chưa được phép dùng micro. Cho phép micro trong Firefox rồi thử lại.'
    : 'Chưa mở được micro. Kiểm tra kết nối, quyền Firefox và micro đang chọn rồi thử lại.';
}

async function batDau(by = 'button') {
  if (phien === 'active') return;
  $('btn-bat-dau').disabled = true;
  try {
    await batMicro();
  } catch (e) {
    nhatKy(cauLoiMicro(e));
    thongBao(cauLoiMicro(e));
    capNhatNut();
    return;
  }
  phien = 'active';
  giuThuc.cho = giuThuc.supported;  // chờ máy chủ xác nhận đã chặn; chưa có xác nhận thì không báo gì
  qsDoiNguon();
  player.chuanBi();
  $('gioi-thieu').open = false;
  thongBao('');
  ketNoi.guiJson({ type: 'session_start', by, ...trangThaiTrang() });
  if (mh.stream) layMau({ ep: true, ma: mh.daGuiLanNao ? REASON.visionResumed : REASON.first });
  nhatKy('Bắt đầu phiên.');
  capNhatNut();
}

// Dừng tại chỗ trước, không chờ máy chủ (websocket.md mục 4.5).
function dungPhien(by = 'button', guiDi = true) {
  if (phien === 'stopped' && !mc.stream && !mh.stream) return;
  phien = 'stopped';
  mh.biDong = false;
  giuThuc.cho = giuThuc.active;    // chờ máy chủ xác nhận đã bỏ chặn
  anDemNguoc();
  player.dung();
  tatMicro();
  if (mh.stream) dungChiaSe();
  if (guiDi) ketNoi.guiJson({ type: 'session_stop', by });
  nhatKy('Đã dừng phiên.');
  thongBao('Đã dừng phiên. Bấm Bắt đầu để mở lại.');
  capNhatNut();
}

function dungTraLoi(reason) {
  player.dung();
  tamThoi = 'Đã hủy câu trả lời';
  veXuLy();
  ketNoi.guiJson({ type: 'interrupt', reason });
  nhatKy('Đã hủy câu trả lời.');
}

// ---------- Câu chữ trạng thái (docs/spec/ui-copy.md) ----------
let trangThaiXuLy = 'idle';
let tinhNang = { barge_in: false };     // welcome.features; thiếu thì không hứa nói chen (review la-voice T3)
let luotMau = null;                     // T5.93: số lượt của Nghe thử đang chờ/phát (không phải lượt hội thoại)
let dangPhatMau = false;
let luotDangNoi = null;                 // turn của state speaking gần nhất (lượt thường), để kiểm tts_stop barge_in
let tamThoi = null;                     // "Đã gửi câu hỏi." / "Đã hủy câu trả lời" tới khi state đổi
let luotHienTai = null;
const thongTinLuot = new Map();         // turn → {think_hard, draft, answered_by} (turn_info của brain)
// T5.44: trần tiền ngày. Tin cost là nguồn chính (today/day_cap); notice budget_80/100 và state budget_paused bổ sung.
// Brain gửi cost trước rồi mới gửi notice, nên mỗi tin cost đặt lại mức theo notice.
let chiPhiCuoi = null;
let mucTranThongBao = null;
let hoSoDaXacNhan = null;                // tên hồ sơ theo welcome/profile của máy chủ (không theo ô chọn đang chờ)
let nguonNho = null;                    // T5.94: nguồn trạng thái cho cửa sổ thu gọn (mini-bridge.js)
const nho = { cau: null, noiChen: false };   // T5.94: câu trả lời gần nhất; vừa có tts_stop barge_in
let modelCuoi = null;                   // cost.last.llm_model của lượt gần nhất
// T5.57: nguồn trả lời dự phòng. dangThu: {turn, name} từ notice llm_provider_fallback của lượt chưa xong;
// nguonCuoi: trường nguồn trong assistant_done của lượt vừa rồi (null với lượt thường hoặc khi cờ tắt).
let nguonDangThu = null;
let nguonCuoi = null;

function mucTranHienTai() {
  return mucCaoNhat(mucTheoChiPhi(chiPhiCuoi), mucTranThongBao, trangThaiXuLy === 'budget_paused' ? 'cham' : null);
}

function veTranTien() {
  const muc = mucTranHienTai();
  $('den-tran-tien').textContent = muc ? CAU_TRAN[muc] : '';
  $('den-tran-tien').hidden = !muc;
}

function veModel() {
  const them = chuNguonDuPhong(nguonDangThu, nguonCuoi);
  $('den-model').textContent = chuModel(caiDat.modelDangDung(), modelCuoi, caiDat.tenModel) + (them ? ` · ${them}` : '');
  nguonNho?.phat();   // T5.94: báo cửa sổ thu gọn
}

// Ô Nghe (la-po R01, review la-voice T1): dùng loa (không nói chen) thì micro nghỉ khi trợ lý đang nói, kể cả mẫu Nghe thử.
function veNghe() {
  $('den-nghe').textContent = !mc.stream ? (phien === 'active' ? 'Micro chưa sẵn sàng' : mc.soGoi ? 'Đã dừng phiên' : 'Chưa bắt đầu')
    : mc.tamNghe ? 'Đã tạm dừng nghe'
    : !tinhNang.barge_in && (trangThaiXuLy === 'speaking' || dangPhatMau) ? 'Tạm nghỉ khi trợ lý nói' : 'Đang nghe';
}

// T5.91 M3: dải trạng thái lượt trên khung hội thoại (artboard 2, ui-copy 26). Chữ và màu cùng đổi.
function moTaDai() {
  if (phien !== 'active' || !ketNoi.sanSang) return null;
  if (!mc.stream) return { sac: 'canh-bao', tieuDe: 'Micro chưa sẵn sàng.', moTa: dangMoLaiMic
    ? 'Đang thử mở lại; phiên vẫn bật.'
    : 'Chưa mở lại được micro. Kiểm tra micro rồi bấm Dừng phiên và Bắt đầu để thử lại.' };   // la-po audit 2fd0b6e
  if (mucTranHienTai() === 'cham') return { sac: 'canh-bao', tieuDe: 'Đã chạm trần tiền.', moTa: 'Phiên vẫn bật nhưng chưa thể trả lời.' };
  if (mc.tamNghe) return { sac: 'tam', tieuDe: 'Đã tạm dừng nghe', moTa: 'Lời nói lúc này không thành câu hỏi. Phiên vẫn bật.', nut: 'Tiếp tục nghe' };
  if (cho.turn !== null) {
    const giay = Math.max(0, Math.ceil((cho.commitAtTrang - Date.now()) / 1000));
    return { sac: 'cho', tieuDe: 'Đang chờ bạn nói tiếp', moTa: thongTinLuot.get(cho.turn)?.draft === 'drafting'
      ? 'Trợ lý đang soạn sẵn. Bạn nói tiếp thì bản soạn được bỏ.' : `Bạn có thể nói tiếp; còn ${giay} giây trước khi gửi.` };
  }
  if (nho.noiChen && tinhNang.barge_in) return { sac: 'chen', tieuDe: 'Bạn vừa nói chen', moTa: 'Đã ngừng câu trả lời trước. Bạn cứ nói tiếp.' };
  if (trangThaiXuLy === 'speaking') {
    return { sac: 'noi', tieuDe: 'Đang nói', nut: 'Hủy câu trả lời', moTa: tinhNang.barge_in
      ? 'Bạn có thể nói chen, hoặc bấm Hủy câu trả lời hay Esc.' : 'Bấm Hủy câu trả lời hoặc Esc để ngừng lời này.' };
  }
  if (trangThaiXuLy === 'thinking') return { sac: 'cho', tieuDe: 'Đang chuẩn bị câu trả lời…', moTa: '', nut: 'Hủy câu trả lời' };
  // R09: Nghe thử bằng loa: micro đang nghỉ, không mời nói (cùng chữ với ô Nghe)
  if (dangPhatMau && !tinhNang.barge_in) return { sac: 'tam', tieuDe: 'Tạm nghỉ khi trợ lý nói', moTa: '' };
  const giay = chuSoGiay(Number(tinhNang.end_of_turn_ms) || 5000);   // la-po a7ab898: 1500 ms → "1,5"
  return { sac: 'nghe', tieuDe: 'Đang nghe', moTa: `Nói xong, im khoảng ${giay} giây để gửi. Muốn gửi sớm, bấm Gửi ngay.` };
}
function veDai() {
  const d = moTaDai();
  $('dai-trang-thai').hidden = !d;
  if (!d) return;
  $('dai-trang-thai').dataset.sac = d.sac;
  $('dai-tieu-de').textContent = d.tieuDe;
  $('dai-mo-ta').textContent = d.moTa;
  $('dai-nut').hidden = !d.nut;
  $('dai-nut').textContent = d.nut ?? '';
}

function veXuLy() {
  let chu;
  if (phien !== 'active') chu = mc.soGoi ? 'Đã dừng phiên. Bấm Bắt đầu để mở lại.' : 'Chưa bắt đầu';
  else if (cho.turn !== null) chu = `Đang chờ bạn nói tiếp — còn ${Math.max(0, Math.ceil((cho.commitAtTrang - Date.now()) / 1000))} giây.`;
  else if (tamThoi) chu = tamThoi;
  else {
    const info = thongTinLuot.get(luotHienTai) ?? {};
    chu = {
      idle: mc.tamNghe ? 'Đã tạm dừng nghe' : 'Đang nghe',
      user_speaking: 'Đang nhận lời nói…',
      // L-36: model nặng tạm là Haiku; trang không biết model thật nên không ghi "Đang nghĩ kỹ…".
      // Chữ về model đến từ notice thinking_deep của brain.
      thinking: 'Đang chuẩn bị câu trả lời…',
      // Chỉ hứa nói chen khi máy chủ báo tính năng này đang bật (half_duplex thì không).
      speaking: tinhNang.barge_in ? 'Đang trả lời — bạn có thể nói chen.' : 'Đang trả lời…',
      budget_paused: 'Phiên vẫn bật — đã chạm trần tiền hôm nay, tạm ngừng trả lời.',
      stopped: 'Đã dừng phiên. Bấm Bắt đầu để mở lại.',
      error: 'Dịch vụ trả lời đang gặp lỗi. Bạn có thể thử lại sau.',
    }[trangThaiXuLy] ?? '–';
  }
  $('den-xu-ly').textContent = chu;
  if (cho.turn !== null) $('dem-nguoc-chu').textContent = chu;
  if (qs.available) veQuanSat();
  // Bản soạn nền (L-17/L-22): chỉ hiện trạng thái, không hiện nội dung đang đệm.
  const draft = cho.turn !== null ? thongTinLuot.get(cho.turn)?.draft : null;
  const soan = draft === 'drafting' ? 'Đang chuẩn bị câu trả lời, chưa phát. Bạn vẫn có thể nói tiếp.'
    : draft === 'limit' ? 'Vẫn đang nghe. Câu trả lời sẽ được chuẩn bị khi bạn gửi.'
    : phien === 'active' && mucTranHienTai() === 'cham'
      ? 'Nghe/nhìn giữ theo lựa chọn hiện tại. Không có cuộc gọi API trả tiền mới. Bạn vẫn có thể tạm dừng hoặc Dừng phiên.' : '';
  $('soan-nen').textContent = soan;
  $('soan-nen').hidden = !soan;
  veTranTien();
  veDai();
  nguonNho?.phat();   // T5.94: báo cửa sổ thu gọn
}

// Câu chữ cho notice theo code (ui-copy mục 4–5; budget_80/100 theo mục 16).
const CAU_THONG_BAO = {
  budget_80: CAU_TRAN.gan,
  // ui-copy 23 (T5.57)
  llm_provider_fallback: 'Nguồn trả lời chính đang lỗi. Đang thử nguồn dự phòng; tiền vẫn tính trong trần ngày chung.',
  budget_100: CAU_TRAN.cham,
  budget_insufficient: 'Ngân sách còn lại chưa đủ cho lần gọi tiếp theo. Phiên vẫn bật, chưa thể trả lời.',
  budget_unknown: 'Chưa xác nhận được ngân sách còn lại của cả team. Phiên vẫn bật, tạm ngừng gọi API trả tiền.',
  llm_drain_incomplete: 'Chi phí chưa được xác nhận đủ. Đang tạm tính cả khoản dự phòng; cần đối soát với shop.',
  bad_packet: 'Dữ liệu gửi chưa hợp lệ. Thử lại thao tác vừa rồi.',
  server_error: 'Máy chủ chưa xử lý được yêu cầu. Bạn có thể thử lại sau.',
  provider_error: 'Dịch vụ trả lời đang gặp lỗi. Bạn có thể thử lại sau.',
  tts_fallback: 'Đang dùng giọng đọc dự phòng. Chất giọng có thể khác.',
  tts_fallback_local: 'Đang dùng giọng Piper trong máy. Chất giọng có thể khác.',
  tts_failed: 'Chưa phát được giọng đọc. Bạn vẫn có thể đọc câu trả lời bên dưới.',
  stt_dropped: 'Tôi chưa nghe rõ. Bạn nói lại câu vừa rồi nhé.',
  // ui-copy mục 12 (voice.md mục 13)
  stt_recovering: 'Nhận giọng nói gặp lỗi. Đang khôi phục; phiên vẫn bật. Chờ thông báo sẵn sàng rồi nói lại.',
  stt_recovered: 'Nhận giọng nói đã hoạt động lại. Bạn có thể nói lại câu vừa bị bỏ.',
  stt_unavailable: 'Chưa khôi phục được nhận giọng nói. Phiên vẫn bật, đang tự thử lại.',
  slow: 'Câu trả lời đang chậm. Bạn có thể dừng chờ và thử lại.',
  turn_cancelled: 'Đã hủy câu trả lời',
  no_current_frame: 'Chưa có hình mới. Trợ lý chưa thể xác nhận nội dung hiện tại.',
  // ui-copy mục 13 (L-37): VieNeu trong máy và tầng shop
  tts_local_recovering: 'Đang khôi phục giọng VieNeu trong máy.',
  tts_local_ready: 'Giọng VieNeu trong máy đã sẵn sàng.',
  tts_text_sent: 'Đã gửi chữ câu trả lời sang dịch vụ đọc dự phòng của shop.',
  session_stopped: 'Đã dừng phiên. Bấm Bắt đầu để mở lại.',
};

// Câu cho notice: theo mã (ui-copy); giọng dự phòng nêu engine đã xác nhận; too_large của câu hỏi giữ câu máy chủ
// (có giới hạn ký tự); mã lạ dùng message của máy chủ.
const TEN_GIONG_DU_PHONG = { openai: 'OpenAI', gemini: 'Gemini' };
function cauThongBao(m) {
  if (m.code === 'tts_fallback' && TEN_GIONG_DU_PHONG[m.engine]) {
    return `Đang dùng giọng đọc dự phòng ${TEN_GIONG_DU_PHONG[m.engine]}. Chất giọng có thể khác.`;
  }
  if (m.code === 'too_large' || (m.code === 'bad_packet' && m.message === 'Chưa có câu hỏi để gửi.')) {
    return m.message || 'Dữ liệu gửi quá lớn nên đã bỏ. Thử lại với nội dung ngắn hơn.';
  }
  return CAU_THONG_BAO[m.code] ?? m.message;
}

function veHeThong(h) {
  const loi = (h.problems ?? []).join('; ');
  $('den-he-thong').textContent = h.status === 'ready' ? 'Sẵn sàng'
    : h.status === 'degraded' ? 'Hệ thống chạy được nhưng có chức năng chưa sẵn sàng.'
    : h.status === 'error' ? 'Phần nghe hoặc đọc chưa sẵn sàng. Nhờ người phụ trách kiểm tra.'
    : 'Đang khởi động phần nghe và đọc…';
  $('den-he-thong').title = loi;   // chi tiết kỹ thuật chỉ ở gợi ý khi rê chuột, không ở dòng chính
}

function veChiPhi(m) {
  const d = (x) => `${Math.round(x).toLocaleString('vi-VN')}đ`;
  const chinh = [];
  if (typeof m.session !== 'number') chinh.push('Chưa tính được chi phí.');
  // Còn khoản giữ chỗ/chưa đối soát (brain: includes_reservations, unknown_vnd) thì là số tạm tính.
  else chinh.push(m.estimated || m.includes_reservations ? `Chi phí tạm tính: ${d(m.session)}` : `Phiên này: ${d(m.session)}`);
  if (typeof m.today === 'number' && typeof m.day_cap === 'number') chinh.push(`Chi phí hôm nay: ${d(m.today)} / ${d(m.day_cap)}`);
  if (typeof m.team_today === 'number') chinh.push(`API phát triển hôm nay, cả team: ${d(m.team_today)} / ${d(m.team_cap ?? 20000)}`);
  $('den-chi-phi').textContent = chinh.join(' · ');
  const them = [];
  if (m.pending || m.unknown_vnd > 0) them.push('Đang cập nhật chi phí. Một số cuộc gọi chưa có số tiền cuối cùng.');
  if (m.includes_hedge) them.push('Tiền gồm cả yêu cầu dự phòng và yêu cầu đã hủy.');
  if (m.includes_cancelled_drafts) them.push('Tiền gồm cả câu trả lời đã soạn sẵn rồi hủy.');
  $('den-chi-phi-them').textContent = them.join(' ');
  nguonNho?.phat();   // T5.94: báo cửa sổ thu gọn
}

// ---------- Cửa sổ chờ 5 s (L-17) ----------
const cho = { turn: null, commitAtTrang: 0, hen: null };

function hienDemNguoc(turn, deadlineMayChu, remainingMs) {
  cho.turn = turn;
  // Có offset đồng hồ thì theo deadline_ms (đồng hồ máy chủ); chưa có thì theo remaining_ms.
  cho.commitAtTrang = ketNoi.dongHo && typeof deadlineMayChu === 'number' ? ketNoi.sangGioTrang(deadlineMayChu) : Date.now() + remainingMs;
  luotHienTai = turn;
  const moi = $('dem-nguoc').hidden;
  $('dem-nguoc').hidden = false;
  clearInterval(cho.hen);
  veXuLy();
  if (moi) docChoTrinhDoc($('dem-nguoc-chu').textContent);   // đọc một lần khi bắt đầu chờ
  cho.hen = setInterval(veXuLy, 200);
}

function anDemNguoc() {
  clearInterval(cho.hen);
  cho.turn = null;
  $('dem-nguoc').hidden = true;
  veXuLy();
}

// Chỉ gửi khi đang có lượt chờ (ui-copy mục 3).
function guiNgay(by) {
  if (phien !== 'active' || cho.turn === null) return false;
  ketNoi.guiJson({ type: 'turn_commit', by, t_ms: Date.now() });
  dem.guiNgay++;
  tamThoi = 'Đã gửi câu hỏi.';
  anDemNguoc();
  nhatKy('Đã gửi câu hỏi.');
  return true;
}

// ---------- Hội thoại ----------
const dong = new Map();   // `${turn}:user|assistant` → <li>
function dongHoiThoai(turn, vai) {
  const k = `${turn}:${vai}`;
  let li = dong.get(k);
  if (!li) {
    li = document.createElement('li');
    li.className = vai;
    li.dataset.turn = turn;
    const nhan = document.createElement('b');
    nhan.textContent = vai === 'user' ? 'Bạn nói' : 'Trợ lý trả lời';
    li.append(nhan, ' ', document.createElement('span'));
    // Giữ thứ tự theo turn (message của voice và brain không đến theo thứ tự cố định).
    const ds = $('hoi-thoai');
    const sau = [...ds.children].find((x) => x.className !== 'vach' && (Number(x.dataset.turn) > turn
      || (Number(x.dataset.turn) === turn && vai === 'user' && x.className === 'assistant')));
    ds.insertBefore(li, sau ?? null);
    dong.set(k, li);
    catHoiThoai(ds, dong, GIOI_HAN.luotHienThi * 2);   // T5.60: giữ khoảng 200 lượt gần nhất trên trang
  }
  return li.querySelector('span');
}

// L-34 (lỗi soak 3): phiên máy chủ mới đếm lượt lại từ 1, nên mọi mốc theo turn của phiên cũ phải xoá, nếu không
// Player bỏ audio của mọi lượt ≤ lượt cũ lớn nhất.
function datLaiTheoPhienMoi() {
  player.datLai();
  thongTinLuot.clear();
  nguonDangThu = null;   // T5.57: số lượt đánh lại từ 1, không giữ dấu nguồn của phiên cũ
  nguonCuoi = null;
  luotHienTai = null;
  tamThoi = null;
  anDemNguoc();
  nhatKy('Phiên máy chủ mới: đặt lại các mốc theo lượt.');
}

function vachPhienMoi() {
  bangTien.phienMoi();
  const li = document.createElement('li');
  li.className = 'vach';
  li.textContent = 'Phiên mới';
  $('hoi-thoai').append(li);
  dong.clear();
}

// ---------- Đánh dấu thẻ G2 (T5.83, ui-copy mục 25): chỉ khi ?do_g2=1; không có thì khung ẩn, trang như cũ ----------
const theG2 = batTheG2(thamSo) ? taoTheG2({
  gui: (m) => ketNoi.guiJson(m),
  coKetNoi: () => ketNoi.sanSang,
  runId: maLanChay(thamSo),
  luuTru: (() => { try { return window.localStorage; } catch { return null; } })(),
}) : null;

function veTheG2() {
  if (!theG2) return;
  const coKetNoi = ketNoi.sanSang;
  $('g2-cau-tiep').textContent = chuCauTiep(theG2);
  // lead 16:13/16:30: cả màn hình thì chặn Xác nhận thẻ; không rõ loại nguồn thì cho bấm nhưng cảnh báo
  const nguon = chanXacNhan({ dangChiaSe: !!mh.stream, loai: mh.nguon?.loai, nguonGia: GIA && !mh.thuLoaiNguon });
  $('g2-trang-thai').textContent = chuTrangThai(theG2, $('g2-the').value, coKetNoi);
  $('g2-nguon').textContent = nguon?.chu ?? '';
  $('g2-nguon').hidden = !nguon;
  $('g2-xac-nhan').disabled = !!nguon?.chan || !coKetNoi || theG2.dangCho || theG2.runId === null || $('g2-the').selectedIndex < 0;
  dem.g2Chan = !!nguon?.chan;
  $('g2-bo-nhan').disabled = !coKetNoi || theG2.dangCho;
}

// Gửi xong thì hẹn giờ chờ ACK: quá CHO_ACK_MS mà chưa có card_mark_result đúng request thì báo chưa chắc.
function choAckG2(requestId) {
  if (requestId) setTimeout(() => { if (theG2.hetHanCho(requestId)) veTheG2(); }, CHO_ACK_MS);
  veTheG2();
}

// Chép bản JSON vào clipboard; trình duyệt chặn thì hiện ô chữ đã chọn sẵn để Ctrl+C. Không gửi lên máy chủ.
async function chepHoiThoaiG2() {
  const o = $('g2-ban-chep');
  const bao = (chu, cach) => { $('g2-chep-chu').textContent = chu; dem.g2Chep = cach; };
  let ban, chu;
  try {
    ban = theG2.banChep();
    chu = JSON.stringify(ban, null, 2);
  } catch {
    o.hidden = true;
    bao(CHU_CHEP.loi, 'loi');
    return;
  }
  if (!ban.messages.length) {
    o.hidden = true;
    bao(CHU_CHEP.rong, 'rong');
    return;
  }
  try {
    await navigator.clipboard.writeText(chu);
    o.hidden = true;
    o.value = '';
    bao(CHU_CHEP.daChep(ban.messages.length), 'clipboard');
  } catch {
    o.value = chu;
    o.hidden = false;
    o.focus();
    o.select();
    bao(CHU_CHEP.thuCong, 'o_chu');
  }
}

if (theG2) {
  const sel = $('g2-the');
  const nhom = new Map();
  for (const o of cacLuaChon()) {
    if (!nhom.has(o.nhom)) {
      const g = Object.assign(document.createElement('optgroup'), { label: o.nhom });
      nhom.set(o.nhom, g);
      sel.append(g);
    }
    nhom.get(o.nhom).append(new Option(o.nhan, o.value));
  }
  $('g2-ma-buoi').textContent = `Mã buổi: ${theG2.runId ?? String(thamSo.get('run_id')).slice(0, 80)}`;
  sel.onchange = veTheG2;
  $('g2-xac-nhan').onclick = () => choAckG2(theG2.xacNhan(sel.value));
  $('g2-bo-nhan').onclick = () => choAckG2(theG2.boNhan());
  $('g2-chep').onclick = chepHoiThoaiG2;
  $('the-g2').hidden = false;
}

// ---------- Kết nối /ws ----------
const player = new Player({
  tatTieng: thamSo.get('tat_loa') === '1',
  baoDoDung: DO_NOI_CHEN ? (m) => { dem.doNoiChen = [...(dem.doNoiChen ?? []), m].slice(-50); ketNoi.guiJson(m); } : null,
  baoTrangThai: (m) => {
    dem.ttsState[m.state] = (dem.ttsState[m.state] ?? 0) + 1;
    if (m.state === 'stopped' && luotMau !== null && m.turn === luotMau) caiDat.xongMau();   // T5.93: mẫu bị dừng ở trang
    ketNoi.guiJson(m);
  },
});

let daNoiLanNao = false;
const ketNoi = new KetNoi({
  url: `ws://${location.host}/ws`,
  trangThaiHello: trangThaiTrang,
  onTrangThai: ({ ketNoi: k, ma, choS, resumed, lan }) => {
    const den = $('den-ket-noi');
    if (k === 'da-noi') {
      // ui-copy mục 11: chỉ nói "tiếp tục phiên trước" khi máy chủ xác nhận resumed.
      den.textContent = !daNoiLanNao ? 'Đã kết nối'
        : resumed ? 'Đã kết nối lại. Tiếp tục phiên trước.'
        : phien === 'active' ? 'Phiên mới — phiên trước không còn để nối lại. Đang tiếp tục với lựa chọn nghe/nhìn trước đó.'
        : 'Đã kết nối lại.';
      mh.seqDaGui = null;   // máy chủ không giữ khung qua lần mất kết nối
      qsDoiNguon();
      if (daNoiLanNao && resumed === false) vachPhienMoi();
      daNoiLanNao = true;
      if (mh.stream && phien === 'active') layMau({ ep: true, ma: mh.daGuiLanNao ? REASON.reconnect : REASON.first });
      veTheG2();
    } else if (k === 'mat') {
      player.dung();   // máy chủ không còn nghe được nói chen
      anDemNguoc();
      mh.seqDaGui = null;
      theG2?.boArm('mat_ket_noi');   // T5.83: máy chủ cũng bỏ arm khi mất kết nối
      veTheG2();
      // Thử vài lần chưa được (máy chủ khởi động lại / máy vừa thức dậy): đổi sang câu "đang khôi phục".
      den.textContent = phien !== 'active' ? 'Mất kết nối. Đang thử kết nối lại…'
        : lan >= 3 ? 'Đang khôi phục kết nối… Phiên vẫn được yêu cầu bật.'
        : 'Mất kết nối. Phiên vẫn bật, đang tự kết nối lại…';
    } else if (k === 'dung') {
      player.dung();
      theG2?.boArm('mat_ket_noi');
      veTheG2();
      den.textContent = { 4000: 'Chưa kết nối được do dữ liệu mở phiên không hợp lệ. Thử tải lại trang.',
        4001: 'Phiên này đang được mở ở tab khác.',
        4003: 'Trang này chưa được phép kết nối. Mở lại trang Live Assistant của máy.' }[ma]
        ?? 'Chưa kết nối được. Kiểm tra trang đang mở rồi chọn Kết nối lại.';
      den.append(' ', Object.assign(document.createElement('button'), { textContent: 'Kết nối lại', onclick: () => ketNoi.mo() }));
    } else {
      den.textContent = 'Đang kết nối…';
    }
  },
  onTts: (goi) => { dem.ttsNhan++; player.goi(goi); },
  onJson: (m) => {
    dem.json[m.type] = (dem.json[m.type] ?? 0) + 1;
    if (m.type.startsWith('memory_') && ghiNho.nhan(m)) return;
    switch (m.type) {
      case 'welcome': {
        if (phienMayChuId !== null && m.session_id !== phienMayChuId) datLaiTheoPhienMoi();
        phienMayChuId = m.session_id;
        theG2?.boArm('ket_noi_lai');   // T5.83: welcome mới → xác nhận thẻ lại
        veTheG2();
        mayChuPhien = m.session;
        bangTien.datSession(m.session_id);
        // T4.39: chất lượng JPEG theo cấu hình máy chủ, trừ khi URL có ?jpeg= (đo đối chứng).
        const q = m.frame?.jpeg_quality;
        if (!thamSo.get('jpeg') && typeof q === 'number' && q > 0 && q <= 1) cfg.chatLuongJpeg = q;
        // T4.73: cạnh dài tối đa theo [app].max_edge của máy chủ (mặc định 1280), trừ khi URL có ?canh_dai=.
        const canh = m.frame?.max_edge;
        if (!thamSo.get('canh_dai') && Number.isInteger(canh) && canh >= 320 && canh <= 2048) cfg.canhDaiToiDa = canh;
        const sel = $('ho-so');
        sel.textContent = '';
        hoSoDaXacNhan = m.profile?.name ?? null;   // audit la-po C07: hồ sơ máy chủ đã xác nhận
        $('den-ho-so').textContent = hoSoDaXacNhan ?? '–';
        for (const p of m.profiles ?? []) {
          sel.append(new Option(p.name, p.id, false, p.id === m.profile?.id));
          tenHoSoMap[p.id] = p.name;
        }
        ghiNho.batDau(m.memory);
        tinhNang = { barge_in: false, ...m.features };
        qs.enabled = false;                       // mỗi kết nối bắt đầu tắt (4.14)
        qsCauHinh(m.observe ?? { available: false, enabled: false });
        if (m.audio_device) $('tai-nghe').checked = !!m.audio_device.headphones;
        if (m.health) veHeThong(m.health);
        if (m.privacy) {
          $('noi-xu-ly').textContent = m.privacy.llm ?? 'nhà cung cấp xử lý';
          // T5.74 (ui-copy 1): cả đoạn giọng đọc chọn theo privacy.tts_mode (shop | local | fake | chưa rõ)
          const g = cauGiongRiengTu(m.privacy);
          const doan = $('rieng-tu-giong');
          doan.textContent = g.truoc;
          if (g.ten !== null) doan.append(Object.assign(document.createElement('b'), { id: 'noi-doc', textContent: g.ten }), g.sau);
        }
        if (m.state) trangThaiXuLy = m.state;
        nhanGiuThuc(m.keep_awake);
        caiDat.batDau(m.settings, { quanSat: !!m.observe?.available, ghiNho: !!m.memory?.available, privacy: m.privacy });   // R08
        dungThu.batDau(m.trial);
        veModel();
        veXuLy();
        break;
      }
      case 'state':
        // T5.93 (review la-voice V1): state của lượt Nghe thử không đổi trangThaiXuLy/luotHienTai/tamThoi.
        if (m.preview === true || (luotMau !== null && m.turn === luotMau)) {
          dangPhatMau = m.state === 'speaking';
          if (m.state === 'idle') { caiDat.xongMau(); luotMau = null; }   // T2: voice về idle khi trang đã phát xong mẫu
          veNghe();
          veDai();   // R09
          nguonNho?.phat();
          break;
        }
        // "Đã hủy câu trả lời" / "Đã gửi câu hỏi." giữ tới khi có hoạt động mới, không mất khi về idle.
        if (m.state !== trangThaiXuLy && m.state !== 'idle') tamThoi = null;
        trangThaiXuLy = m.state;
        if (m.state === 'speaking' && typeof m.turn === 'number') luotDangNoi = m.turn;
        if (m.state !== 'user_speaking') nho.noiChen = false;   // T5.94: "Bạn vừa nói chen" chỉ tới khi lượt mới chốt
        if (typeof m.turn === 'number') luotHienTai = m.turn;
        if (m.state !== 'user_speaking') anDemNguoc();
        else veXuLy();
        veNghe();
        break;
      case 'health':
        veHeThong(m);
        break;
      case 'keep_awake':
        nhanGiuThuc(m);
        break;
      case 'mic_level': {
        // T5.49: mức thu micro máy chủ đọc lúc Bắt đầu phiên; giữ tới lần Bắt đầu sau. Trang không tự đổi mức.
        const n = nhacMucThu(m);
        $('muc-thu-chu').textContent = n?.chu ?? '';
        $('muc-thu-lenh').textContent = n?.lenh ?? '';
        $('muc-thu-ghi-chu').textContent = n?.ghiChu ?? '';
        $('muc-thu').hidden = !n;
        dem.mucThu = { volume: m.volume, muted: m.muted ?? null, nhac: !!n };
        if (n) nhatKy(`Mức thu micro: ${phanTram(m.volume)}%${m.muted ? ' (tắt tiếng)' : ''}.`);   // audit la-po C13
        break;
      }
      case 'trial_result':
        dungThu.nhanKetQua(m);
        break;
      case 'settings_result':
        caiDat.nhanKetQua(m);
        veModel();
        break;
      case 'turn_info': {
        const cu = thongTinLuot.get(m.turn) ?? {};
        const moi = { ...cu };
        for (const k of ['think_hard', 'draft', 'answered_by']) if (k in m) moi[k] = m[k];
        thongTinLuot.set(m.turn, moi);
        if (thongTinLuot.size > 50) thongTinLuot.delete(thongTinLuot.keys().next().value);
        if (m.answered_by === 'hedge' && moi.think_hard) thongBao('Lượt này dùng model nhanh dự phòng.');
        veXuLy();
        break;
      }
      case 'turn_pending':
        if (typeof m.remaining_ms === 'number') hienDemNguoc(m.turn, m.deadline_ms, m.remaining_ms);
        else anDemNguoc();
        break;
      case 'controls':
        // Lệnh từ giọng nói / phím tắt / máy chủ: trang làm theo. Lệnh do chính trang gửi thì đã áp dụng rồi.
        if (m.by !== 'page') {
          if (m.vision === 'paused' || m.vision === 'on') datTamNhin(m.vision === 'paused', false);
          if (m.listen) datTamNghe(m.listen === 'paused', false);
        }
        break;
      case 'session_stop':
        mayChuPhien = 'stopped';
        if (m.by === 'voice' || m.by === 'server') dungPhien(m.by, false);
        theG2?.boArm('phien_dung');
        veTheG2();
        break;
      case 'session_start':
        mayChuPhien = 'active';
        theG2?.boArm('phien_moi');
        veTheG2();
        break;
      case 'card_mark_result':
        if (theG2?.nhanKetQua(m)) {
          // Đã xác nhận nhãn: ô chọn về chỗ trống để mã thẻ không còn hiện trên trang (lead 16:13)
          if (theG2.arm) $('g2-the').selectedIndex = -1;
          veTheG2();
        }
        break;
      case 'card_turn':
        if (theG2?.nhanLuot(phienMayChuId, m)) veTheG2();
        break;
      case 'frame_request': {
        dem.khungYeuCau++;
        const laQuanSat = m.reason === 'observe';
        if (laQuanSat) { dem.qsYeuCau++; qs.yeuCauCho++; }
        const why = !mh.stream ? 'not_sharing' : mh.tamNhin ? 'paused' : null;
        if (why) {
          ketNoi.guiJson({ type: 'frame_unavailable', id: m.id, why });
        } else {
          const thu = async (lan) => {
            const kq = await layMau({ ep: true, ma: REASON.requested, reqId: m.id, khongLoc: !laQuanSat,
              yeuCau: { reason: m.reason, source_epoch: m.source_epoch, baseline_id: m.baseline_id, revision: m.revision } });
            if (kq === 'ban' && lan < 10) { setTimeout(() => thu(lan + 1), 50); return; }
            if (laQuanSat) qs.yeuCauCho = Math.max(0, qs.yeuCauCho - 1);
          };
          thu(0);
        }
        if (why && laQuanSat) qs.yeuCauCho = Math.max(0, qs.yeuCauCho - 1);
        break;
      }
      case 'user_text':
        if (m.dropped) {
          // ui-copy mục 12: chỉ quy cho lỗi STT khi máy chủ báo đúng lý do.
          if (m.final) thongBao(m.reason === 'stt_error' ? 'Đã bỏ câu vừa rồi vì lỗi nhận giọng nói. Hãy chờ khôi phục rồi nói lại.'
            : 'Câu vừa rồi chưa nhận được rõ. Bạn nói lại nhé.');
          dong.get(`${m.turn}:user`)?.closest('li')?.remove();
          dong.delete(`${m.turn}:user`);
          if (m.final && theG2?.boUser(phienMayChuId, m.turn)) veTheG2();
        } else {
          const el = dongHoiThoai(m.turn, 'user');
          el.textContent = m.text;
          el.classList.toggle('tam', !m.final);   // chữ tạm (final:false) in nghiêng
          if (m.final) theG2?.ghiUser(phienMayChuId, m.turn, m.text);
          if (m.final && m.turn === cho.turn) anDemNguoc();
          if (m.final && m.text) docChoTrinhDoc(`Bạn nói: ${m.text}`);
        }
        break;
      case 'assistant_text':
        dongHoiThoai(m.turn, 'assistant').textContent += m.delta;
        break;
      case 'assistant_done': {
        dem.xong++;
        nho.cau = { text: typeof m.text === 'string' ? m.text : '', interrupted: m.interrupted === true };   // T5.94
        bangTien.xongLuot(m.turn);
        theG2?.ghiTroLy(phienMayChuId, m.turn, m.text);   // T5.83: nguyên assistant_done.text, không dùng chữ đã stream
        // T5.57: nguồn của lượt vừa xong; lượt thường (không có trường nguồn) xoá dấu cũ, không mang sang.
        if (nguonDangThu?.turn === m.turn) nguonDangThu = null;
        // "Đã thử" theo fallback_tried của lượt (la-brain 279e220), không suy từ notice (bị giới hạn 1 lần/60 s).
        nguonCuoi = 'answered_provider_is_fallback' in m || 'fallback_tried' in m
          ? { answeredFallback: m.answered_provider_is_fallback === true, tried: m.fallback_tried === true,
            answered: typeof m.answered_provider === 'string', name: null }
          : null;
        veModel();
        if (m.interrupted) dem.biNgat++;
        const el = dongHoiThoai(m.turn, 'assistant');
        // text = phần đã nghe. Có câu không phát được tiếng (failed_segs) thì giữ chữ đã stream để còn đọc.
        const loiTieng = Array.isArray(m.failed_segs) && m.failed_segs.length > 0;
        if (loiTieng) {
          dem.loiTieng = (dem.loiTieng ?? 0) + 1;
          thongBao(CAU_THONG_BAO.tts_failed);
          // la-po R02: lượt vừa lỗi tiếng vừa bị ngắt vẫn giữ dấu "(bị ngắt)" trên chữ đã stream
          if (m.interrupted && !el.textContent.endsWith(' (bị ngắt)')) el.textContent += ' (bị ngắt)';
        } else {
          el.textContent = (m.text ?? '') + (m.interrupted ? ' (bị ngắt)' : '');
        }
        if (el.textContent) docChoTrinhDoc(`Trợ lý trả lời: ${el.textContent}`);
        break;
      }
      case 'tts_start':
        player.batDauCau(m.turn, m.seg, m.rate);
        if (m.preview === true) { luotMau = m.turn; caiDat.dangPhatMau(); }   // T5.93: lượt Nghe thử, không vào hội thoại/bảng tiền
        break;
      case 'tts_end':
        player.ketThucCau(m.turn, m.seg);   // T2: tts_end chỉ là máy chủ gửi xong đoạn; trang còn đang phát, chưa xongMau
        break;
      case 'tts_preview_result':   // T5.93 (websocket.md 4.21)
        if (m.ok === true && typeof m.turn === 'number') {
          luotMau = m.turn;
          // Không có âm sau 8 s (như MAU_CHO_TOI_DA_MS của Cài đặt) thì thôi coi là đang chờ mẫu
          setTimeout(() => { if (luotMau === m.turn && !dangPhatMau) { luotMau = null; nguonNho?.phat(); } }, MAU_CHO_TOI_DA_MS);
        }
        caiDat.nhanNgheThu(m);
        nguonNho?.phat();
        break;
      case 'tts_stop': {
        // T5.2: dừng mọi AudioBufferSourceNode và gửi tts_state stopped; mục tiêu ≤50 ms kể từ lúc nhận.
        const t0 = performance.now();
        player.dung(m.turn, DO_NOI_CHEN
          ? { turn: m.turn, reason: m.reason, server_t_ms: m.t_ms, rx_t_ms: Date.now(), rx_perf_ms: t0 } : null);
        dem.dungLoaMs.push(Math.round((performance.now() - t0) * 100) / 100);
        if (dem.dungLoaMs.length > 50) dem.dungLoaMs.shift();
        dem.ttsStop++;
        // R10 (la-po) / review la-voice: voice gửi state user_speaking TRƯỚC tts_stop barge_in. Chỉ báo "Bạn vừa nói chen"
        // khi đang nói chen được, tts_stop đúng lượt đang nói, và trang ĐÃ dừng lời đó (player.dung ngay trên, loa im).
        if (m.reason === 'barge_in' && tinhNang.barge_in && m.preview !== true && typeof m.turn === 'number' && m.turn === luotDangNoi
            && !player.dangKeu()) {
          nho.noiChen = true;
          luotDangNoi = null;
          veDai();
          nguonNho?.phat();
        }
        if (m.preview === true || (luotMau !== null && m.turn === luotMau)) {   // review la-brain: dừng mẫu thì bỏ "Đang phát mẫu…"
          caiDat.xongMau(); luotMau = null; dangPhatMau = false;
          veNghe(); veDai(); nguonNho?.phat();
        }
        break;
      }
      case 'observe_config':
        qsCauHinh(m);
        break;
      case 'observe_reset': {
        dem.qsReset++;
        dem.qsResetLyDo = m.reason;
        const b = boBa();
        if (m.source_epoch === b.source_epoch && m.baseline_id === b.baseline_id && m.revision === b.revision) {
          const onDinh = performance.now() - qs.lucDoiLon >= qs.cfg.stable_ms_min && qs.soMauOnDinh >= qs.cfg.stable_samples;
          qsLapMoc(onDinh ? qs.thuTruoc : null);   // mốc mới từ trạng thái ổn định hiện tại
        }
        break;
      }
      case 'rechoose_request':
        // T5.4: phím tắt không mở được hộp thoại chia sẻ (cần thao tác của người dùng): chỉ nhắc bấm nút.
        thongBao(mh.stream ? 'Bấm “Chọn lại cửa sổ” để chọn nội dung khác để chia sẻ.' : 'Bấm “Chia sẻ cửa sổ” để chọn cửa sổ hoặc màn hình.');
        $('btn-chia-se').classList.add('nhac');
        $('btn-chia-se').focus();
        dem.nhacChonLai = (dem.nhacChonLai ?? 0) + 1;
        break;
      case 'audio_device':
        tinhNang = { ...tinhNang, barge_in: !!m.barge_in };
        $('tai-nghe').checked = !!m.headphones;
        // ui-copy 26 C12 (edc50ab): thiết bị và nói chen đều lấy từ ACK, không suy từ riêng barge_in.
        nhatKy(m.headphones
          ? (m.barge_in ? 'Đang dùng tai nghe: cho phép nói chen.' : 'Đang dùng tai nghe; nói chen chưa sẵn sàng.')
          : (m.barge_in ? 'Đang dùng loa; máy chủ cho phép nói chen.' : 'Dùng loa: không nghe khi trợ lý đang nói.'));
        veXuLy();
        break;
      case 'cost':
        bangTien.nhanCost(m);
        veChiPhi(m);
        chiPhiCuoi = m;
        mucTranThongBao = null;
        if (typeof m.last?.llm_model === 'string') modelCuoi = m.last.llm_model;
        veTranTien();
        veModel();
        caiDat.capNhatTien({ tran_vnd: m.day_cap, da_dung_vnd: m.today });   // T5.92: chỉ hiển thị, không sửa trần
        dem.chiPhi = { session: m.session ?? null, today: m.today ?? null, day_cap: m.day_cap ?? null, estimated: !!m.estimated };
        break;
      case 'profile':
        $('ho-so').value = m.id;
        hoSoDaXacNhan = m.name ?? null;   // audit la-po C07: hồ sơ máy chủ đã xác nhận
        $('den-ho-so').textContent = hoSoDaXacNhan ?? '–';
        ghiNho.doiHoSoHoiThoai();
        thongBao(`Đã chuyển sang hồ sơ ${m.name}.`);
        break;
      case 'history':
        for (const it of m.items ?? []) dongHoiThoai(it.turn, it.role).textContent = it.text + (it.interrupted ? ' (bị ngắt)' : '');
        theG2?.napLichSu(phienMayChuId, m.items);
        break;
      case 'notice':
      {
        const chu = cauThongBao(m);
        thongBao(chu);
        dem.notice = [...(dem.notice ?? []), m.code].slice(-20);
        if (m.code === 'llm_provider_fallback' && typeof m.turn === 'number') {
          nguonDangThu = { turn: m.turn, name: null };   // không hiện id nguồn (provider)
          veModel();
        }
        if (mucTheoThongBao(m.code)) {
          mucTranThongBao = mucCaoNhat(mucTranThongBao, mucTheoThongBao(m.code));
          veXuLy();
        }
        nhatKy(chu);
      }
        break;
      default:
        break;
    }
  },
});

// ---------- Bảng tiền từng lượt (T5.16, L-35) ----------
const bangTien = taoBangTien({ $, khiGuiChuShop: () => thongBao(CAU_THONG_BAO.tts_text_sent) });

// ---------- Ghi nhớ qua các buổi (T5.12, websocket.md 4.15) ----------
const tenHoSoMap = { code: 'Code', nestwidget: 'Nghiên cứu NestWidget', 'viet-tai-lieu': 'Viết tài liệu', chung: 'Chung' };
const ghiNho = taoGhiNho({
  gui: (m) => ketNoi.guiJson(m),
  tenHoSo: (id) => tenHoSoMap[id] ?? id,
  hoSoHienTai: () => $('ho-so').value || 'chung',
  nhatKy,
});

// ---------- Cài đặt (T5.24, websocket.md 4.17) ----------
const caiDat = taoCaiDat({ $, gui: (m) => ketNoi.guiJson(m), nhatKy,
  veVePhien: () => { $('cai-dat').open = false; $('btn-cai-dat').focus(); } });
// T5.91: nút Cài đặt ở header mở panel #cai-dat trong cùng trang (lead 17:10: không đổi URL). Nút hiện theo panel:
// settings.js bật/tắt #cai-dat.hidden khi máy chủ có/không có cài đặt.
new MutationObserver(() => { $('btn-cai-dat').hidden = $('cai-dat').hidden; })
  .observe($('cai-dat'), { attributes: true, attributeFilter: ['hidden'] });
$('btn-cai-dat').onclick = () => {
  const p = $('cai-dat');
  p.open = true;
  p.scrollIntoView({ block: 'start' });
  p.querySelector('summary').focus();
};
// ---------- Thu gọn nổi (T5.94, mini-bridge.js; lead 17:10: cửa sổ phụ cùng origin + BroadcastChannel, không WS phụ) ----
// Kênh theo mã ngẫu nhiên của lần tải trang này (không theo session_id): phiên máy chủ đổi thì cửa sổ nhỏ vẫn nối được.
const MA_TRANG = crypto.randomUUID().replace(/-/g, '');
let thuGon = null;   // {kieu: 'pip' | 'popup', cuaSo, loiPip, dong()} từ moThuGon (T5.97)
function trangThaiNho() {
  const c = chiPhiCuoi;
  return {
    phien: phien === 'active' ? 'dang_chay' : mc.soGoi ? 'da_dung' : 'chua_bat_dau',
    ket_noi: ketNoi.sanSang,
    // C03 (la-voice 149bc26, la-po 4778f11): phiên bật mà chưa có micro → chua_san_sang, không phải người dùng tạm dừng
    nghe: phien === 'active' && !mc.stream ? 'chua_san_sang' : mc.tamNghe ? 'tam_dung' : 'dang_nghe',
    // Nghe thử (la-voice 6803d95, ui-copy 26 la-po 4743641): đang phát / đang chờ mẫu, sau chờ nói tiếp và nói chen
    luot: cho.turn !== null ? 'cho_noi_tiep' : nho.noiChen ? 'noi_chen' : dangPhatMau ? 'phat_mau'
      : luotMau !== null ? 'chuan_bi_mau' : trangThaiXuLy === 'thinking' ? 'chuan_bi' : trangThaiXuLy === 'speaking' ? 'noi' : 'nghe',
    tai_nghe: $('tai-nghe').checked,
    nhin: trangThaiNhin(),
    ho_so: hoSoDaXacNhan,
    model: chuModel(caiDat.modelDangDung(), modelCuoi, caiDat.tenModel),
    cau: nho.cau,
    tien: typeof c?.session === 'number'
      ? { vnd: c.session, uoc_tinh: !!(c.estimated || c.includes_reservations), chua_xac_dinh: !!(c.pending || c.unknown_vnd > 0) } : null,
    het_tien: mucTranHienTai() === 'cham',
  };
}
nguonNho = taoNguon({
  sid: MA_TRANG,
  layTrangThai: trangThaiNho,
  lenh: {   // đúng các hàm của nút trên trang chính
    listen_toggle: () => { if (phien === 'active') datTamNghe(!mc.tamNghe, true); },
    vision_toggle: () => { if (!mh.stream) throw new Error('chưa chia sẻ'); datTamNhin(!mh.tamNhin, true); },
    interrupt: () => dungTraLoi('button'),
    expand: () => { thuGon?.dong(); window.focus(); },
  },
});
// T5.97: Document PiP trước, không được thì cửa sổ phụ. Gọi moThuGon ngay trong cú bấm, không await gì trước nó
// (requestWindow / window.open cần kích hoạt người dùng).
// audit la-po C09: lời người đọc trong Nhật ký thay cho mã kỹ thuật của moThuGon
const lyDoPip = (ma) => ({ unsupported: 'trình duyệt không hỗ trợ', NotAllowedError: 'chưa cho phép',
  dong_khi_nap: 'đã đóng khi đang nạp', het_gio: 'chưa nạp được' }[ma] ?? 'chưa nạp được');
let dangMoThuGon = false;   // lead 18:13: bấm lần hai trong lúc đang mở thì không mở thêm khung
$('btn-thu-gon').onclick = async () => {
  if (thuGon) { thuGon.cuaSo.focus?.(); return; }
  if (dangMoThuGon) return;
  dangMoThuGon = true;
  let h = null;
  try {
    h = await moThuGon(MA_TRANG, { khiDong: () => { thuGon = null; } });
  } finally {
    dangMoThuGon = false;
  }
  thuGon = h && !h.daDong ? h : null;   // 495c41a: người dùng đóng PiP lúc đang nạp → daDong
  if (!h) thongBao(CHU_MINI.khongMoDuoc);   // ui-copy 26 (la-po b6639f7)
  // mini-bridge trả {loiPip: 'dong_khi_nap', daDong: true} khi đóng lúc nạp: chỉ ghi một lần "đã đóng khi đang nạp"
  else nhatKy(`Thu gọn: ${h.kieu === 'pip' ? 'khung nổi' : 'cửa sổ nhỏ dự phòng'}${h.loiPip && !(h.daDong && h.loiPip === 'dong_khi_nap')
    ? ` (khung nổi ${lyDoPip(h.loiPip)})` : ''}${h.daDong ? ', đã đóng khi đang nạp' : ''}.`);
};
window.addEventListener('pagehide', () => nguonNho.dong());
window.__laCuaSoNho = () => thuGon?.cuaSo ?? null;   // chỉ cho smoke: cửa sổ thu gọn đã mở (cùng origin)
window.__laKieuThuGon = () => thuGon?.kieu ?? null;

// ---------- Nhật ký dùng thử (T5.65, websocket.md 4.19) ----------
const dungThu = taoNhatKyDungThu({ $, gui: (m) => ketNoi.guiJson(m), nhatKy });

// ---------- Nút và trạng thái hiển thị ----------
function capNhatNut() {
  const dangChay = phien === 'active';
  $('btn-bat-dau').disabled = dangChay;
  $('btn-dung-phien').disabled = !dangChay;
  $('btn-dung-tra-loi').disabled = !dangChay;
  $('btn-chia-se').textContent = mh.stream || mh.biDong ? 'Chọn lại cửa sổ' : 'Chia sẻ cửa sổ';
  $('btn-chia-se').title = mh.stream ? 'Chọn nội dung khác để chia sẻ.' : 'Bạn chọn cửa sổ hoặc màn hình trong hộp thoại của Firefox.';
  $('btn-dung-chia-se').disabled = !mh.stream;
  $('btn-kiem-con-tro').disabled = !mh.stream || mh.tamNhin || kiemCT.dangChay;
  $('btn-tam-nhin').disabled = !mh.stream;
  $('btn-tam-nhin').textContent = mh.tamNhin ? 'Tiếp tục nhìn' : 'Tạm dừng nhìn';
  $('btn-tam-nhin').title = mh.tamNhin ? 'Dùng hình mới từ cửa sổ đang chia sẻ.' : 'Ngừng lấy và gửi hình mới.';
  $('btn-gui-ngay').disabled = !mh.stream;
  $('btn-tam-nghe').disabled = !mc.stream;
  $('btn-tam-nghe').textContent = mc.tamNghe ? 'Tiếp tục nghe' : 'Tạm dừng nghe';
  $('btn-tam-nghe').title = mc.tamNghe ? 'Trợ lý có thể nghe bạn trở lại.' : 'Không nhận lời nói mới. Bấm “Tiếp tục nghe” để bật lại.';
  $('btn-ghi-thu').disabled = !mc.stream || !!mc.ghi;
  $('o-chu').disabled = !dangChay;
  $('btn-gui-chu').disabled = !dangChay;
  veNghe();
  veDai();
  // Tên cửa sổ chỉ hiện trên trang, không gửi đi.
  // ui-copy 26 (audit la-po C06): ghi loại nguồn đã xác định (loaiNguon), chưa rõ thì không đoán
  const ten = mh.tenNguon || 'cửa sổ đã chọn';
  $('den-nhin').textContent = !mh.stream ? 'Chưa chia sẻ cửa sổ' : mh.tamNhin ? 'Đã tạm dừng nhìn'
    : { window: `Cửa sổ: ${ten}`, monitor: `Toàn màn hình: ${ten}`, browser: `Tab trình duyệt: ${ten}` }[mh.nguon?.loai]
      ?? 'Đang chia sẻ — chưa rõ kiểu nguồn';
  vePhien();
  veXuLy();
  nguonNho?.phat();   // T5.94: báo cửa sổ thu gọn
}

// Phiên và giữ máy thức (ui-copy mục 11, websocket.md 4.16). Chỉ báo đã giữ/đã bỏ khi máy chủ xác nhận.
function vePhien() {
  $('den-phien').textContent = phien === 'active' ? 'Phiên đang bật — chạy đến khi bạn bấm Dừng phiên.'
    : mc.soGoi ? 'Đã dừng phiên' : 'Chưa bắt đầu';
  let chu = '';
  if (phien === 'active') {
    if (giuThuc.active) {
      chu = giuThuc.mode === 'idle+suspend'
        ? 'Đang giữ máy thức trong lúc phiên bật. Ngăn máy tự ngủ hoặc tự khóa do không dùng. Bấm Dừng phiên để bỏ chặn.'
        : 'Đang giữ máy thức trong lúc phiên bật. Ngăn máy tự ngủ do không dùng; màn hình vẫn có thể tự khóa. Bấm Dừng phiên để bỏ chặn.';
    } else if (!giuThuc.cho) {
      chu = 'Chưa giữ được máy thức. Máy vẫn có thể tự ngủ hoặc tự khóa.';
    }
  } else if (giuThuc.daGiu) {
    chu = giuThuc.active || giuThuc.cho ? 'Đã dừng phiên. Đang bỏ giữ máy thức…' : 'Đã dừng phiên. Đã bỏ giữ máy thức.';
  }
  $('giu-thuc').textContent = chu;
}
function nhanGiuThuc(k) {
  if (!k) return;
  Object.assign(giuThuc, { active: !!k.active, supported: !!k.supported, mode: k.mode ?? null, cho: false });
  if (giuThuc.active) giuThuc.daGiu = true;
  vePhien();
}

$('btn-bat-dau').onclick = () => batDau('button');
$('btn-dung-phien').onclick = () => dungPhien('button');
$('btn-dung-tra-loi').onclick = () => dungTraLoi('button');
$('btn-chia-se').onclick = async () => {
  $('btn-chia-se').classList.remove('nhac');
  document.title = 'Live Assistant';
  if (mh.stream) dungChiaSe();   // "Chọn lại cửa sổ"
  await chiaSe();
};
$('btn-dung-chia-se').onclick = dungChiaSe;
$('btn-kiem-con-tro').onclick = kiemConTro;
$('btn-am-thu').onclick = phatAmThu;
$('tb-loa').textContent = CHU_THIET_BI.loaMacDinh;
$('btn-tam-nhin').onclick = () => datTamNhin(!mh.tamNhin, true);
$('btn-tam-nghe').onclick = () => datTamNghe(!mc.tamNghe, true);
// T5.91 M3: nút trong dải trạng thái gọi đúng hàm của nút cũ
$('dai-nut').onclick = () => { if (mc.tamNghe) datTamNghe(false, true); else dungTraLoi('button'); };
$('btn-gui-ngay').onclick = () => layMau({ ep: true, ma: REASON.button });
$('btn-ghi-thu').onclick = ghiThu;
$('btn-tai-so-do').onclick = taiSoDo;
$('bt-csv').onclick = () => bangTien.taiCsv();
$('ho-so').onchange = (e) => ketNoi.guiJson({ type: 'profile_set', id: e.target.value });
$('btn-quan-sat').onclick = () => {
  // Chỉ đổi khi brain trả observe_config (4.14); trang không tự bật. Trong lúc chờ: "Đang cập nhật tự quan sát…"
  qs.dangCapNhat = true;
  veQuanSat();
  ketNoi.guiJson({ type: 'observe_set', enabled: !qs.enabled, by: 'page' });
};
$('tai-nghe').onchange = (e) => {
  ketNoi.guiJson({ type: 'audio_device', headphones: e.target.checked, by: 'page' });
  // audit la-po C12: mới gửi yêu cầu; báo đã áp dụng khi máy chủ xác nhận (audio_device)
  nhatKy(e.target.checked ? 'Đã yêu cầu dùng tai nghe; chờ xác nhận nói chen.' : 'Đã yêu cầu dùng loa; chờ máy chủ xác nhận.');
};
$('btn-gui-ngay-luot').onclick = () => guiNgay('button');
$('form-chu').onsubmit = (e) => {
  e.preventDefault();
  const chu = $('o-chu').value.trim();
  if (!chu || phien !== 'active') return;
  ketNoi.guiJson({ type: 'text_in', text: chu });
  $('o-chu').value = '';
};
document.addEventListener('keydown', (e) => {
  // T5.31: Esc trên ô chọn đang mở để đóng danh sách, không hủy câu trả lời.
  if (e.key === 'Escape' && phien === 'active' && !(e.target instanceof HTMLSelectElement)) {
    e.preventDefault();
    dungTraLoi('esc');
    return;
  }
  // L-17: Enter/Space gửi ngay lượt đang chờ; không bắt phím khi đang gõ chữ hay đang đứng trên nút/ô chọn.
  if (laPhimGuiNgay(e) && guiNgay('key')) e.preventDefault();
});

// T4.65: sau cú bấm chuột vào nút/summary/ô tích, bỏ focus để Space/Enter lúc đếm ngược là "gửi ngay",
// không bấm lại nút đó (Firefox Linux giữ focus ở nút vừa bấm). Pha bubble: chạy sau xử lý của chính nút.
document.addEventListener('click', (e) => canBoFocus(e.target, e.detail)?.blur());

// ---------- Số đo ----------
function soDo() {
  const tk = thongKeJpeg();
  return {
    thoiGian: new Date().toISOString(),
    trinhDuyet: navigator.userAgent,
    nguonGia: GIA,
    cauHinh: cfg,
    giayChay: Number(((performance.now() - t0) / 1000).toFixed(1)),
    phien, mayChuPhien,
    ketNoi: { sanSang: ketNoi.sanSang, boKhung: ketNoi.boKhung },
    dem: structuredClone(dem),
    micro: {
      dangMo: !!mc.stream, tanSoAudioContext: mc.ctx?.sampleRate ?? null, soGoi20ms: mc.soGoi, goiMoiGiay: mc.goiMoiGiay,
      giayAmThanh: Number(((mc.soGoi * 320) / 16000).toFixed(1)), dbCuoi: Number.isFinite(mc.dbCuoi) ? Number(mc.dbCuoi.toFixed(1)) : null,
    },
    manHinh: {
      dangChiaSe: !!mh.stream, nguon: mh.nguon, soMau: mh.soMau, soMauKhiAn: mh.soMauKhiAn,
      soKhungLay: mh.soKhungGui, khungTrong60sGanNhat: demTrongCuaSo(mh.thoiDiemGui, performance.now()),
      jpegByte: tk, cacKhung: mh.cacKhung,
    },
    loaDangKeu: player.dangKeu(),
    dongHo: ketNoi.dongHo,
    ghiNho: ghiNho.soDo(),
    bangTien: bangTien.soDo(),
    conTro: kiemCT.ketQua,
    caiDat: caiDat.soDo(),
    dungThu: dungThu.soDo(),
    theG2: theG2 ? { ...theG2.soDo(), chep: dem.g2Chep ?? null } : null,   // T5.83; null = không có ?do_g2=1
    tranTien: mucTranHienTai(),
    model: $('den-model').textContent,
    kiemThietBi: { ...kiemTB.ketLuan, amThu: kiemTB.amThu, mic: $('tb-mic').textContent, vachPhanTram: parseFloat($('tb-vach').style.width) || 0 },
    quanSat: { available: qs.available, enabled: qs.enabled, ...boBa(), coMoc: !!qs.moc, boMo: qs.boMo, ...qs.cfg },
    tinhNang: { ...tinhNang },
    demNguoc: cho.turn !== null ? { turn: cho.turn, conMs: Math.round(cho.commitAtTrang - Date.now()) } : null,
  };
}
window.__laSoDo = soDo;

function taiSoDo() {
  const url = URL.createObjectURL(new Blob([JSON.stringify(soDo(), null, 2)], { type: 'application/json' }));
  const ten = `so-do-frontend-${new Date().toISOString().replace(/[:.]/g, '-')}.json`;
  Object.assign(document.createElement('a'), { href: url, download: ten }).click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

// ---------- Khởi động ----------
$('che-do').textContent = GIA
  ? 'Đang dùng nguồn thử: ảnh và âm thanh mẫu, không dùng màn hình hay micro thật.'
  : 'Trợ lý chỉ xem và hướng dẫn. Bạn tự bấm và nhập nội dung. Mặc định không lưu hình màn hình trên máy.';
capNhatNut();
veTheG2();
if (thamSo.get('ws') !== '0') ketNoi.mo();
nhatKy(`Trang sẵn sàng${GIA ? ' (nguồn thử)' : ''}.`);

if (thamSo.get('tu_chay') === '1') {
  window.__laSanSang = (async () => { await chiaSe(); await batDau('button'); })();
}
window.__laDieuKhien = {
  batDau, dungPhien, dungTraLoi, datTamNhin, datTamNghe, noiGia,
  // Chỉ cho test: giả lập hệ thống đóng chia sẻ (track 'ended' như khi bấm "Dừng chia sẻ" của GNOME).
  giaLapDongChiaSe: () => chiaSeBiDong(),
  // Chỉ cho test: như track micro 'ended' (gọi thẳng micBiDong), `soLanLoi` lần mở lại đầu bị lỗi. Xong thì không để lại
  // lần lỗi nào cho lần bật micro sau. Trả false nếu không ở trạng thái micBiDong xử lý (phiên không chạy / không có micro).
  giaLapMatMicro: (soLanLoi = 0) => {
    if (phien !== 'active' || !mc.stream) return false;
    mc.thuLoiMo = soLanLoi;
    micBiDong().finally(() => { mc.thuLoiMo = 0; });
    return true;
  },
  // Chỉ cho test (T5.83): giả lập getSettings() ({displaySurface, mediaSource}) để thử chặn Xác nhận thẻ và nhắc nguồn.
  giaLapLoaiNguon: (st) => {
    const ln = loaiNguon(st);
    mh.thuLoaiNguon = true;
    mh.nguon = { ...mh.nguon, displaySurface: st.displaySurface ?? null, mediaSource: st.mediaSource ?? null, loai: ln.loai, loaiTu: ln.tu };
    veNhacNguon(ln);
    veTheG2();
  },
};
window.__laCsvTien = () => bangTien.csv();
window.__laTien = () => bangTien.anhChup();   // T5.20: ảnh chụp tiền (rows theo session_id + turn, tổng của máy chủ)
window.__laHoiThoai = () => [...$('hoi-thoai').children].map((li) => li.textContent);
window.__laBanChepG2 = () => theG2?.banChep() ?? null;   // T5.83: bản chép JSON (cùng dữ liệu nút Chép hội thoại)
