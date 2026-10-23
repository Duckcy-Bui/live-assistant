// T5.94 (L-53 artboard 4 "Thu gọn nổi", ui-copy mục 26): cầu nối trang chính ↔ cửa sổ nhỏ qua BroadcastChannel cùng
// origin, tên kênh có session id. Không tạo phiên thứ hai: cửa sổ nhỏ chỉ hiển thị trạng thái trang chính phát ra và gửi
// lệnh; trang chính gọi đúng hàm hiện có. Mọi hàm ở đây thuần hoặc nhận đồ phụ thuộc qua tham số để test bằng node.

export const PHIEN_BAN = 1;
export const NHIP_MS = 1000;          // trang chính phát lại trạng thái mỗi 1 s (nhịp sống)
export const MAT_SAU_MS = 3500;       // cửa sổ nhỏ không nhận gì quá chừng này thì coi là mất trang chính
export const CAU_TOI_DA = 160;        // trích câu gần nhất: khoảng hai dòng
export const LENH = ['listen_toggle', 'vision_toggle', 'interrupt', 'expand'];

export const tenKenh = (sid) => `la-mini-${String(sid ?? '').replace(/[^\w-]/g, '').slice(0, 64)}`;

// ---------- chữ hiển thị (ui-copy 26 "Thu gọn nổi" + "Dải trạng thái"); chung cho trang chính và cửa sổ nhỏ ----------
export const CHU = {
  matCuaSoChinh: 'Mất kết nối với cửa sổ chính',
  matKetNoi: 'Mất kết nối. Phiên vẫn bật, đang tự kết nối lại…',          // chỉ khi phiên đang chạy
  matKetNoiKhongPhien: 'Mất kết nối. Đang thử kết nối lại…',              // phiên đã dừng / chưa bắt đầu (la-po R03)
  daDung: 'Đã dừng phiên. Bấm Bắt đầu để mở lại.',
  chuaBatDau: 'Chưa bắt đầu',
  hetTien: 'Đã chạm trần tiền. Phiên vẫn bật nhưng chưa thể trả lời.',   // la-po chốt b6639f7
  // trang chính hiện khi moCuaSoNho trả null (la-po b6639f7); null chưa chứng minh bị chặn nên không nói nguyên nhân
  khongMoDuoc: 'Chưa mở được cửa sổ thu gọn. Kiểm tra quyền mở cửa sổ bật lên cho trang Live Assistant rồi bấm Thu gọn lại. Bạn vẫn có thể dùng trang chính.',
  tamDungNghe: 'Đã tạm dừng nghe',
  noiChen: 'Bạn vừa nói chen',
  dangNoi: 'Đang nói',
  choNoiTiep: 'Đang chờ bạn nói tiếp',
  chuanBi: 'Đang chuẩn bị câu trả lời…',
  dangNghe: 'Đang nghe',
  chuaCoCau: 'Chưa có câu trả lời.',
  biNgat: '(bị ngắt)',
};

// Trích câu: chữ thật, cắt ở ranh giới từ gần CAU_TOI_DA rồi thêm …; câu bị ngắt giữ "(bị ngắt)".
export function catCau(cau, toiDa = CAU_TOI_DA) {
  const t = typeof cau?.text === 'string' ? cau.text.replace(/\s+/g, ' ').trim() : '';
  if (!t) return CHU.chuaCoCau;
  let s = t;
  if (s.length > toiDa) {
    const k = s.lastIndexOf(' ', toiDa - 1);
    s = `${s.slice(0, k > toiDa * 0.6 ? k : toiDa - 1).replace(/[\s,.;:]+$/, '')}…`;
  }
  return cau.interrupted ? `${s} ${CHU.biNgat}` : s;
}

