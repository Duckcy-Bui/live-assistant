// Mục "Cài đặt" (T5.24, GĐ4; websocket.md 4.17). Thay đổi gửi qua /ws (settings_set), máy chủ lưu data/settings.json.
// Trang chỉ hiện giá trị máy chủ xác nhận (welcome.settings / settings_result); không giữ bản riêng, không hiện key.
// Câu chữ là nháp, chờ la-po chốt vào ui-copy.
import { cauGiongRiengTu } from './privacy-copy.js';

const CHE_DO = { suspend: 'suspend', 'idle+suspend': 'idle+suspend', off: false };
const TEN_KHOA = { tts_voice: 'giọng đọc', voice_commands: 'lệnh nói', inhibit: 'giữ máy thức', light_model: 'model trả lời' };

// T4.88 / L-48, ui-copy mục 19 (la-po 1836c76): nhãn một lựa chọn model. Tiền ước tính là số của máy chủ (brain).
const LY_DO_MODEL = { no_key: 'chưa có khóa truy cập cho model này', no_price: 'chưa có bảng giá của shop cho model này' };
const dongUocTinh = (x) => `${x.toLocaleString('vi-VN', { maximumFractionDigits: 1 })}đ`;
export function nhanModel(m) {
  if (!m.available) return `${m.name} — chưa dùng được: ${LY_DO_MODEL[m.reason] ?? 'chưa sẵn sàng'}`;
  return typeof m.est_vnd_per_turn === 'number' ? `${m.name} — khoảng ${dongUocTinh(m.est_vnd_per_turn)}/lượt` : `${m.name} — chưa ước tính được tiền`;
}

// T5.57: model chỉ dùng làm nguồn dự phòng (reason fallback_only) không phải lựa chọn cho lượt thường.
export const modelChoChon = (ds) => (ds ?? []).filter((m) => m.reason !== 'fallback_only');

// Các khoá đổi so với giá trị máy chủ đang dùng. Chọn "Theo cấu hình" (giọng rỗng) = null: về mặc định của config.toml.
export function thayDoi(dangDung, chon) {
  const out = {};
  for (const [k, v] of Object.entries(chon)) if (v !== dangDung[k]) out[k] = v;
  return out;
}

// Dòng báo sau khi lưu: phần đã lưu nhưng chưa có tác dụng ở phiên này (hook voice/brain chưa có).
export function chuApDung(applied, khoaVuaDoi) {
  const cho = khoaVuaDoi.filter((k) => applied?.[k] === 'pending' || applied?.[k] === 'error').map((k) => TEN_KHOA[k] ?? k);
  if (!cho.length) return 'Đã lưu cài đặt.';
  const phan = cho.join(', ');
  return `Đã lưu cài đặt. ${phan[0].toUpperCase()}${phan.slice(1)} chưa có hiệu lực ở phiên này.`;
}

// T5.92/T5.93 (L-53): "Nghe thử" giọng, câu chữ theo ui-copy mục 26 (la-po 4070074): Nghe thử / Đang chuẩn bị mẫu… /
// Đang phát mẫu… (chỉ khi đã có âm, tts_start preview) / lỗi theo mã. Máy chủ chỉ đọc bằng VieNeu trong máy (0đ, không
// shop/Piper), tối đa 1 lần/3 s, chỉ khi phiên rảnh (voice.md mục 17). Nghe thử không đổi giọng đã lưu.
export const CAU_NGHE_THU = 'Xin chào. Đây là giọng đọc bạn đang nghe thử.';
export const NGHE_THU_CACH_MS = 3000;
export const CHU_CHUAN_BI_MAU = 'Đang chuẩn bị mẫu…';
export const CHU_DANG_PHAT_MAU = 'Đang phát mẫu…';
export const CHU_CHUA_PHAT_MAU = 'Chưa phát được mẫu giọng.';
// Review la-frontend 17:30: mất kết nối hoặc không bao giờ có tts_start thì không để chữ đứng mãi.
export const MAU_CHO_TOI_DA_MS = 8000;     // từ lúc bấm tới tts_start preview
export const MAU_PHAT_TOI_DA_MS = 20000;   // từ tts_start tới tts_end preview (câu mẫu khoảng 3 s)
const LOI_NGHE_THU = {
  busy: 'Đang có lượt nói hoặc trả lời. Chờ xong rồi nghe thử.',
  rate_limited: 'Chờ ít nhất 3 giây rồi bấm Nghe thử.',
  bad_voice: 'Giọng này không có trong danh sách. Chọn lại giọng.',
  no_local_tts: 'Giọng trong máy chưa sẵn sàng. Chưa phát được mẫu giọng.',
  tts_local_unavailable: 'Giọng trong máy chưa sẵn sàng. Chưa phát được mẫu giọng.',
};
// Máy chủ nhận yêu cầu thì chưa có âm: "Đang chuẩn bị mẫu…", chờ tts_start preview mới báo đang phát.
export function chuNgheThu(m) {
  if (m?.ok) return CHU_CHUAN_BI_MAU;
  return LOI_NGHE_THU[m?.code] ?? CHU_CHUA_PHAT_MAU;
}

