// Giao diện ghi nhớ qua các buổi (T5.12, websocket.md 4.15). Kho do brain giữ; trang chỉ gửi yêu cầu và hiển thị.
// Nội dung ghi chú là dữ liệu không đáng tin: chỉ hiển thị bằng textContent, không bao giờ dùng HTML.
const NGUON = { user_said: 'Bạn cho biết', assistant_said: 'Trợ lý đã nói', user_confirmed: 'Bạn xác nhận' };
const TONG_TOI_DA = 1500;

const $ = (id) => document.getElementById(id);
const opId = () => (crypto.randomUUID ? crypto.randomUUID() : `op-${Date.now()}-${Math.random().toString(36).slice(2)}`);

// Đếm ký tự theo đúng cách brain kiểm (memory.md mục 2).
export function demKyTu(c) {
  return (c.title ?? '').length + (c.goal ?? '').length + (c.next ?? '').length
    + (c.done ?? []).reduce((s, d) => s + d.text.length, 0)
    + [...(c.pending ?? []), ...(c.uncertain ?? [])].reduce((s, x) => s + x.length, 0);
}

export function nhanPhamVi(scope) {
  if (!scope) return '';
  const chinh = scope.kind === 'tail_only' ? 'Chỉ đoạn cuối còn trong RAM' : 'Toàn bộ buổi';
  return `${chinh}${typeof scope.turns === 'number' ? ` · ${scope.turns} lượt` : ''}${scope.missing ? ` · thiếu: ${scope.missing}` : ''}`;
}

