// T5.83 (plan la-qa bench/T5.81-PLAN.md, lead 15:13, câu chữ ui-copy mục 25): đánh dấu thẻ G2 cho câu hỏi kế tiếp.
// Chỉ bật khi URL có ?do_g2=1.
// - Trang gửi card_mark và chỉ coi là đã xác nhận khi card_mark_result đúng request_id có ok=true (đặt nhãn thì có
//   marker_id, bỏ nhãn thì marker_id=null). Hết giờ chờ ACK thì báo chưa chắc, không quay về lời mời cũ; ACK đến muộn
//   của đúng request đó vẫn được nhận.
// - Máy chủ chụp marker vào lượt lúc người dùng bắt đầu nói rồi bỏ arm (dùng một lần) và báo card_turn. Trang không tự
//   gán nhãn theo thẻ đang chọn hay theo thứ tự lượt. Welcome mới, mất kết nối, bắt đầu/dừng phiên: bỏ arm như máy chủ.
// - "Chép hội thoại (JSON)": {schema_version: 1, messages: [{session_id, turn, role, text, acceptance}]} từ hội thoại
//   trong RAM, ghi vào clipboard khi người dùng bấm. Không gửi chữ lên máy chủ, không ghi xuống đĩa.

export const MA_THE = Object.freeze([1, 2, 3].flatMap((r) => [...'ABCDEFGHIJ'].map((c) => `R${r}-${c}`)));
export const LUOT_PHU = Object.freeze([
  ['cursor_y', 'Con trỏ sang Y (sau R1-C)'],
  ['cursor_x_return', 'Con trỏ về lại X (sau R1-C)'],
  ['think_ky', 'Nghĩ kỹ'],
  ['think_ki', 'Nghĩ kĩ'],
  ['cancel', 'Thử Hủy câu trả lời'],
]);
const TEN_PHU = new Map(LUOT_PHU);
const ID_RE = /^[A-Za-z0-9_-]{1,64}$/;
export const KHOA_NHAN = Object.freeze(['run_id', 'kind', 'card_id', 'auxiliary_id', 'card_attempt_id', 'marker_id']);
const MAX_LUOT = 500;          // bản ghi hội thoại giữ trong RAM (một buổi G2 bù khoảng 40 lượt)
export const CHO_ACK_MS = 3000; // localhost trả ACK trong vài ms; quá mức này thì báo chưa chắc

export const batTheG2 = (thamSo) => thamSo.get('do_g2') === '1';

// run_id từ ?run_id=, không có thì g2-bu-<YYYYMMDD> giờ máy. ?run_id= sai dạng thì null: không tự sửa thành mã khác.
export function maLanChay(thamSo, bayGio = new Date()) {
  const r = thamSo.get('run_id');
  if (r !== null) return ID_RE.test(r) ? r : null;
  const p = (n) => String(n).padStart(2, '0');
  return `g2-bu-${bayGio.getFullYear()}${p(bayGio.getMonth() + 1)}${p(bayGio.getDate())}`;
}

// Các mục của ô chọn: 30 thẻ chính rồi 5 lượt phụ. value "card:R1-A" hoặc "aux:cursor_y".
export function cacLuaChon() {
  return [
    ...MA_THE.map((ma) => ({ value: `card:${ma}`, nhom: '30 thẻ chính', nhan: ma })),
    ...LUOT_PHU.map(([id, ten]) => ({ value: `aux:${id}`, nhom: 'Lượt phụ', nhan: ten })),
  ];
}

export function docLuaChon(value) {
  const [loai, ma] = String(value ?? '').split(':');
  if (loai === 'card' && MA_THE.includes(ma)) return { kind: 'card', card_id: ma, auxiliary_id: null, ma, value };
  if (loai === 'aux' && TEN_PHU.has(ma)) return { kind: 'auxiliary', card_id: null, auxiliary_id: ma, ma, value };
  return null;
}

const giaTriCua = (x) => (x?.kind === 'auxiliary' ? `aux:${x.auxiliary_id}` : `card:${x?.card_id}`);
// {nhãn} của ui-copy 25: "thẻ R1-A" hoặc "lượt phụ {tên}"; chỉ lấy từ danh sách được phép.
export const nhanCua = (x) => (x?.kind === 'auxiliary' ? `lượt phụ ${TEN_PHU.get(x.auxiliary_id)}` : `thẻ ${x?.card_id}`);
const lanCua = (attemptId) => { const m = /-(\d+)$/.exec(attemptId ?? ''); return m ? Number(m[1]) : null; };