// Tiêu đề theo thứ tự ưu tiên: mất kết nối / phiên dừng / trần tiền / tạm dừng nghe hơn trạng thái lượt (ui-copy 26).
// "Bạn vừa nói chen" chỉ khi có sự kiện đúng lượt và đang dùng tai nghe; dùng loa không bao giờ hiện.
export function tieuDe(st) {
  if (!st) return CHU.matCuaSoChinh;
  // Chỉ nói "Phiên vẫn bật" khi phiên đang chạy (la-po R03).
  if (st.ket_noi === false) return st.phien === 'dang_chay' ? CHU.matKetNoi : CHU.matKetNoiKhongPhien;
  if (st.phien === 'da_dung') return CHU.daDung;
  if (st.phien !== 'dang_chay') return CHU.chuaBatDau;
  if (st.het_tien) return CHU.hetTien;
  if (st.nghe === 'tam_dung') return CHU.tamDungNghe;
  if (st.luot === 'noi_chen' && st.tai_nghe === true) return CHU.noiChen;
  if (st.luot === 'noi') return CHU.dangNoi;
  if (st.luot === 'cho_noi_tiep') return CHU.choNoiTiep;
  if (st.luot === 'chuan_bi') return CHU.chuanBi;
  return CHU.dangNghe;
}

const dong = (x) => `${(Math.round(x * 10) / 10).toLocaleString('vi-VN')}đ`;
// "Phiên {số}đ", giữ nhãn ước tính / chưa xác định theo số của máy chủ; không có số thì "Phiên —".
export function chuTien(t) {
  if (typeof t?.vnd !== 'number' || !Number.isFinite(t.vnd)) return 'Phiên —';
  let s = `Phiên ${dong(t.vnd)}`;
  if (t.uoc_tinh) s += ' (ước tính)';
  if (t.chua_xac_dinh) s += ' + chưa xác định';
  return s;
}

export const chuHoSo = (st) => [st?.ho_so, st?.model].filter((x) => typeof x === 'string' && x).join(' · ');

// Màu (chỉ bổ trợ chữ): nghe / nói / nói chen / cảnh báo.
export function sacThai(st) {
  if (!st || st.ket_noi === false || st.het_tien || st.phien !== 'dang_chay') return 'canh-bao';
  if (st.nghe === 'tam_dung') return 'tam-dung';
  if (st.luot === 'noi_chen' && st.tai_nghe === true) return 'noi-chen';
  if (st.luot === 'noi') return 'noi';
  return 'nghe';
}

// Chỉ giữ các trường đã biết, đúng kiểu; câu cắt sẵn ở trang chính để không gửi cả câu dài qua kênh.
export function chuanTrangThai(raw) {
  const r = raw ?? {};
  const mot = (v, ds) => (ds.includes(v) ? v : null);
  return {
    phien: mot(r.phien, ['chua_bat_dau', 'dang_chay', 'da_dung']) ?? 'chua_bat_dau',
    ket_noi: r.ket_noi !== false,
    nghe: mot(r.nghe, ['dang_nghe', 'tam_dung']) ?? 'dang_nghe',
    luot: mot(r.luot, ['nghe', 'cho_noi_tiep', 'chuan_bi', 'noi', 'noi_chen']) ?? 'nghe',
    tai_nghe: r.tai_nghe === true,
    nhin: mot(r.nhin, ['off', 'paused', 'on']) ?? 'off',
    ho_so: typeof r.ho_so === 'string' ? r.ho_so.slice(0, 60) : null,
    model: typeof r.model === 'string' ? r.model.slice(0, 60) : null,
    cau: r.cau && typeof r.cau.text === 'string'
      ? { text: catCau({ text: r.cau.text }), interrupted: r.cau.interrupted === true } : null,
    tien: r.tien && typeof r.tien.vnd === 'number'
      ? { vnd: r.tien.vnd, uoc_tinh: r.tien.uoc_tinh === true, chua_xac_dinh: r.tien.chua_xac_dinh === true } : null,
    het_tien: r.het_tien === true,
  };
}

