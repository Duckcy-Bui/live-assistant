// T5.65 (GĐ4, docs/spec/g4-acceptance-method.md mục 4): khung "Nhật ký dùng thử". Chủ dự án tự bấm khi bắt đầu/nghỉ
// dùng thật, mỗi lần phải cứu app bằng tay, và ghi sự cố ngắn. Gửi `trial_event` (websocket.md 4.19); máy chủ ghi
// data/logs/trial-<ngày>.jsonl. Chỉ gửi chữ người dùng gõ trong khung này, không gửi chữ hội thoại.
// Câu chữ là nháp, chờ la-po chốt vào ui-copy.

export const LOAI_CUU = [
  ['ctrl_c', 'Ctrl+C rồi chạy lại'],
  ['reload_page', 'Tải lại trang'],
  ['reopen_firefox', 'Mở lại Firefox'],
  ['restart_service', 'Khởi động lại service'],
  ['reboot', 'Khởi động lại máy'],
  ['other', 'Khác'],
];
export const GHI_CHU_MAX = 300;

const gioPhut = (ms) => new Date(ms).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', hour12: false });

export function chuThoiLuong(giay) {
  const phut = Math.floor((giay ?? 0) / 60);
  return phut >= 60 ? `${Math.floor(phut / 60)} giờ ${phut % 60} phút` : `${phut} phút`;
}

// Dòng trạng thái từ state của máy chủ ({using, since_ms, today:{use_s, rescues, rescue_none_checked, incidents}}).
export function chuTrangThai(st) {
  if (!st) return '';
  const t = st.today ?? {};
  const dau = st.using && typeof st.since_ms === 'number' ? `Đang dùng thật từ ${gioPhut(st.since_ms)}.` : 'Đang nghỉ.';
  const cuu = t.rescues ? `cứu tay ${t.rescues} lần` : t.rescue_none_checked ? 'đã kiểm: không phải cứu tay' : 'chưa ghi lần cứu tay nào';
  return `${dau} Hôm nay: ${chuThoiLuong(t.use_s)} dùng thật · ${cuu}${t.incidents ? ` · ${t.incidents} sự cố` : ''}.`;
}

const CAU_DA_GHI = {
  use_start: 'Đã ghi: bắt đầu dùng thật.',
  use_stop: 'Đã ghi: nghỉ.',
  rescue: 'Đã ghi thêm 1 lần cứu tay.',
  rescue_none: 'Đã ghi: hôm nay chưa phải cứu tay.',
  incident: 'Đã ghi sự cố.',
};

export function taoNhatKyDungThu({ $, gui, nhatKy = () => {} }) {
  let st = null;
  let coMayChu = false;
  const cho = new Map();   // request_id → kind
  let dem = 0;
  const bao = (chu) => { $('dt-thong-bao').textContent = chu; };

  function ve() {
    $('cd-dung-thu-o').hidden = $('cd-dung-thu-nhan').hidden = !coMayChu;
    $('dung-thu').hidden = !coMayChu || !$('cd-dung-thu').checked;
    $('dt-trang-thai').textContent = chuTrangThai(st);
    $('dt-bat-dau').disabled = !st || st.using;
    $('dt-nghi').disabled = !st || !st.using;
  }

  function guiSuKien(kind, them = {}) {
    if (!coMayChu) return;
    const request_id = `dt${Date.now().toString(36)}${dem++}`;
    cho.set(request_id, kind);
    gui({ type: 'trial_event', request_id, kind, ...them });
    bao('Đang ghi…');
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
    batDau(trial) { coMayChu = trial !== null && trial !== undefined; st = trial ?? null; ve(); },
    nhanKetQua(m) {
      const kind = cho.get(m.request_id);
      if (!kind) return false;
      cho.delete(m.request_id);
      if (m.state) st = m.state;
      if (m.ok) {
        bao(CAU_DA_GHI[kind]);
        if (kind === 'rescue') { sel.value = ''; $('dt-ghi-chu-cuu').value = ''; }
        if (kind === 'incident') $('dt-su-co').value = '';
        nhatKy(`Nhật ký dùng thử: ${CAU_DA_GHI[kind]}`);
      } else {
        bao(m.message ? `Chưa ghi được: ${m.message}` : 'Chưa ghi được. Thử lại.');
      }
      ve();
      return true;
    },
    soDo: () => ({ coMayChu, hien: !$('dung-thu').hidden, st }),
  };
}