// Chi phí trong ngày (L-35/L-43): số của máy chủ (tin cost), trang không tự tính. Cảnh báo từ 80%.
const dong = (x) => `${Math.round(x).toLocaleString('vi-VN')}đ`;
export function chuTien(t) {
  const tran = typeof t?.tran_vnd === 'number' && t.tran_vnd > 0 ? t.tran_vnd : null;
  const da = typeof t?.da_dung_vnd === 'number' && t.da_dung_vnd >= 0 ? t.da_dung_vnd : null;
  const pct = tran !== null && da !== null ? Math.min(100, (da / tran) * 100) : null;
  return { tran: tran === null ? '—' : dong(tran), daDung: da === null ? '—' : dong(da) + (pct === null ? '' : ` (${Math.round(pct)}%)`),
    pct, canhBao: pct !== null && pct >= 80 };
}

// gui(m) trả false khi chưa gửi được (ws-client guiJson); giá trị khác coi là đã gửi.
export function taoCaiDat({ $, gui, nhatKy = () => {}, veVePhien = null, henGio = setTimeout, huyHen = clearTimeout }) {
  let st = null;            // welcome.settings / settings_result.settings
  let cong = { quanSat: false, ghiNho: false };
  const cho = new Map();    // request_id → khoá đã gửi
  let dem = 0;

  const bao = (chu) => { $('cd-thong-bao').textContent = chu; };

  function ve() {
    if (!st) return;
    const v = st.values;
    // Giọng đọc: danh sách lấy từ voice (sau T4.40); chưa có thì khoá ô chọn.
    const sel = $('cd-giong');
    sel.textContent = '';
    sel.append(new Option('Theo cấu hình', ''));
    for (const g of st.voices ?? []) sel.append(new Option(g.name, g.id));
    sel.value = v.tts_voice ?? '';
    // ui-copy mục 13: chỉ hiện chọn giọng khi voice đã có danh sách (T4.40); tên giữ đúng theo engine.
    $('cd-giong-nhan').hidden = $('cd-giong-o').hidden = !st.voices;
    const ten = (st.voices ?? []).find((g) => g.id === v.tts_voice)?.name;
    $('cd-giong-chu').textContent = ten ? `Giọng đang chọn: ${ten}` : '';
    // Model lượt thường: danh sách và tiền ước tính từ brain (model_catalog); chưa có thì ẩn ô chọn.
    const selM = $('cd-model');
    selM.textContent = '';
    const macDinh = (st.models ?? []).find((m) => m.id === st.defaults?.light_model);
    selM.append(new Option(macDinh ? `Theo cấu hình (${macDinh.name})` : 'Theo cấu hình', ''));
    for (const m of modelChoChon(st.models)) {
      const o = new Option(nhanModel(m), m.id);
      o.disabled = !m.available;
      selM.append(o);
    }
    selM.value = st.overridden?.includes('light_model') ? v.light_model : '';
    $('cd-model-nhan').hidden = $('cd-model-o').hidden = !st.models;
    const dangDung = (st.models ?? []).find((m) => m.id === v.light_model);
    // Theo giá trị máy chủ đã lưu (st.values), không theo ô chọn chưa lưu.
    $('cd-model-chu').textContent = dangDung ? `Theo cài đặt: ${nhanModel(dangDung)}` : '';
    for (const r of document.querySelectorAll('input[name="cd-giu-thuc"]')) r.checked = CHE_DO[r.value] === v.inhibit;
    $('cd-giu-thuc-chu').textContent = st.inhibit_supported ? '' : 'Máy chưa hỗ trợ giữ máy thức. Lựa chọn được lưu nhưng chưa có hiệu lực.';
    $('cd-lenh-noi').checked = !!v.voice_commands;
    // L-38/L-39/L-41, ui-copy 15 (la-po 333c857): cờ tổng chỉ bật sau buổi nghiệm thu GĐ2; khi đã mở, tính năng vẫn
    // tắt mặc định theo phiên/hồ sơ nên không nói "đã bật".
    const choG2 = 'Đã duyệt, sẽ bật sau buổi nghiệm thu GĐ2.';
    const sanSang = 'Đã sẵn sàng. Dùng nút riêng để bật hoặc tắt.';
    $('cd-quan-sat').textContent = cong.quanSat ? sanSang : choG2;
    $('cd-ghi-nho').textContent = cong.ghiNho ? sanSang : choG2;
    $('cd-mac-dinh').disabled = !st.overridden?.length;
    if (st.load_error) bao('Không đọc được cài đặt đã lưu; đang dùng mặc định.');
  }

  function dangChon() {
    const r = document.querySelector('input[name="cd-giu-thuc"]:checked');
    return { tts_voice: $('cd-giong').value || null, inhibit: r ? CHE_DO[r.value] : st.values.inhibit, voice_commands: $('cd-lenh-noi').checked,
      light_model: $('cd-model').value || null };
  }

  function guiDoi(changes) {
    if (!st || !Object.keys(changes).length) { bao('Chưa có thay đổi.'); return; }
    const rid = `cd${Date.now().toString(36)}${dem++}`;
    cho.set(rid, Object.keys(changes));
    $('cd-luu').disabled = true;
    bao('Đang lưu…');
    if (gui({ type: 'settings_set', request_id: rid, expected_revision: st.revision, changes }) === false) {
      cho.delete(rid);
      $('cd-luu').disabled = false;
      bao('Chưa lưu được cài đặt.');
    }
  }

  $('cd-luu').onclick = () => {
    if (!st) return;
    // Giọng "Theo cấu hình" khi chưa ghi đè thì không tính là đổi.
    const chon = dangChon();
    const v = { ...st.values, tts_voice: st.overridden.includes('tts_voice') ? st.values.tts_voice : null,
      light_model: st.overridden.includes('light_model') ? st.values.light_model : null };
    guiDoi(thayDoi(v, chon));
  };
  $('cd-mac-dinh').onclick = () => guiDoi(Object.fromEntries((st?.overridden ?? []).map((k) => [k, null])));

  // "← Về phiên": đóng khung Cài đặt (la-ui có thể truyền veVePhien để chuyển màn hình).
  $('cd-ve-phien').onclick = () => {
    if (veVePhien) veVePhien();
    else $('cai-dat').open = false;
  };

  // Nghe thử: giọng đang chọn ở ô (chưa cần lưu); "Theo cấu hình" = null, máy chủ đọc bằng giọng hiện tại của phiên.
  const choNgheThu = new Set();
  let henMau = null;
  let henNut = null;
  const chuMau = (c) => { $('cd-nghe-thu-chu').textContent = c; };
  // Hết giờ: còn "Đang chuẩn bị mẫu…" thì báo chưa phát được; còn "Đang phát mẫu…" thì xoá chữ.
  function datHenMau(ms) {
    huyHen(henMau);
    henMau = henGio(() => {
      henMau = null;
      choNgheThu.clear();
      const c = $('cd-nghe-thu-chu').textContent;
      if (c === CHU_CHUAN_BI_MAU) chuMau(CHU_CHUA_PHAT_MAU);
      else if (c === CHU_DANG_PHAT_MAU) chuMau('');
    }, ms);
  }
  function datLaiMau() {
    huyHen(henMau);
    huyHen(henNut);
    henMau = henNut = null;
    choNgheThu.clear();
    chuMau('');
    $('cd-nghe-thu').disabled = false;
  }
  $('cd-nghe-thu').onclick = () => {
    const rid = `nt${Date.now().toString(36)}${dem++}`;
    $('cd-nghe-thu').disabled = true;
    henNut = henGio(() => { henNut = null; $('cd-nghe-thu').disabled = false; }, NGHE_THU_CACH_MS);
    if (gui({ type: 'tts_preview', request_id: rid, voice: $('cd-giong').value || null, text: CAU_NGHE_THU }) === false) {
      chuMau(CHU_CHUA_PHAT_MAU);      // chưa gửi được (mất kết nối): báo ngay, không chờ
      return;
    }
    choNgheThu.add(rid);
    chuMau(CHU_CHUAN_BI_MAU);
    datHenMau(MAU_CHO_TOI_DA_MS);
  };

  return {
    // welcome mới (kể cả sau mất kết nối): xoá trạng thái Nghe thử cũ.
    // c.privacy = welcome.privacy: câu riêng tư giọng đọc theo tts_mode/tts thật (R08), cùng hàm với đoạn đầu trang.
    batDau(s, c) {
      st = s ?? null; cong = c; $('cai-dat').hidden = !st; datLaiMau();
      const g = cauGiongRiengTu(c?.privacy);
      $('cd-rieng-tu-giong').textContent = `${g.truoc}${g.ten ?? ''}${g.sau}`;
      ve();
    },
    nhanKetQua(m) {
      const khoa = cho.get(m.request_id);
      if (!khoa) return false;
      cho.delete(m.request_id);
      $('cd-luu').disabled = false;
      if (m.settings) st = m.settings;
      ve();
      if (m.ok) bao(chuApDung(m.settings?.applied, khoa));
      else if (m.code === 'conflict') bao('Cài đặt đã thay đổi ở nơi khác. Đã tải giá trị mới; kiểm tra rồi lưu lại.');
      else if (m.code === 'io_error') bao('Chưa lưu được cài đặt.');
      // invalid/unsupported: máy chủ trả câu dễ hiểu (ui-copy 16); thiếu thì câu chung, không hiện mã
      else bao(m.message ? `Chưa lưu: ${m.message.replace(/\.$/, '')}.` : 'Chưa lưu được cài đặt. Kiểm tra lựa chọn rồi thử lại.');
      nhatKy(`Cài đặt: ${m.ok ? 'đã lưu' : 'chưa lưu được'} (${khoa.map((k) => TEN_KHOA[k] ?? k).join(', ')}).`);
      return true;
    },
    // tts_preview_result {request_id, ok, code}: app chuyển vào đây (T5.93).
    nhanNgheThu(m) {
      if (!choNgheThu.delete(m?.request_id)) return false;
      if (!(m.ok && $('cd-nghe-thu-chu').textContent === CHU_DANG_PHAT_MAU)) chuMau(chuNgheThu(m));   // đã có âm thì giữ
      if (!m.ok) { huyHen(henMau); henMau = null; }
      return true;
    },
    // tts_start có preview: true (đã có âm của mẫu): app gọi để báo đang phát; tts_end preview thì gọi xongMau.
    dangPhatMau() { chuMau(CHU_DANG_PHAT_MAU); datHenMau(MAU_PHAT_TOI_DA_MS); },
    xongMau() {
      huyHen(henMau);
      henMau = null;
      const c = $('cd-nghe-thu-chu').textContent;
      if (c === CHU_DANG_PHAT_MAU || c === CHU_CHUAN_BI_MAU) chuMau('');
    },
    // {tran_vnd, da_dung_vnd} từ tin cost của máy chủ; thiếu thì giữ "—".
    capNhatTien(t) {
      const c = chuTien(t);
      $('cd-tran').textContent = c.tran;
      $('cd-da-dung').textContent = c.daDung;
      $('cd-thanh-day').style.width = `${c.pct ?? 0}%`;
      $('cd-thanh-day').classList.toggle('canh-bao', c.canhBao);
    },
    soDo: () => (st ? { revision: st.revision, values: st.values, overridden: st.overridden, applied: st.applied } : null),
    // T5.44 (ui-copy 20): model lượt thường theo giá trị máy chủ đã lưu, tên theo danh sách của brain.
    // Không có trong danh sách thì null (không đoán tên).
    modelDangDung() {
      const m = (st?.models ?? []).find((x) => x.id === st.values?.light_model);
      return m?.name ? { id: m.id, name: m.name } : null;
    },
    tenModel: (id) => (st?.models ?? []).find((m) => m.id === id)?.name ?? null,
  };
}
