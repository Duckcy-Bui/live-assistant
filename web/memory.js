// Giao diện ghi nhớ qua các buổi (T5.12; websocket.md 4.15 v2, brain.md mục 10). Kho do brain giữ.
// Một cổng: memory_request {request_id, op, profile_id, ...} → memory_result {request_id, op, ok, ...}; memory_state đẩy xuống.
// Nội dung ghi chú là dữ liệu không đáng tin: chỉ hiển thị bằng textContent, không bao giờ dùng HTML.
const NGUON = { user_reported: 'Bạn cho biết', assistant_said: 'Trợ lý đã nói', user_confirmed: 'Bạn đã xác nhận' };
const TONG_TOI_DA = 1500;
// ui-copy mục 9.2: câu dự phòng theo mã; brain có `message` an toàn thì hiện message (văn bản thuần).
const LOI = {
  disabled: 'Ghi nhớ đang tắt cho hồ sơ này.',
  invalid: 'Thông tin ghi chú chưa hợp lệ. Kiểm tra nội dung rồi thử lại.',
  too_long: 'Ghi chú quá dài. Rút gọn trước khi lưu: tiêu đề 80 ký tự, bước tiếp theo 160, toàn nội dung 1.500.',
  conflict: 'Ghi chú hoặc lựa chọn ghi nhớ đã thay đổi. Tải lại và kiểm tra trước khi lưu hoặc xóa.',
  not_found: 'Không còn tìm thấy ghi chú hoặc bản nháp này. Tải lại danh sách để kiểm tra.',
  budget: 'Chưa tạo được tóm tắt vì ngân sách còn lại không đủ.',
  stopped: 'Phiên đã dừng. Bấm Bắt đầu trước khi tạo tóm tắt.',
  io: 'Chưa hoàn tất thao tác với ghi chú trong máy. Thử lại sau.',
  busy: 'Đang xử lý yêu cầu trước. Vui lòng chờ.',
  expired: 'Ghi chú đã hết hạn 30 ngày và không còn được dùng.',
  unsafe_content: 'Có nội dung không được phép lưu (ví dụ mật khẩu, khóa truy cập). Sửa rồi lưu lại.',
};
const LOI_KHAC = 'Chưa thực hiện được yêu cầu ghi nhớ. Kiểm tra kết nối rồi thử lại.';

const $ = (id) => document.getElementById(id);
const reqId = () => (crypto.randomUUID ? crypto.randomUUID() : `r-${Date.now()}-${Math.random().toString(36).slice(2)}`);

// Đếm ký tự theo đúng cách brain kiểm (memory.md mục 2).
export function demKyTu(c) {
  return (c.title ?? '').length + (c.goal ?? '').length + (c.next_step ?? '').length
    + (c.done ?? []).reduce((s, d) => s + d.text.length, 0)
    + [...(c.pending ?? []), ...(c.uncertain ?? [])].reduce((s, x) => s + x.length, 0);
}