// Nhãn lượt máy chủ gửi (card_turn, history): đủ 6 khoá đúng kiểu thì trả bản sao đúng thứ tự khoá, sai dạng thì null.
export function chuanNhan(a) {
  if (!a || typeof a !== 'object') return null;
  const laId = (x) => typeof x === 'string' && ID_RE.test(x);
  if (!laId(a.run_id) || !laId(a.card_attempt_id) || !laId(a.marker_id)) return null;
  if (a.kind === 'card' ? !(MA_THE.includes(a.card_id) && a.auxiliary_id === null)
    : !(a.kind === 'auxiliary' && a.card_id === null && TEN_PHU.has(a.auxiliary_id))) return null;
  return Object.fromEntries(KHOA_NHAN.map((k) => [k, a[k]]));
}

export function taoMaYeuCau(ngauNhien = () => crypto.getRandomValues(new Uint32Array(1))[0]) {
  return `cm-${Date.now().toString(36)}-${ngauNhien().toString(36)}`;
}

// Số lần xác nhận kế tiếp của một mã trong lần chạy; đếm trong localStorage để tải lại trang không trùng card_attempt_id.
function lanKeTiep(luuTru, runId, ma, boNho) {
  const khoa = `la.g2.lan.${runId}`;
  let dem = {};
  try { dem = JSON.parse(luuTru?.getItem(khoa) ?? '{}') ?? {}; } catch { dem = {}; }
  if (typeof dem !== 'object' || Array.isArray(dem)) dem = {};
  const n = Math.max(Number.isInteger(dem[ma]) ? dem[ma] : 0, boNho.get(ma) ?? 0) + 1;
  boNho.set(ma, n);
  dem[ma] = n;
  try { luuTru?.setItem(khoa, JSON.stringify(dem)); } catch { /* chỉ còn đếm trong trang */ }
  return n;
}