// ---------- trang chính: phát trạng thái, nhận lệnh ----------
// layTrangThai(): object thô (chuanTrangThai sẽ lọc); lenh: {listen_toggle, vision_toggle, interrupt, expand} → hàm hiện có.
export function taoNguon({ sid, layTrangThai, lenh, Kenh = globalThis.BroadcastChannel, henGio = setInterval,
  huyHen = clearInterval, bayGio = () => Date.now() }) {
  const kenh = new Kenh(tenKenh(sid));
  let seq = 0;
  const phat = () => kenh.postMessage({ type: 'state', v: PHIEN_BAN, sid, seq: ++seq, at_ms: bayGio(),
    state: chuanTrangThai(layTrangThai()) });
  kenh.onmessage = async ({ data }) => {
    if (data?.v !== PHIEN_BAN) return;
    if (data.type === 'hello') { phat(); return; }
    if (data.type !== 'cmd' || !LENH.includes(data.cmd) || typeof lenh?.[data.cmd] !== 'function') {
      if (data.type === 'cmd') kenh.postMessage({ type: 'ack', v: PHIEN_BAN, id: data.id, ok: false, code: 'unsupported' });
      return;
    }
    let ok = true;
    try { await lenh[data.cmd](); } catch { ok = false; }
    kenh.postMessage({ type: 'ack', v: PHIEN_BAN, id: data.id, ok });
    phat();
  };
  const hen = henGio(phat, NHIP_MS);
  return {
    phat,                                   // app gọi khi trạng thái đổi (ngoài nhịp 1 s)
    dong() { huyHen(hen); kenh.postMessage({ type: 'bye', v: PHIEN_BAN, sid }); kenh.close(); },
  };
}

// ---------- cửa sổ nhỏ: nhận trạng thái, gửi lệnh; mất trang chính thì báo ----------
export function taoDich({ sid, ve, Kenh = globalThis.BroadcastChannel, henGio = setInterval, huyHen = clearInterval,
  bayGio = () => Date.now() }) {
  const kenh = new Kenh(tenKenh(sid));
  let cuoi = null;            // giờ nhận tin gần nhất
  let st = null;
  let mat = true;
  let dem = 0;
  const veLai = () => ve({ st: mat ? null : st, mat });
  kenh.onmessage = ({ data }) => {
    if (data?.v !== PHIEN_BAN || (data.sid !== undefined && data.sid !== sid)) return;
    if (data.type === 'state') { st = chuanTrangThai(data.state); cuoi = bayGio(); mat = false; veLai(); }
    else if (data.type === 'bye') { mat = true; veLai(); }
  };
  const kiem = () => {
    if (!mat && (cuoi === null || bayGio() - cuoi > MAT_SAU_MS)) { mat = true; veLai(); }
  };
  const hen = henGio(kiem, 500);
  kenh.postMessage({ type: 'hello', v: PHIEN_BAN, sid });
  veLai();
  return {
    gui(cmd) {
      if (!LENH.includes(cmd) || mat) return null;
      const id = `m${(++dem).toString(36)}`;
      kenh.postMessage({ type: 'cmd', v: PHIEN_BAN, sid, id, cmd });
      return id;
    },
    kiem,
    dong() { huyHen(hen); kenh.close(); },
  };
}

// ---------- mở cửa sổ nhỏ (trang chính gọi trong sự kiện bấm nút "Thu gọn") ----------
// Firefox (giả thiết, xem docs/spike/t5.94-mini.md): chưa có document Picture-in-Picture cho trang; dùng cửa sổ phụ
// window.open. Không gọi là "luôn nằm trên mọi ứng dụng".
export function moCuaSoNho(sid, { w = globalThis.window } = {}) {
  const url = `mini.html?sid=${encodeURIComponent(sid)}`;
  return w?.open?.(url, tenKenh(sid), 'popup,width=380,height=260') ?? null;
}