const gio = (ms) => (typeof ms === 'number' ? new Date(ms).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' }) : null);

export function nhanPhamVi(scope) {
  if (!scope) return '';
  if (scope.kind === 'tail_only') {
    const tu = gio(scope.start_ms), den = gio(scope.end_ms);
    return `Bản nháp chỉ dựa trên phần cuối buổi, có thể thiếu việc trước đó.${tu && den ? ` (${tu}–${den})` : ''}`;
  }
  const chinh = { tail_only: 'Chỉ đoạn cuối còn trong RAM', manual: 'Ghi tay', available_session: 'Phần buổi còn dữ liệu' }[scope.kind];
  if (!chinh) return 'Chưa rõ phạm vi dữ liệu của bản nháp.';   // ui-copy 16: không hiện enum lạ
  const them = [];
  if (typeof scope.message_count === 'number' && scope.kind !== 'manual') them.push(`${scope.message_count} lời`);
  if (scope.interrupted_count) them.push(`${scope.interrupted_count} bị ngắt`);
  if (scope.missing_ack_count) them.push(`${scope.missing_ack_count} chưa xác nhận đã nghe`);
  return [chinh, ...them].join(' · ');
}

const ngayGiay = (s) => (typeof s === 'number' ? new Date(s * 1000).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' }) : '–');

export function taoGhiNho({ gui, tenHoSo, hoSoHienTai, nhatKy }) {
  const st = {
    available: false, profiles: {}, xem: null,     // hồ sơ đang xem trong mục Ghi nhớ (không đổi hồ sơ hội thoại)
    nhap: null,                                      // bản nháp đang mở trong form (draft của brain) hoặc {manual:true}
    notes: [], cho: new Map(), xoa: null,
  };
  const dem = { gui: 0, ketQua: 0 };

  const thongBao = (chu) => { $('gn-thong-bao').textContent = chu; };
  const hoSoDangXem = () => st.xem ?? hoSoHienTai();
  const guiYc = (op, body, viec = op) => {
    const request_id = reqId();
    st.cho.set(request_id, { viec, ...body });
    dem.gui++;
    gui({ type: 'memory_request', request_id, op, ...body });
    return request_id;
  };

  function ve() {
    $('ghi-nho').hidden = !st.available;
    if (!st.available) return;
    const pid = hoSoDangXem();
    const p = st.profiles[pid] ?? { enabled: false, epoch: 0, count: 0 };
    $('gn-ho-so').value = pid;
    $('gn-bat').textContent = `Ghi nhớ cho hồ sơ ${tenHoSo(pid)}: ${p.enabled ? 'Bật' : 'Tắt'}`;
    $('gn-bat').classList.toggle('dang-bat', p.enabled);
    $('gn-trang-thai').textContent = p.enabled ? `Đang lưu được ghi chú cho hồ sơ ${tenHoSo(pid)}.` : 'Ghi nhớ đang tắt cho hồ sơ này.';
    $('gn-xoa-het').disabled = !p.count;
    // Tóm tắt chỉ cho hồ sơ đang trò chuyện (brain.md mục 10).
    $('gn-tom-tat').disabled = pid !== hoSoHienTai();
  }

  function veDanhSach() {
    const ul = $('gn-ds');
    ul.textContent = '';
    if (!st.notes.length) {
      const li = document.createElement('li');
      li.className = 'trong';
      li.textContent = 'Chưa có ghi chú cho hồ sơ này.';
      ul.append(li);
      return;
    }
    for (const n of st.notes) {
      const li = document.createElement('li');
      const tieuDe = document.createElement('b');
      tieuDe.textContent = n.title || '(không tiêu đề)';
      const phu = document.createElement('span');
      phu.className = 'ghi-chu';
      phu.textContent = ` — Đã lưu: ${ngayGiay(n.updated_at)} — Hết hạn: ${ngayGiay(n.expires_at)}`;
      const nut = (chu, fn) => Object.assign(document.createElement('button'), { type: 'button', textContent: chu, onclick: fn });
      const pid = hoSoDangXem();
      li.append(tieuDe, phu, ' ',
        nut('Xem / sửa', () => guiYc('get', { profile_id: pid, summary_id: n.id }, 'sua')),
        nut('Xóa ghi chú', () => guiYc('delete_preview', { profile_id: pid, summary_id: n.id }, 'xoa_mot')));
      li.dataset.id = n.id;
      ul.append(li);
    }
  }

  const taiDanhSach = () => {
    if (!st.available) return;
    $('gn-ds').textContent = 'Đang tải ghi chú…';
    guiYc('list', { profile_id: hoSoDangXem() });
  };

  // ---- form nháp ----
  // loai: 'tom_tat' | 'tay' | 'sua' (ui-copy mục 9.1)
  function moForm(nhap, loai) {
    st.nhap = { ...nhap, loai, doi: false };
    const c = nhap.content ?? {};
    $('gn-form').hidden = false;
    $('gn-hoi-bo').hidden = true;
    $('gn-form-nhan').textContent = { tom_tat: 'Nháp tóm tắt', tay: 'Ghi chú mới', sua: 'Bản đã lưu' }[loai];
    $('gn-form-nhan-phu').textContent = loai === 'sua' ? '' : 'Chưa lưu';
    $('gn-form-nhan-phu').hidden = loai === 'sua';
    $('gn-form-goi-y').textContent = loai === 'tom_tat' ? 'Kiểm tra và sửa trước khi lưu cho buổi sau.'
      : loai === 'tay' ? 'Bạn có thể viết ghi chú trong máy, không cần gọi model.' : '';
    $('gn-bo').textContent = loai === 'sua' ? 'Bỏ thay đổi' : 'Bỏ bản nháp';
    $('gn-luu').title = `Lưu ghi chú này cho hồ sơ ${tenHoSo(nhap.profile_id)}.`;
    $('gn-title').value = c.title ?? '';
    $('gn-goal').value = c.goal ?? '';
    for (let i = 0; i < 3; i++) {
      $(`gn-done-${i}`).value = c.done?.[i]?.text ?? '';
      $(`gn-src-${i}`).value = c.done?.[i]?.source ?? 'user_reported';
    }
    for (let i = 0; i < 2; i++) {
      $(`gn-pending-${i}`).value = c.pending?.[i] ?? '';
      $(`gn-uncertain-${i}`).value = c.uncertain?.[i] ?? '';
    }
    $('gn-next').value = c.next_step ?? '';
    $('gn-pham-vi').textContent = nhanPhamVi(nhap.scope);
    capNhatDem();
  }

  function dongForm() {
    st.nhap = null;
    $('gn-form').hidden = true;
  }

  function docForm() {
    const v = (id) => $(id).value.trim();
    return {
      title: v('gn-title'), goal: v('gn-goal'),
      done: [0, 1, 2].map((i) => ({ text: v(`gn-done-${i}`), source: $(`gn-src-${i}`).value })).filter((d) => d.text),
      pending: [0, 1].map((i) => v(`gn-pending-${i}`)).filter(Boolean),
      next_step: v('gn-next'),
      uncertain: [0, 1].map((i) => v(`gn-uncertain-${i}`)).filter(Boolean),
    };
  }

  function daSua() {
    if (st.nhap?.loai === 'sua' && !st.nhap.doi) {
      st.nhap.doi = true;
      $('gn-form-nhan-phu').textContent = 'Chưa lưu thay đổi';
      $('gn-form-nhan-phu').hidden = false;
    }
    capNhatDem();
  }

  function capNhatDem() {
    const n = demKyTu(docForm());
    $('gn-dem').textContent = `${n}/${TONG_TOI_DA} ký tự`;
    $('gn-dem').classList.toggle('qua', n > TONG_TOI_DA);
    const p = st.nhap ? st.profiles[st.nhap.profile_id] : null;
    $('gn-luu').disabled = !st.nhap || n > TONG_TOI_DA || !p?.enabled;
    $('gn-luu-ly-do').textContent = st.nhap && !p?.enabled ? `Bật ghi nhớ cho hồ sơ ${tenHoSo(st.nhap.profile_id)} để lưu bản nháp.` : '';
  }

  // Bấm "Lưu cho buổi sau" là thao tác xác nhận của người dùng → confirmed: true.
  function luu() {
    const d = st.nhap;
    if (!d) return;
    $('gn-luu').disabled = true;
    thongBao('Đang lưu…');
    if (d.manual) { guiYc('draft_new', { profile_id: d.profile_id, content: docForm() }, 'tay_roi_luu'); return; }
    guiYc('save', { profile_id: d.profile_id, draft_id: d.draft_id, content: docForm(), expected_epoch: d.expected_epoch,
      expected_revision: d.expected_revision, confirmed: true });
  }

  // "Bỏ bản nháp" / "Bỏ thay đổi": hỏi trước; bỏ nháp không xóa ghi chú đã lưu.
  function bo() { $('gn-hoi-bo').hidden = false; }
  function boThat() {
    if (st.nhap && !st.nhap.manual) guiYc('discard', { profile_id: st.nhap.profile_id, draft_id: st.nhap.draft_id });
    dongForm();
    thongBao('Đã bỏ phần chưa lưu.');
  }

  function hienChu(dongs) {
    const khung = $('gn-xem');
    khung.hidden = false;
    khung.textContent = '';
    for (const [nhan, gt] of dongs) {
      if (!gt || (Array.isArray(gt) && !gt.length)) continue;
      const p = document.createElement('p');
      if (nhan) { const b = document.createElement('b'); b.textContent = `${nhan}: `; p.append(b); }
      p.append(Array.isArray(gt) ? gt.join(' · ') : gt);
      khung.append(p);
    }
  }



  // ---- xoá: xem trước (brain trả token, số bản, tiêu đề) rồi người dùng xác nhận ----
  function hoiXoa(r, motBan) {
    st.xoa = { profile_id: r.profile_id, confirm_token: r.confirm_token, count: r.count, motBan };
    const ten = tenHoSo(r.profile_id);
    // Số bản và tiêu đề lấy đúng từ delete_preview của máy chủ, không từ số hàng đang hiện.
    $('gn-xac-nhan-chu').textContent = motBan
      ? `Xóa ghi chú ‘${r.titles?.[0] ?? ''}’ của hồ sơ ${ten}?`
      : `Xóa ${r.count} ghi chú của hồ sơ ${ten}? Các hồ sơ khác được giữ nguyên.`;
    $('gn-xac-nhan-co').textContent = motBan ? 'Xóa ghi chú' : `Xóa ${r.count} ghi chú`;
    $('gn-xac-nhan').hidden = false;
  }

  function xacNhanXoa() {
    const x = st.xoa;
    $('gn-xac-nhan').hidden = true;
    st.xoa = null;
    if (x) {
      thongBao('Đang xóa…');
      guiYc('delete', { profile_id: x.profile_id, confirm_token: x.confirm_token, confirmed: true }, x.motBan ? 'xoa_mot' : 'xoa_het');
    }
  }

  // ---- nhận ----
  function nhanState(m) {
    st.available = !!m?.available;
    st.profiles = m?.profiles ?? {};
    ve();
    if (st.nhap) capNhatDem();
  }

  function ketQua(m) {
    const yc = m.request_id ? st.cho.get(m.request_id) : null;
    if (m.request_id && !(m.op === 'summarize' && m.pending)) st.cho.delete(m.request_id);
    const ten = tenHoSo(m.profile_id ?? hoSoDangXem());
    if (!m.ok) {
      const lyDo = (typeof m.message === 'string' && m.message) || LOI[m.code] || LOI_KHAC;
      thongBao(m.op === 'save' ? `Chưa lưu được ghi chú buổi này. ${lyDo}`
        : m.op === 'delete' ? `Chưa xóa xong. ${lyDo}` : lyDo);
      if (m.op === 'list' && m.profile_id === hoSoDangXem()) $('gn-ds').textContent = '';   // lỗi tải ≠ danh sách rỗng
      if (st.nhap) capNhatDem();
      return;
    }
    // brain.md mục 10: epoch của kho tăng cả khi lưu/xóa; luôn lấy state trả về, không tự đoán epoch.
    if (m.state && typeof m.state.epoch === 'number' && m.profile_id) {
      st.profiles[m.profile_id] = { ...(st.profiles[m.profile_id] ?? {}), ...m.state };
      ve();
    }
    switch (m.op) {
      case 'list':
        if (m.profile_id === hoSoDangXem()) { st.notes = m.notes ?? []; veDanhSach(); }
        break;
      case 'get':
        moForm({ ...m.draft }, 'sua');            // "Xem / sửa": nháp RAM, không ghi đè bản đã lưu tới khi bấm Lưu
        break;
      case 'set_enabled':
        thongBao(m.state?.enabled ? `Đã bật ghi nhớ cho hồ sơ ${ten}.` : 'Ghi nhớ đang tắt cho hồ sơ này.');
        break;
      case 'summarize':
        if (m.pending) { thongBao('Đang tạo bản nháp tóm tắt…'); break; }
        moForm({ ...m.draft }, 'tom_tat');
        thongBao(m.draft?.can_save ? '' : 'Ghi nhớ đang tắt cho hồ sơ này.');
        nhatKy?.('Có bản nháp tóm tắt buổi (chưa lưu).');
        break;
      case 'draft_new':
        if (yc?.viec === 'tay_roi_luu') {   // ghi tay: có draft rồi lưu luôn (người dùng đã bấm Lưu)
          const d = m.draft;
          st.nhap = { ...d, loai: 'tay' };
          guiYc('save', { profile_id: d.profile_id, draft_id: d.draft_id, content: d.content, expected_epoch: d.expected_epoch,
            expected_revision: d.expected_revision, confirmed: true });
        }
        break;
      case 'save':
        thongBao(`Đã lưu ghi chú cho hồ sơ ${ten}.${m.removed_count ? ` Đã bỏ ${m.removed_count} ghi chú cũ nhất vì quá 20 bản.` : ''}`);
        dongForm();
        taiDanhSach();
        break;
      case 'delete_preview':
        hoiXoa(m, yc?.viec === 'xoa_mot');
        break;
      case 'delete':
        thongBao(yc?.viec === 'xoa_het' ? `Đã xóa ${m.deleted_count} ghi chú của hồ sơ ${ten}.` : 'Đã xóa ghi chú.');
        $('gn-xem').hidden = true;
        taiDanhSach();
        break;
      case 'recall':
        hienChu([['', m.text]]);
        break;
      default:
        break;
    }
  }

  function nhan(m) {
    if (m.type === 'memory_state') { nhanState(m); return true; }
    if (m.type === 'memory_result') { dem.ketQua++; ketQua(m); return true; }
    return false;
  }

  // ---- nối nút ----
  $('gn-ho-so').onchange = (e) => { st.xem = e.target.value; ve(); $('gn-xem').hidden = true; taiDanhSach(); };
  $('gn-bat').onclick = () => {
    const pid = hoSoDangXem();
    const p = st.profiles[pid] ?? { enabled: false, epoch: 0 };
    guiYc('set_enabled', { profile_id: pid, enabled: !p.enabled, expected_epoch: p.epoch });
  };
  $('gn-tom-tat').onclick = () => { thongBao('Đang tạo bản nháp tóm tắt…'); guiYc('summarize', { profile_id: hoSoHienTai(), speak: false }); };
  $('gn-viet-tay').onclick = () => moForm({ manual: true, profile_id: hoSoDangXem(), content: {},
    scope: { kind: 'manual' } }, 'tay');
  $('gn-nhac').onclick = () => guiYc('recall', { profile_id: hoSoDangXem(), speak: false });
  $('gn-luu').onclick = luu;
  $('gn-bo').onclick = bo;
  $('gn-bo-co').onclick = boThat;
  $('gn-bo-khong').onclick = () => { $('gn-hoi-bo').hidden = true; };
  $('gn-xoa-het').onclick = () => guiYc('delete_preview', { profile_id: hoSoDangXem(), summary_id: null }, 'xoa_het');
  $('gn-xac-nhan-co').onclick = xacNhanXoa;
  $('gn-xac-nhan-khong').onclick = () => { st.xoa = null; $('gn-xac-nhan').hidden = true; };
  $('gn-form').addEventListener('input', daSua);
  $('gn-form').addEventListener('submit', (e) => e.preventDefault());   // không dùng handler inline (CSP)
  $('ghi-nho').addEventListener('toggle', () => { if ($('ghi-nho').open) taiDanhSach(); });

  return {
    nhan,
    batDau(memory) { nhanState(memory); if ($('ghi-nho').open) taiDanhSach(); },   // welcome.memory
    doiHoSoHoiThoai() { ve(); if (st.xem === null) taiDanhSach(); },
    soDo: () => ({ available: st.available, profiles: st.profiles, soBan: st.notes.length, coNhap: !!st.nhap, ...dem }),
  };
}