export function taoTheG2({ gui, coKetNoi = () => true, runId, luuTru = null, taoMa = taoMaYeuCau }) {
  const st = { cho: null, arm: null, suKien: null };
  const luot = new Map();      // `${session_id} ${turn}` → {session_id, turn, user, assistant, acceptance}
  const demLan = new Map();
  const ranh = () => !st.cho || st.cho.hetHan;

  const banGhi = (sid, turn) => {
    const k = `${sid} ${turn}`;
    let r = luot.get(k);
    if (!r) {
      r = { session_id: sid, turn, user: null, assistant: null, acceptance: null };
      luot.set(k, r);
      while (luot.size > MAX_LUOT) luot.delete(luot.keys().next().value);
    }
    return r;
  };
  const hopLe = (sid, turn) => typeof sid === 'string' && sid !== '' && Number.isInteger(turn) && turn > 0;

  return {
    get runId() { return runId; },
    get dangCho() { return !ranh(); },       // đang chờ ACK, chưa hết giờ: khoá nút
    get cho() { return st.cho; },
    get arm() { return st.arm; },
    get suKien() { return st.suKien; },

    // Trả request_id đã gửi (để nơi gọi hẹn giờ chờ ACK), hoặc null.
    xacNhan(value) {
      const chon = docLuaChon(value);
      if (!chon || !ranh() || runId === null || !coKetNoi()) return null;
      const lan = lanKeTiep(luuTru, runId, chon.ma, demLan);
      const msg = { type: 'card_mark', request_id: taoMa(), action: 'mark', kind: chon.kind, run_id: runId,
        card_id: chon.card_id, auxiliary_id: chon.auxiliary_id, card_attempt_id: `${chon.ma}-${lan}` };
      if (!gui(msg)) return null;
      st.cho = { request_id: msg.request_id, action: 'mark', chon, card_attempt_id: msg.card_attempt_id, lan, hetHan: false };
      return msg.request_id;
    },

    boNhan() {
      if (!ranh() || !coKetNoi()) return null;
      const msg = { type: 'card_mark', request_id: taoMa(), action: 'clear' };
      if (!gui(msg)) return null;
      st.cho = { request_id: msg.request_id, action: 'clear', hetHan: false };
      return msg.request_id;
    },

    // Hết giờ chờ ACK của request này: báo chưa chắc, mở lại nút. ACK đến sau vẫn được nhận nếu chưa có request mới.
    hetHanCho(requestId) {
      if (!st.cho || st.cho.request_id !== requestId || st.cho.hetHan) return false;
      st.cho.hetHan = true;
      st.suKien = { loai: 'mat_ack', action: st.cho.action };
      return true;
    },

    // card_mark_result: chỉ nhận khi đúng request_id đang chờ. Trả true nếu trạng thái đổi.
    nhanKetQua(m) {
      if (!st.cho || m?.request_id !== st.cho.request_id) return false;
      const c = st.cho;
      st.cho = null;
      const loi = () => { st.suKien = { loai: 'loi', action: c.action, chon: c.chon ?? null, code: typeof m.code === 'string' ? m.code : null }; };
      if (m.ok !== true) loi();
      else if (c.action === 'clear') {
        if (m.marker_id !== null) loi();
        else { st.arm = null; st.suKien = { loai: 'da_bo' }; }
      } else if (typeof m.marker_id === 'string' && m.marker_id) {
        st.arm = { chon: c.chon, card_attempt_id: c.card_attempt_id, lan: c.lan, marker_id: m.marker_id };
        st.suKien = { loai: 'xac_nhan', chon: c.chon, lan: c.lan };
      } else loi();
      return true;
    },

    // card_turn {turn, acceptance}: máy chủ đã chụp marker vào lượt (và đã bỏ arm phía máy chủ).
    nhanLuot(sid, m) {
      const acc = chuanNhan(m?.acceptance);
      if (!acc || !hopLe(sid, m.turn)) return false;
      banGhi(sid, m.turn).acceptance = acc;
      if (st.arm?.marker_id === acc.marker_id) st.arm = null;
      st.suKien = { loai: 'gan', turn: m.turn, acc };
      return true;
    },

    // Welcome mới, mất kết nối, bắt đầu/dừng phiên. Chỉ báo khi đang có nhãn đã xác nhận hoặc đang chờ ACK.
    boArm(lyDo) {
      if (!st.arm && !st.cho) return false;
      st.arm = null;
      st.cho = null;
      st.suKien = { loai: 'bo_arm', lyDo };
      return true;
    },

    ghiUser(sid, turn, text) {
      if (hopLe(sid, turn) && typeof text === 'string') banGhi(sid, turn).user = text;
    },
    // user_text dropped: lượt không còn câu hỏi. Lượt đó đã nhận nhãn thì nhắc xác nhận lần mới (không tự khôi phục).
    boUser(sid, turn) {
      const r = luot.get(`${sid} ${turn}`);
      if (!r) return false;
      r.user = null;
      if (!r.acceptance) return false;
      st.suKien = { loai: 'bo_luot', turn, acc: r.acceptance };
      return true;
    },
    // Nguyên assistant_done.text; không thay bằng chữ đã stream. Không có chuỗi thì không có dòng assistant.
    ghiTroLy(sid, turn, text) {
      if (hopLe(sid, turn) && typeof text === 'string') banGhi(sid, turn).assistant = text;
    },
    // history lúc nối lại (tối đa 20 lượt): chữ và nhãn máy chủ đã chụp.
    napLichSu(sid, items) {
      for (const it of Array.isArray(items) ? items : []) {
        if (!hopLe(sid, it?.turn) || typeof it.text !== 'string' || !['user', 'assistant'].includes(it.role)) continue;
        const r = banGhi(sid, it.turn);
        r[it.role] = it.text;
        if ('acceptance' in it) r.acceptance = chuanNhan(it.acceptance);
      }
    },

    banChep() {
      const theoPhien = new Map();
      for (const r of luot.values()) {
        if (!theoPhien.has(r.session_id)) theoPhien.set(r.session_id, []);
        theoPhien.get(r.session_id).push(r);
      }
      const messages = [];
      for (const ds of theoPhien.values()) {
        for (const r of [...ds].sort((a, b) => a.turn - b.turn)) {
          for (const role of ['user', 'assistant']) {
            if (typeof r[role] === 'string') {
              messages.push({ session_id: r.session_id, turn: r.turn, role, text: r[role], acceptance: r.acceptance ? { ...r.acceptance } : null });
            }
          }
        }
      }
      return { schema_version: 1, messages };
    },

    soDo() {
      return { runId,
        cho: st.cho && { action: st.cho.action, chon: st.cho.chon?.value ?? null, card_attempt_id: st.cho.card_attempt_id ?? null, hetHan: st.cho.hetHan },
        arm: st.arm && { ...st.arm, chon: st.arm.chon.value }, suKien: st.suKien && { ...st.suKien }, soLuot: luot.size };
    },
  };
}

