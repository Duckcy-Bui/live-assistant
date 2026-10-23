// T5.65 (GĐ4, docs/spec/g4-acceptance-method.md mục 4): khung "Nhật ký dùng thử". Chủ dự án tự bấm khi bắt đầu/nghỉ
// dùng thật, mỗi lần phải cứu app bằng tay, và ghi sự cố ngắn. Gửi `trial_event` (websocket.md 4.19); máy chủ ghi
// data/logs/trial-<ngày>.jsonl. Chỉ gửi chữ người dùng gõ trong khung này, không gửi chữ hội thoại.
// Câu chữ theo ui-copy mục 22 (la-po 9535810).

export const LOAI_CUU = [
  ['ctrl_c', 'Ctrl+C rồi chạy lại app'],
  ['reload_page', 'Tải lại trang'],
  ['reopen_firefox', 'Mở lại Firefox'],
  ['restart_service', 'Khởi động lại dịch vụ của app'],
  ['reboot', 'Khởi động lại máy'],
  ['other', 'Khác'],
];
export const GHI_CHU_MAX = 300;

const gioPhut = (ms) => new Date(ms).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', hour12: false });

export function chuThoiLuong(giay) {
  const phut = Math.floor((giay ?? 0) / 60);
  return phut >= 60 ? `${Math.floor(phut / 60)} giờ ${phut % 60} phút` : `${phut} phút`;
}

export const KHONG_CO_SO = 'Chưa có số liệu nhật ký dùng thử.';
const so = (x) => typeof x === 'number' && Number.isFinite(x);

// Dòng trạng thái từ state của máy chủ ({using, since_ms, today:{use_s, rescues, rescue_none_checked, incidents}}).
// ui-copy 22: thiếu số tin cậy thì không tự thay bằng 0 hay "Đang nghỉ". Có lần cứu thì ưu tiên số lần.
export function chuTrangThai(st) {
  const t = st?.today;
  if (!st || typeof st.using !== 'boolean' || !t || !so(t.use_s) || !so(t.rescues)) return KHONG_CO_SO;
  if (st.using && !so(st.since_ms)) return KHONG_CO_SO;
  const dau = st.using ? `Đang ghi thời gian dùng thật từ ${gioPhut(st.since_ms)}.` : 'Đang nghỉ.';
  const cuu = t.rescues > 0 ? `cứu bằng tay ${t.rescues} lần`
    : t.rescue_none_checked === true ? 'đã kiểm: chưa phải cứu bằng tay' : 'chưa ghi lần cứu bằng tay nào';
  return `${dau} Hôm nay đã ghi: ${chuThoiLuong(t.use_s)} dùng thật · ${cuu}${so(t.incidents) && t.incidents > 0 ? ` · đã ghi ${t.incidents} sự cố` : ''}.`;
}

// Câu khi lưu không thành công (ui-copy 22): câu của máy chủ cho invalid/unsupported đã là câu chốt. Kết quả trùng
// (duplicate) mà lỗi là kết quả lỗi của lần gửi trước, chưa có dòng lưu mới.
export function chuLoi(m) {
  if (m?.duplicate === true) {
    return m.message ? `Lần gửi trước chưa ghi được: ${m.message.replace(/\.$/, '')}.`
      : 'Lần gửi trước chưa ghi được. Kiểm lại trước khi thử lần mới.';
  }
  if (m?.message && (m.code === 'invalid' || m.code === 'unsupported')) return m.message;
  return m?.message ? `Chưa ghi được: ${m.message.replace(/\.$/, '')}.` : 'Chưa ghi được. Thử lại.';
}

// Review la-voice T5.65 (CAO 1): không để nút bị khoá mãi khi tin không tới máy chủ hoặc mất trial_result.
// Câu chữ ui-copy 22 (bổ sung la-po b2920e1).
export const CAU_CHUA_GUI = 'Chưa gửi được vì trang đang mất kết nối. Thử lại khi đã kết nối.';
export const CAU_DA_GHI_TRUOC = 'Thao tác này đã được ghi trước đó; không ghi thêm lần nữa.';
export const CAU_CHUA_CHAC = 'Chưa nhận được xác nhận nên chưa chắc đã ghi. Xem dòng trạng thái trước khi bấm lại.';
export const CHO_XAC_NHAN_MS = 5000;

const CAU_DA_GHI = {
  use_start: 'Đã ghi: bắt đầu dùng thật.',
  use_stop: 'Đã ghi: nghỉ.',
  rescue: 'Đã ghi thêm 1 lần cứu bằng tay.',
  rescue_none: 'Đã ghi: hôm nay chưa phải cứu bằng tay.',
  incident: 'Đã ghi sự cố.',
};

