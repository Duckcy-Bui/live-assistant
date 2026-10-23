// Mục "Cài đặt" (T5.24, GĐ4; websocket.md 4.17). Thay đổi gửi qua /ws (settings_set), máy chủ lưu data/settings.json.
// Trang chỉ hiện giá trị máy chủ xác nhận (welcome.settings / settings_result); không giữ bản riêng, không hiện key.
// Câu chữ là nháp, chờ la-po chốt vào ui-copy.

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

export function taoCaiDat({ $, gui, nhatKy = () => {} }) {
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
    gui({ type: 'settings_set', request_id: rid, expected_revision: st.revision, changes });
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

  return {
    batDau(s, c) { st = s ?? null; cong = c; $('cai-dat').hidden = !st; ve(); },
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