// ---------- Câu chữ (ui-copy mục 25, la-po 3a2506c) ----------
// Review la-voice + lead 16:13: khung #the-g2 có thể lọt vào ảnh gửi LLM (chia sẻ tab chứa trang app, hay cả màn
// hình), nên SAU KHI bấm Xác nhận thẻ, mọi câu trong khung không ghi mã thẻ. Mã chỉ thấy ở ô chọn TRƯỚC khi bấm; xác
// nhận thành công thì ô chọn về chỗ trống. Các câu không mã là nháp, chờ la-po.
export const CHU_DA_DANH_DAU = 'Đã đánh dấu câu tiếp';
// Dòng cố định (ui-copy 25 bổ sung, la-po 5686534): đang chờ ACK hoặc mất ACK thì không hiện như sẵn sàng hỏi.
export function chuCauTiep(the) {
  if (the.dangCho) return 'Đang chờ xác nhận';
  if (the.suKien?.loai === 'mat_ack') return 'Chưa rõ nhãn câu tiếp';
  return the.arm ? CHU_DA_DANH_DAU : 'Chưa đánh dấu';
}

// Nguồn chia sẻ và Xác nhận thẻ (lead 16:13, sửa 16:30): mã thẻ có thể lọt vào ảnh khi chia sẻ cả màn hình.
// loai lấy từ loaiNguon() (share-warn.js). Chỉ CHẶN khi loai là 'monitor'. Không rõ loại (Firefox 153 có thể không báo
// trường nào) thì CHO xác nhận nhưng cảnh báo; mã vẫn ẩn sau ACK. 'window'/'browser', không chia sẻ (không có ảnh) và
// nguồn giả của trang (canvas, ?nguon=gia) thì không báo gì. Trả {chan, chu} hoặc null.
export const CHU_CHAN_NGUON = 'Không thể xác nhận thẻ G2 khi đang chia sẻ cả màn hình. Chọn lại cửa sổ viewer rồi xác nhận.';
export const CHU_NGUON_KHONG_RO = 'Không xác định được kiểu nguồn; chỉ chia sẻ cửa sổ viewer.';
export function chanXacNhan({ dangChiaSe, loai, nguonGia = false }) {
  if (!dangChiaSe || nguonGia || loai === 'window' || loai === 'browser') return null;
  return loai === 'monitor' ? { chan: true, chu: CHU_CHAN_NGUON } : { chan: false, chu: CHU_NGUON_KHONG_RO };
}

const GOI_Y_LOI = {
  session_stopped: 'Phiên đã dừng. Bấm “Bắt đầu” rồi xác nhận lại.',
  duplicate_request: 'Yêu cầu này bị trùng. Xác nhận lại với một lần mới trước khi hỏi.',
};
const goiYLoi = (code) => GOI_Y_LOI[code] ?? 'Dữ liệu đánh dấu chưa hợp lệ. Chưa hỏi câu tiếp; nhờ QA kiểm tra.';
const CHU_BO_ARM = {
  mat_ket_noi: 'Đã bỏ xác nhận vì mất kết nối. Kết nối lại rồi chọn thẻ và xác nhận lại trước khi hỏi.',
  ket_noi_lai: 'Đã bỏ xác nhận vì kết nối lại. Chọn thẻ và xác nhận lại trước khi hỏi.',
  phien_moi: 'Phiên mới bắt đầu. Chọn thẻ và xác nhận lại trước khi hỏi.',
  phien_dung: 'Phiên đã dừng. Bấm “Bắt đầu”, rồi chọn thẻ và xác nhận lại trước khi hỏi.',
};
// ui-copy 25 (5686534): ?run_id= sai dạng thì không gửi được.
export const CHU_MA_BUOI_SAI = 'Mã buổi trong địa chỉ chưa hợp lệ. Dùng 1–64 ký tự: chữ A–Z hoặc a–z, số 0–9, dấu - hoặc _.';