const ngay = (ms) => (typeof ms === 'number' ? new Date(ms).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' }) : '–');

export function taoGhiNho({ gui, tenHoSo, hoSoHienTai, nhatKy }) {
  const st = {
    available: false, profiles: {}, xem: null,      // hồ sơ đang xem trong mục Ghi nhớ (không đổi hồ sơ hội thoại)
    nhap: null,                                       // {mode: 'draft'|'edit', draft_id|summary_id, base_version, profile_id}
    items: [], cho: new Map(),                        // op_id → loại thao tác đang chờ
    xacNhanXoa: null,
  };
  const dem = { gui: 0, ketQua: 0 };

  const thongBao = (chu) => { $('gn-thong-bao').textContent = chu; };
  const guiOp = (type, body, loai) => {
    const op_id = opId();
    st.cho.set(op_id, { loai, ...body });
    dem.gui++;
    gui({ type, op_id, ...body });
    return op_id;
  };

  function hoSoDangXem() {
    return st.xem ?? hoSoHienTai();
  }

  function ve() {
    $('ghi-nho').hidden = !st.available;
    if (!st.available) return;
    const pid = hoSoDangXem();
    const p = st.profiles[pid] ?? { enabled: false, count: 0 };
    $('gn-ho-so').value = pid;
    $('gn-bat').textContent = p.enabled ? 'Ghi nhớ cho hồ sơ này: Bật' : 'Ghi nhớ cho hồ sơ này: Tắt';
    $('gn-bat').classList.toggle('dang-bat', p.enabled);
    $('gn-trang-thai').textContent = p.enabled ? `Đang lưu được ghi chú cho hồ sơ ${tenHoSo(pid)}.` : 'Ghi nhớ đang tắt cho hồ sơ này.';
    $('gn-xoa-het').disabled = !p.count;
  }

  function veDanhSach() {
    const ul = $('gn-ds');
    ul.textContent = '';
    if (!st.items.length) {
      const li = document.createElement('li');
      li.className = 'trong';
      li.textContent = 'Chưa có ghi chú cho hồ sơ này.';
      ul.append(li);
      return;
    }
    for (const it of st.items) {
      const li = document.createElement('li');
      const tieuDe = document.createElement('b');
      tieuDe.textContent = it.title || '(không tiêu đề)';
      const phu = document.createElement('span');
      phu.className = 'ghi-chu';
      phu.textContent = ` · ${ngay(it.saved_at)} · ${nhanPhamVi(it.scope)} · hết hạn ${ngay(it.expires_at)}`;
      const nut = (chu, fn) => Object.assign(document.createElement('button'), { type: 'button', textContent: chu, onclick: fn });
      li.append(tieuDe, phu, ' ',
        nut('Xem', () => guiOp('memory_get', { profile_id: hoSoDangXem(), summary_id: it.summary_id }, 'xem')),
        nut('Sửa', () => guiOp('memory_get', { profile_id: hoSoDangXem(), summary_id: it.summary_id }, 'sua')),
        nut('Xóa bản này', () => guiOp('memory_delete', { profile_id: hoSoDangXem(), summary_id: it.summary_id }, 'xoa')));
      li.dataset.id = it.summary_id;
      ul.append(li);
    }
  }

  function taiDanhSach() {
    if (st.available) guiOp('memory_list', { profile_id: hoSoDangXem() }, 'ds');
  }

  // ---- form nháp / sửa ----
  function moForm(nhap, content, scope, nhanForm) {
    st.nhap = nhap;
    $('gn-form').hidden = false;
    $('gn-form-nhan').textContent = nhanForm;
    $('gn-title').value = content.title ?? '';
    $('gn-goal').value = content.goal ?? '';
    for (let i = 0; i < 3; i++) {
      $(`gn-done-${i}`).value = content.done?.[i]?.text ?? '';
      $(`gn-src-${i}`).value = content.done?.[i]?.source ?? 'user_said';
    }
    for (let i = 0; i < 2; i++) {
      $(`gn-pending-${i}`).value = content.pending?.[i] ?? '';
      $(`gn-uncertain-${i}`).value = content.uncertain?.[i] ?? '';
    }
    $('gn-next').value = content.next ?? '';
    $('gn-pham-vi').textContent = nhanPhamVi(scope);
    capNhatDem();
  }

  function dongForm() {
    st.nhap = null;
    $('gn-form').hidden = true;
  }

  function docForm() {
    const v = (id) => $(id).value.trim();
    const done = [0, 1, 2].map((i) => ({ text: v(`gn-done-${i}`), source: $(`gn-src-${i}`).value })).filter((d) => d.text);
    return {
      title: v('gn-title'), goal: v('gn-goal'), done,
      pending: [0, 1].map((i) => v(`gn-pending-${i}`)).filter(Boolean),
      next: v('gn-next'),
      uncertain: [0, 1].map((i) => v(`gn-uncertain-${i}`)).filter(Boolean),
    };
  }

  function capNhatDem() {
    const n = demKyTu(docForm());
    $('gn-dem').textContent = `${n}/${TONG_TOI_DA} ký tự`;
    $('gn-dem').classList.toggle('qua', n > TONG_TOI_DA);
    const p = st.nhap ? st.profiles[st.nhap.profile_id] : null;
    $('gn-luu').disabled = !st.nhap || n > TONG_TOI_DA || !p?.enabled;
    $('gn-luu-ly-do').textContent = st.nhap && !p?.enabled ? 'Ghi nhớ đang tắt cho hồ sơ này.' : '';
  }

  function luu() {
    if (!st.nhap) return;
    const c = docForm();
    const body = { profile_id: st.nhap.profile_id, content: c };
    if (st.nhap.mode === 'draft') body.draft_id = st.nhap.draft_id;
    else Object.assign(body, { summary_id: st.nhap.summary_id, base_version: st.nhap.base_version });
    $('gn-luu').disabled = true;
    guiOp('memory_save', body, 'luu');
  }

  function bo() {
    if (st.nhap?.mode === 'draft') guiOp('memory_discard', { draft_id: st.nhap.draft_id }, 'bo');
    dongForm();
  }

  function xemBan(m) {
    const khung = $('gn-xem');
    khung.hidden = false;
    khung.textContent = '';
    const c = m.content ?? {};
    const dong = (nhan, gt) => {
      if (!gt || (Array.isArray(gt) && !gt.length)) return;
      const p = document.createElement('p');
      const b = document.createElement('b');
      b.textContent = `${nhan}: `;
      p.append(b, Array.isArray(gt) ? gt.join(' · ') : gt);
      khung.append(p);
    };
    dong('Việc chính', c.title);
    dong('Mục tiêu', c.goal);
    dong('Đã làm được', (c.done ?? []).map((d) => `${d.text} (${NGUON[d.source] ?? d.source})`));
    dong('Đang dở', c.pending);
    dong('Bước tiếp theo', c.next);
    dong('Chưa chắc', c.uncertain);
    dong('Phạm vi', nhanPhamVi(m.scope));
    dong('Lưu lúc', ngay(m.saved_at));
  }

  // ---- xoá cả hồ sơ: xác nhận ngay trên trang, ghi rõ tên và số bản ----
  function hoiXoaHet() {
    const pid = hoSoDangXem();
    const n = st.profiles[pid]?.count ?? 0;
    if (!n) return;
    st.xacNhanXoa = { profile_id: pid, n };
    $('gn-xac-nhan-chu').textContent = `Xóa ${n} ghi chú của hồ sơ ${tenHoSo(pid)}? Không hoàn tác được.`;
    $('gn-xac-nhan').hidden = false;
  }

  function xacNhanXoaHet() {
    const x = st.xacNhanXoa;
    $('gn-xac-nhan').hidden = true;
    st.xacNhanXoa = null;
    if (x) guiOp('memory_delete', { profile_id: x.profile_id, all: true, confirm_count: x.n }, 'xoa_het');
  }

  // ---- nhận message từ máy chủ ----
  function nhan(m) {
    switch (m.type) {
      case 'memory_state':
        st.available = !!m.available;
        st.profiles = m.profiles ?? {};
        ve();
        if (st.nhap) capNhatDem();
        return true;
      case 'memory_items':
        if (m.profile_id === hoSoDangXem()) { st.items = m.items ?? []; veDanhSach(); }
        st.cho.delete(m.op_id);
        return true;
      case 'memory_item': {
        const yc = st.cho.get(m.op_id);
        st.cho.delete(m.op_id);
        if (yc?.loai === 'sua') moForm({ mode: 'edit', summary_id: m.summary_id, base_version: m.version, profile_id: m.profile_id },
          m.content ?? {}, m.scope, 'Sửa ghi chú');
        else xemBan(m);
        return true;
      }
      case 'memory_draft':
        moForm({ mode: 'draft', draft_id: m.draft_id, profile_id: m.profile_id }, m.content ?? {}, m.scope, 'Bản nháp — Chưa lưu');
        if (!m.can_save) thongBao('Ghi nhớ đang tắt cho hồ sơ này.');
        nhatKy?.('Có bản nháp tóm tắt buổi (chưa lưu).');
        return true;
      case 'memory_result':
        dem.ketQua++;
        ketQua(m);
        return true;
      default:
        return false;
    }
  }

  function ketQua(m) {
    const yc = st.cho.get(m.op_id) ?? {};
    st.cho.delete(m.op_id);
    const ten = tenHoSo(m.profile_id ?? hoSoDangXem());
    if (m.op === 'save') {
      if (m.ok) { thongBao(`Đã lưu ghi chú cho hồ sơ ${ten}.`); dongForm(); taiDanhSach(); }
      else if (m.code === 'disabled') thongBao('Ghi nhớ đang tắt cho hồ sơ này.');
      else if (m.code === 'conflict') thongBao('Ghi chú đã đổi ở nơi khác. Mở lại để sửa bản mới nhất.');
      else thongBao(m.message || 'Chưa lưu được ghi chú buổi này.');
      if (!m.ok) capNhatDem();
    } else if (m.op === 'delete') {
      if (m.ok) {
        thongBao(yc.loai === 'xoa_het' ? `Đã xóa ${m.deleted_count} ghi chú của hồ sơ ${ten}.` : 'Đã xóa ghi chú.');
        $('gn-xem').hidden = true;
        taiDanhSach();
      } else thongBao(m.code === 'conflict' ? 'Số ghi chú đã đổi. Xem lại danh sách rồi xác nhận lại.' : 'Chưa xóa xong.');
    } else if (m.op === 'summarize' && !m.ok) {
      thongBao(m.message || 'Chưa tạo được tóm tắt.');
    } else if (m.op === 'set' && !m.ok) {
      thongBao(m.message || 'Chưa đổi được cài đặt ghi nhớ.');
    }
  }

  // ---- nối nút ----
  $('gn-ho-so').onchange = (e) => { st.xem = e.target.value; ve(); $('gn-xem').hidden = true; taiDanhSach(); };
  $('gn-bat').onclick = () => {
    const pid = hoSoDangXem();
    guiOp('memory_set', { profile_id: pid, enabled: !st.profiles[pid]?.enabled }, 'bat');
  };
  $('gn-tom-tat').onclick = () => guiOp('memory_summarize', {}, 'tom_tat');
  $('gn-luu').onclick = luu;
  $('gn-bo').onclick = bo;
  $('gn-xoa-het').onclick = hoiXoaHet;
  $('gn-xac-nhan-co').onclick = xacNhanXoaHet;
  $('gn-xac-nhan-khong').onclick = () => { st.xacNhanXoa = null; $('gn-xac-nhan').hidden = true; };
  $('gn-form').addEventListener('input', capNhatDem);
  $('gn-form').addEventListener('submit', (e) => e.preventDefault());   // không dùng handler inline (CSP)
  $('ghi-nho').addEventListener('toggle', () => { if ($('ghi-nho').open) taiDanhSach(); });

  return {
    nhan,
    batDau(memory) {         // welcome.memory
      st.available = !!memory?.available;
      st.profiles = memory?.profiles ?? {};
      ve();
      if ($('ghi-nho').open) taiDanhSach();
    },
    doiHoSoHoiThoai() { if (st.xem === null) { ve(); taiDanhSach(); } },
    soDo: () => ({ available: st.available, profiles: st.profiles, soBan: st.items.length, coNhap: !!st.nhap, ...dem }),
  };
}