// gui(msg) → true nếu đã giao cho socket. henGio/huyHen/choMs: chỉ để test thay đồng hồ.
export function taoNhatKyDungThu({ $, gui, nhatKy = () => {}, henGio = setTimeout, huyHen = clearTimeout,
  choMs = CHO_XAC_NHAN_MS }) {
  let st = null;
  let coMayChu = false;
  const cho = new Map();   // request_id → {kind, hen}
  let dem = 0;
  const bao = (chu) => { $('dt-thong-bao').textContent = chu; };

  function ve() {
    $('cd-dung-thu-o').hidden = $('cd-dung-thu-nhan').hidden = !coMayChu;
    $('dung-thu').hidden = !coMayChu || !$('cd-dung-thu').checked;
    $('dt-trang-thai').textContent = chuTrangThai(st);
    // Đang chờ phản hồi thì khoá các nút: không bấm lặp cho một yêu cầu chưa xong (ui-copy 22).
    const ban = cho.size > 0;
    $('dt-bat-dau').disabled = ban || st?.using !== false;
    $('dt-nghi').disabled = ban || st?.using !== true;
    for (const id of ['dt-cuu', 'dt-khong-cuu', 'dt-ghi-su-co']) $(id).disabled = ban || !st;
    $('dt-nhac-nghi').hidden = st?.using !== true;
  }

  // Bỏ mọi yêu cầu đang chờ (hết giờ chờ, hoặc kết nối mới): mở khoá nút và nói rõ chưa chắc đã ghi.
  function boCho() {
    if (!cho.size) return;
    for (const { hen } of cho.values()) huyHen(hen);
    cho.clear();
    bao(CAU_CHUA_CHAC);
  }

  function guiSuKien(kind, them = {}) {
    if (!coMayChu) return;
    const request_id = `dt${Date.now().toString(36)}${dem++}`;
    if (!gui({ type: 'trial_event', request_id, kind, ...them })) {   // chưa giao được cho socket: không đặt chờ
      bao(CAU_CHUA_GUI);
      return;
    }
    const hen = henGio(() => { if (cho.has(request_id)) { boCho(); ve(); } }, choMs);
    cho.set(request_id, { kind, hen });
    bao('Đang ghi…');
    ve();
  }

  const sel = $('dt-loai-cuu');
  sel.textContent = '';
  sel.append(new Option('Chọn cách đã cứu…', ''));
  for (const [id, ten] of LOAI_CUU) sel.append(new Option(ten, id));
  for (const id of ['dt-ghi-chu-cuu', 'dt-su-co']) $(id).maxLength = GHI_CHU_MAX;

  $('dt-bat-dau').onclick = () => guiSuKien('use_start');
  $('dt-nghi').onclick = () => guiSuKien('use_stop');
  $('dt-cuu').onclick = () => {
    if (!sel.value) { bao('Chọn cách đã cứu app trước khi ghi.'); return; }
    guiSuKien('rescue', { rescue: sel.value, note: $('dt-ghi-chu-cuu').value });
  };
  $('dt-khong-cuu').onclick = () => guiSuKien('rescue_none');
  $('dt-ghi-su-co').onclick = () => {
    if (!$('dt-su-co').value.trim()) { bao('Nhập vài chữ mô tả sự cố.'); return; }
    guiSuKien('incident', { note: $('dt-su-co').value });
  };
  // Hiện/ẩn khung là tuỳ chọn riêng của trình duyệt này (không gửi máy chủ); bộ nhớ trình duyệt hỏng thì mặc định ẩn.
  try { $('cd-dung-thu').checked = localStorage.getItem('la.dungThu') === '1'; } catch { /* mặc định ẩn */ }
  $('cd-dung-thu').onchange = () => {
    try { localStorage.setItem('la.dungThu', $('cd-dung-thu').checked ? '1' : '0'); } catch { /* chỉ phiên này */ }
    ve();
  };

  return {
    // welcome.trial: null = máy chủ không ghi nhật ký dùng thử (ẩn cả tuỳ chọn trong Cài đặt).
    // welcome (kể cả nối lại): trạng thái mới của máy chủ; yêu cầu còn chờ từ kết nối cũ thì không chắc đã ghi.
    batDau(trial) { boCho(); coMayChu = trial !== null && trial !== undefined; st = trial ?? null; ve(); },
    nhanKetQua(m) {
      const c = cho.get(m.request_id);
      if (!c) {
        // Kết quả đến muộn (đã hết giờ chờ hoặc đã nối lại): vẫn làm mới dòng trạng thái, không báo "Đã ghi".
        if (m.type === 'trial_result' && m.state) { st = m.state; ve(); }
        return false;
      }
      huyHen(c.hen);
      cho.delete(m.request_id);
      const { kind } = c;
      if (m.state) st = m.state;
      if (m.ok) {
        bao(m.duplicate === true ? CAU_DA_GHI_TRUOC : CAU_DA_GHI[kind]);
        if (kind === 'rescue') { sel.value = ''; $('dt-ghi-chu-cuu').value = ''; }
        if (kind === 'incident') $('dt-su-co').value = '';
        nhatKy(`Nhật ký dùng thử: ${CAU_DA_GHI[kind]}`);
      } else {
        bao(chuLoi(m));   // không xoá ô ghi chú khi lưu lỗi
      }
      ve();
      return true;
    },
    soDo: () => ({ coMayChu, hien: !$('dung-thu').hidden, st }),
  };
}