function chuSuKien(sk) {
  const lan = (acc) => { const n = lanCua(acc.card_attempt_id); return n === null ? '' : ` (lần ${n})`; };
  switch (sk?.loai) {
    case 'xac_nhan': return `${CHU_DA_DANH_DAU} (lần ${sk.lan}). Bây giờ hãy hỏi.`;
    case 'gan': return `Đã gắn nhãn${lan(sk.acc)} cho lượt ${sk.turn}. Xác nhận thẻ hoặc lượt phụ trước câu tiếp.`;
    case 'bo_luot': return `Lượt ${sk.turn} có nhãn đã bị bỏ. Chọn lại đúng thẻ vừa hỏi và bấm “Xác nhận thẻ” để xác nhận lần mới rồi hỏi lại.`;
    case 'bo_arm': return CHU_BO_ARM[sk.lyDo] ?? CHU_BO_ARM.ket_noi_lai;
    case 'da_bo': return 'Đã bỏ nhãn. Câu hỏi tiếp theo sẽ không có nhãn.';
    case 'mat_ack': return sk.action === 'clear' ? 'Chưa nhận được xác nhận đã bỏ nhãn. Chưa hỏi câu tiếp.'
      : 'Chưa nhận được xác nhận, chưa chắc nhãn đã được đặt. Chưa hỏi câu tiếp.';
    case 'loi': return sk.action === 'clear' ? 'Chưa bỏ được nhãn. Chưa hỏi câu tiếp.'
      : `Chưa xác nhận được ${nhanCua(sk.chon)}. ${goiYLoi(sk.code)}`;
    default: return null;
  }
}

// Dòng trạng thái dưới dòng cố định. Thứ tự: mã buổi sai, đang chờ ACK, mất ACK/ACK lỗi (la-po P2: không để gợi ý
// chọn khác che lời chưa chắc), ô chọn khác nhãn đã xác nhận, việc vừa xảy ra, chưa kết nối, gợi ý khi chưa có nhãn.
// Lúc chờ ACK ô chọn vẫn hiện thẻ vừa bấm nên câu chờ được ghi nhãn; sau ACK thành công thì không ghi mã nữa.
export function chuTrangThai(the, chonHienTai, coKetNoi) {
  if (the.runId === null) return CHU_MA_BUOI_SAI;
  if (the.dangCho) return the.cho.action === 'clear' ? 'Đang bỏ nhãn… Chưa hỏi câu tiếp.' : `Đang xác nhận ${nhanCua(the.cho.chon)}… Chưa hỏi câu tiếp.`;
  if (the.suKien?.loai === 'mat_ack' || the.suKien?.loai === 'loi') return chuSuKien(the.suKien);
  if (the.arm) {
    const chon = docLuaChon(chonHienTai);
    if (chon && chon.value !== giaTriCua(the.arm.chon)) {
      return `Đang chờ hỏi câu đã đánh dấu. Bấm “Xác nhận thẻ” để chuyển sang ${nhanCua(chon)}.`;
    }
  }
  const sk = chuSuKien(the.suKien);
  if (sk) return sk;
  if (!coKetNoi) return 'Chưa kết nối máy chủ nên chưa xác nhận được thẻ.';
  return the.arm ? `${CHU_DA_DANH_DAU} (lần ${the.arm.lan}). Bây giờ hãy hỏi.`
    : 'Câu hỏi lúc này sẽ không có nhãn. Chọn thẻ hoặc lượt phụ rồi bấm “Xác nhận thẻ” trước khi hỏi.';
}

export const CHU_CHEP = {
  rong: 'Chưa có lượt nào để chép.',
  daChep: (n) => `Đã chép ${n} mục hội thoại (JSON). Dán vào tệp QA đã tạo sẵn; chỉ lưu trong máy.`,
  thuCong: 'Chưa chép tự động được. Bấm Ctrl+C để chép phần đã chọn, rồi dán vào tệp QA đã tạo sẵn.',
  loi: 'Chưa chuẩn bị được hội thoại để chép. Giữ trang mở và nhờ QA hỗ trợ.',
};
