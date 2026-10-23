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
  // C03 (la-lead 21:18 duyệt; la-po 4778f11): phiên bật nhưng chưa có micro (mất / mở lại lỗi). Cảnh báo, không phải
  // người dùng tạm dừng; không ghi "Đang thử…" (trang chính biết còn thử hay đã hết, khung nhỏ thì không).
  micChuaSanSang: 'Micro chưa sẵn sàng',
  noiChen: 'Bạn vừa nói chen',
  dangNoi: 'Đang nói',
  // Nghe thử (ui-copy 26, la-po 4743641; cùng chữ với Cài đặt): đang chờ âm / đã có âm (state preview speaking)
  chuanBiMau: 'Đang chuẩn bị mẫu…',
  phatMau: 'Đang phát mẫu…',
  choNoiTiep: 'Đang chờ bạn nói tiếp',
  chuanBi: 'Đang chuẩn bị câu trả lời…',
  dangNghe: 'Đang nghe',
  chuaCoCau: 'Chưa có câu trả lời.',
  biNgat: '(bị ngắt)',
};

// Trích câu (la-lead 17:38): chỉ CÂU ĐẦU TIÊN của câu trả lời, cắt ở dấu kết câu đầu tiên (. ! ? … có khoảng trắng
// hoặc hết chữ phía sau, nên "3.5" không bị cắt); dài hơn CAU_TOI_DA thì cắt ở ranh giới từ rồi thêm …; câu bị ngắt
// giữ "(bị ngắt)". Trang hiện tối đa hai dòng (mini.css).
export function cauDau(text) {
  const t = typeof text === 'string' ? text.replace(/\s+/g, ' ').trim() : '';
  const re = /[.!?…]+[”"’'»)\]]*(?=\s|$)/g;      // dấu đóng nháy/ngoặc sau dấu kết câu vẫn thuộc câu (la-po R07)
  for (let m = re.exec(t); m; m = re.exec(t)) {
    // audit la-po C10: một dấu chấm sau chữ viết tắt thường gặp ("TP. HCM", "Q. 1") trong danh sách
    // đã biết không phải hết câu; không đoán mọi chữ hoa đơn (A. B. vẫn là hai câu).
    if (m[0] === '.' && laVietTat(t.slice(0, m.index).split(' ').pop())) continue;
    return t.slice(0, m.index + m[0].length);
  }
  return t;
}
const VIET_TAT = new Set(['TP', 'Tp', 'TX', 'TT', 'Q', 'P', 'TS', 'ThS', 'PGS', 'GS', 'BS', 'KS', 'Th', 'vd', 'Vd', 'VD',
  'v.v', 'Mr', 'Mrs', 'Ms', 'Dr', 'St']);
const laVietTat = (tu) => VIET_TAT.has(tu);

export function catCau(cau, toiDa = CAU_TOI_DA) {
  let s = cauDau(cau?.text);
  if (!s) return CHU.chuaCoCau;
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
  if (st.nghe === 'chua_san_sang') return CHU.micChuaSanSang;
  if (st.nghe === 'tam_dung') return CHU.tamDungNghe;
  if (st.luot === 'phat_mau') return CHU.phatMau;
  if (st.luot === 'chuan_bi_mau') return CHU.chuanBiMau;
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
  if (!st || st.ket_noi === false || st.het_tien || st.phien !== 'dang_chay' || st.nghe === 'chua_san_sang') return 'canh-bao';
  if (st.nghe === 'tam_dung') return 'tam-dung';
  if (st.luot === 'noi_chen' && st.tai_nghe === true) return 'noi-chen';
  if (st.luot === 'noi' || st.luot === 'phat_mau') return 'noi';
  return 'nghe';
}

// Chỉ giữ các trường đã biết, đúng kiểu; câu cắt sẵn ở trang chính để không gửi cả câu dài qua kênh.
export function chuanTrangThai(raw) {
  const r = raw ?? {};
  const mot = (v, ds) => (ds.includes(v) ? v : null);
  return {
    phien: mot(r.phien, ['chua_bat_dau', 'dang_chay', 'da_dung']) ?? 'chua_bat_dau',
    ket_noi: r.ket_noi !== false,
    nghe: mot(r.nghe, ['dang_nghe', 'tam_dung', 'chua_san_sang']) ?? 'dang_nghe',
    luot: mot(r.luot, ['nghe', 'cho_noi_tiep', 'chuan_bi', 'noi', 'noi_chen', 'chuan_bi_mau', 'phat_mau']) ?? 'nghe',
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

const sidHopLe = (sid) => typeof sid === 'string' && /^[\w-]{1,64}$/.test(sid);
const chuoi = (x) => typeof x === 'string' && x.length > 0 && x.length <= 64;
const NHO_LENH = 64;          // số lệnh gần nhất trang chính nhớ để chống lặp

// ---------- trang chính: phát trạng thái, nhận lệnh ----------
// layTrangThai(): object thô (chuanTrangThai sẽ lọc); lenh: {listen_toggle, vision_toggle, interrupt, expand} → hàm hiện có.
// Mọi tin nhận phải có đúng sid của phiên (cả hello lẫn cmd). Lệnh có (client, id); cùng (client, id) gửi lại thì chỉ
// trả lại ack cũ, không gọi hàm lần nữa (toggle không bị đảo hai lần).
export function taoNguon({ sid, layTrangThai, lenh, Kenh = globalThis.BroadcastChannel, henGio = setInterval,
  huyHen = clearInterval, bayGio = () => Date.now() }) {
  if (!sidHopLe(sid)) throw new Error('mini-bridge: sid không hợp lệ');
  const kenh = new Kenh(tenKenh(sid));
  let seq = 0;
  const daXu = new Map();     // `${client}:${id}` → ack (hoặc Promise khi đang chạy)
  const phat = () => kenh.postMessage({ type: 'state', v: PHIEN_BAN, sid, seq: ++seq, at_ms: bayGio(),
    state: chuanTrangThai(layTrangThai()) });
  const ack = (data, ok, code) => ({ type: 'ack', v: PHIEN_BAN, sid, client: data.client, id: data.id, cmd: data.cmd, ok,
    ...(code ? { code } : {}) });
  kenh.onmessage = async ({ data }) => {
    if (data?.v !== PHIEN_BAN || data.sid !== sid) return;
    if (data.type === 'hello') { phat(); return; }
    if (data.type !== 'cmd' || !chuoi(data.client) || !chuoi(data.id)) return;
    const khoa = `${data.client}:${data.id}`;
    if (daXu.has(khoa)) {
      const cu = await daXu.get(khoa);
      kenh.postMessage(cu);
      return;
    }
    let xong;
    daXu.set(khoa, new Promise((r) => { xong = r; }));
    if (daXu.size > NHO_LENH) daXu.delete(daXu.keys().next().value);
    let tra;
    if (!LENH.includes(data.cmd) || typeof lenh?.[data.cmd] !== 'function') tra = ack(data, false, 'unsupported');
    else {
      try { await lenh[data.cmd](); tra = ack(data, true); } catch { tra = ack(data, false, 'error'); }
    }
    daXu.set(khoa, tra);
    xong(tra);
    kenh.postMessage(tra);
    phat();
  };
  const hen = henGio(phat, NHIP_MS);
  return {
    phat,                                   // app gọi khi trạng thái đổi (ngoài nhịp 1 s)
    dong() { huyHen(hen); kenh.postMessage({ type: 'bye', v: PHIEN_BAN, sid }); kenh.close(); },
  };
}

const taoClient = () => (globalThis.crypto?.randomUUID?.() ?? `${Date.now().toString(36)}${Math.random().toString(36).slice(2)}`)
  .replace(/[^\w-]/g, '').slice(0, 64);

// ---------- cửa sổ nhỏ: nhận trạng thái, gửi lệnh; mất trang chính thì báo ----------
// ve({st, mat, cho}): cho = các lệnh đang chờ ack (nút tương ứng khoá tới khi có ack hoặc quá MAT_SAU_MS).
export function taoDich({ sid, ve, Kenh = globalThis.BroadcastChannel, henGio = setInterval, huyHen = clearInterval,
  bayGio = () => Date.now(), client = taoClient(), khiAck = () => {} }) {
  const hopLe = sidHopLe(sid);
  const kenh = hopLe ? new Kenh(tenKenh(sid)) : null;
  let cuoi = null;            // giờ nhận state gần nhất
  let st = null;
  let mat = true;
  let dem = 0;
  const cho = new Map();      // id → {cmd, at}
  const veLai = () => ve({ st: mat ? null : st, mat, cho: [...new Set([...cho.values()].map((c) => c.cmd))] });
  const hetHan = () => cuoi === null || bayGio() - cuoi > MAT_SAU_MS;
  if (kenh) {
    kenh.onmessage = ({ data }) => {
      if (data?.v !== PHIEN_BAN || data.sid !== sid) return;           // bắt buộc đúng sid
      if (data.type === 'state') { st = chuanTrangThai(data.state); cuoi = bayGio(); mat = false; veLai(); }
      else if (data.type === 'bye') { mat = true; cuoi = null; veLai(); }
      // ack phải đúng client, id VÀ cmd của lệnh đang chờ; sai cmd thì giữ lệnh chờ (la-qa)
      else if (data.type === 'ack' && data.client === client && cho.get(data.id)?.cmd === data.cmd) {
        const c = cho.get(data.id);
        cho.delete(data.id);
        khiAck({ id: data.id, cmd: c.cmd, ok: data.ok === true, code: data.code ?? null });
        veLai();
      }
    };
  }
  const kiem = () => {
    let doi = false;
    for (const [id, c] of cho) if (bayGio() - c.at > MAT_SAU_MS) { cho.delete(id); doi = true; }
    if (!mat && hetHan()) { mat = true; doi = true; }
    if (doi) veLai();
  };
  const hen = henGio(kiem, 500);
  kenh?.postMessage({ type: 'hello', v: PHIEN_BAN, sid, client });
  veLai();
  return {
    client,
    gui(cmd) {
      kiem();                                     // không tin cache: state quá MAT_SAU_MS thì không gửi
      if (!kenh || !LENH.includes(cmd) || mat) return null;
      const id = `m${(++dem).toString(36)}`;
      cho.set(id, { cmd, at: bayGio() });
      kenh.postMessage({ type: 'cmd', v: PHIEN_BAN, sid, client, id, cmd });
      veLai();
      return id;
    },
    kiem,
    dong() { huyHen(hen); kenh?.close(); },
  };
}

// ---------- mở cửa sổ nhỏ (trang chính gọi trong sự kiện bấm nút "Thu gọn") ----------
// T5.97 (la-lead 17:52): Document Picture-in-Picture là đường CHÍNH (khung được thiết kế để nằm trên cửa sổ khác; Firefox
// 153 có, docs/spike/t5.94-mini.md), window.open là DỰ PHÒNG khi không có PiP, PiP bị từ chối hoặc nạp lỗi.
// "Luôn nổi trên" chỉ xác nhận được khi chủ dự án xem trên màn hình thật; chữ trên trang không hứa điều đó.
export const KICH_THUOC = { width: 380, height: 260 };

// Cửa sổ phụ window.open (dự phòng). Không gọi là "luôn nằm trên mọi ứng dụng".
export function moCuaSoNho(sid, { w = globalThis.window } = {}) {
  if (!sidHopLe(sid)) return null;
  const url = `mini.html?sid=${encodeURIComponent(sid)}`;
  return w?.open?.(url, tenKenh(sid), `popup,width=${KICH_THUOC.width},height=${KICH_THUOC.height}`) ?? null;
}

// Nạp mini.html + mini.css vào document của cửa sổ PiP rồi gắn giao diện (mini.js) chạy trong context trang chính;
// trạng thái/lệnh vẫn qua BroadcastChannel như cửa sổ phụ. CSP vẫn áp dụng: chỉ <link> tới mini.css, không <style>.
// conMo(): false khi cửa sổ đã đóng hoặc moThuGon đã bỏ (hết giờ) — kiểm sau mỗi await, không gắn giao diện vào cửa sổ
// đã đóng.
export async function napVaoPip(pip, sid, { w = globalThis.window, goc = new URL('./', import.meta.url),
  conMo = () => !pip.closed } = {}) {
  const chuaDong = () => { if (!conMo()) throw new Error('đã đóng'); };
  const r = await w.fetch(new URL('mini.html', goc), { credentials: 'same-origin' });
  chuaDong();
  if (!r.ok) throw new Error(`mini.html ${r.status}`);
  const html = await r.text();
  chuaDong();                                  // đóng lúc đang đọc text: không parse/append vào document đã đóng
  const nguon = new w.DOMParser().parseFromString(html, 'text/html');
  const d = pip.document;
  d.documentElement.lang = 'vi';
  d.title = nguon.title;
  const link = d.createElement('link');
  link.rel = 'stylesheet';
  link.href = new URL('mini.css', goc).href;
  const daNap = new Promise((ok, loi) => { link.onload = ok; link.onerror = () => loi(new Error('mini.css')); });
  d.head.append(link);
  for (const n of nguon.body.querySelectorAll('script')) n.remove();
  d.body.dataset.sacThai = nguon.body.dataset.sacThai ?? 'canh-bao';
  d.body.append(...[...nguon.body.childNodes].map((n) => d.importNode(n, true)));
  await daNap;
  chuaDong();
  const { gan } = await import('./mini.js');
  chuaDong();
  return gan(d, sid, { win: pip, moRong: () => w.focus?.() });
}

export const NAP_TOI_DA_MS = 3000;   // nạp mini vào PiP quá chừng này thì bỏ PiP, mở cửa sổ phụ (còn trong kích hoạt ~5 s)

// Theo dõi đóng cửa sổ: kiểm closed mỗi 500 ms, thêm pagehide với PiP (cửa sổ phụ thì không: about:blank ban đầu của
// nó có thể phát pagehide khi chuyển sang mini.html). f() gọi baoDong đúng một lần; boQua() gỡ theo dõi
// mà không báo (khi moThuGon tự đóng PiP lỗi để chuyển sang cửa sổ phụ).
function theoDoiDong(cuaSo, baoDong, henGio, huyHen, pagehide = false) {
  let xong = false;
  let hen = null;
  const f = () => { if (xong) return; xong = true; huyHen(hen); baoDong(); };
  hen = henGio(() => { if (cuaSo.closed) f(); }, 500);
  if (pagehide) cuaSo.addEventListener?.('pagehide', f);
  return { f, boQua() { xong = true; huyHen(hen); } };
}

// Mở "Thu gọn": PiP trước, lỗi thì window.open. PHẢI gọi ngay trong cú bấm của người dùng: requestWindow được gọi
// đồng bộ trước mọi await (lỗi ném đồng bộ cũng rơi về cửa sổ phụ). Trả {kieu: 'pip' | 'popup', cuaSo, loiPip,
// daDong, dong()} hoặc null (không mở được: trang chính hiện CHU.khongMoDuoc). khiDong({kieu}) được gọi đúng một lần
// khi cửa sổ đóng (người dùng đóng, dong(), hoặc trang đi) — kể cả khi người dùng đóng PiP lúc đang nạp: khi đó promise
// trả handle có daDong: true (khiDong đã gọi trước), giao diện không được gắn vào cửa sổ đã đóng.
export async function moThuGon(sid, { w = globalThis.window, khiDong = () => {}, henGio = setInterval,
  huyHen = clearInterval, nap = napVaoPip, napToiDaMs = NAP_TOI_DA_MS, henMot = setTimeout, huyMot = clearTimeout } = {}) {
  if (!sidHopLe(sid)) return null;
  const dpip = w?.documentPictureInPicture;
  let pip = null;
  let loiPip = null;
  if (typeof dpip?.requestWindow === 'function') {
    try { pip = await dpip.requestWindow({ ...KICH_THUOC }); } catch (e) { loiPip = e?.name || 'Error'; }
  } else loiPip = 'unsupported';

  if (pip) {
    let daDong = false;      // người dùng đóng PiP
    let boPip = false;       // moThuGon bỏ PiP (lỗi nạp / hết giờ)
    let gan = false;         // đã nạp xong, handle đã trả
    let xongDua = null;
    const dua = new Promise((r) => { xongDua = r; });
    const td = theoDoiDong(pip, () => { daDong = true; xongDua('dong'); if (gan) khiDong({ kieu: 'pip' }); }, henGio, huyHen, true);
    const hen = henMot(() => xongDua('het_gio'), napToiDaMs);
    nap(pip, sid, { w, conMo: () => !daDong && !boPip && !pip.closed })
      .then(() => xongDua('ok'), (e) => xongDua(`nap: ${e?.message ?? e}`));
    const kq = await dua;
    huyMot(hen);
    if (kq === 'ok' && !daDong) {
      gan = true;
      return { kieu: 'pip', cuaSo: pip, loiPip: null, daDong: false, dong() { try { pip.close(); } catch { /* đã đóng */ } td.f(); } };
    }
    if (daDong || kq === 'dong') {
      // người dùng đóng PiP lúc đang nạp: báo một lần, không mở cửa sổ khác thay
      khiDong({ kieu: 'pip' });
      return { kieu: 'pip', cuaSo: pip, loiPip: 'dong_khi_nap', daDong: true, dong() {} };
    }
    boPip = true;
    td.boQua();
    loiPip = kq;              // 'het_gio' hoặc 'nap: …'
    try { pip.close(); } catch { /* đã đóng */ }
  }

  const cuaSo = moCuaSoNho(sid, { w });
  if (!cuaSo) return null;
  const td = theoDoiDong(cuaSo, () => khiDong({ kieu: 'popup' }), henGio, huyHen);
  return { kieu: 'popup', cuaSo, loiPip, daDong: false, dong() { try { cuaSo.close(); } catch { /* đã đóng */ } td.f(); } };
}
