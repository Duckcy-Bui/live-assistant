// Bảng "Chi phí từng lượt" (T5.16, L-35; websocket.md 4.8; câu chữ ui-copy mục 10).
// Mỗi lượt đúng một dòng, mới nhất ở trên; tin cost.last cập nhật đè theo turn (upsert), không cộng lặp.
// Không tự cộng các dòng ra tổng: tổng phiên/ngày/giờ lấy đúng số của máy chủ.
// `unknown`: TTS đã giữ chỗ nhưng chưa có sự kiện engine (brain.md mục 9); hiện như khoản chưa xác định.
// Engine lạ hiện "Chưa rõ giọng" (ui-copy 16), không đoán; VieNeu chỉ khi engine báo đúng vieneu_local.
import { GIOI_HAN } from './gioi-han.js';

const TEN_ENGINE = { openai: 'OpenAI', gemini: 'Gemini', piper: 'Piper', vieneu_local: 'VieNeu', fixture: 'Nguồn mẫu', fake: 'Nguồn thử', unknown: 'Chưa rõ giọng' };

const so = (x) => typeof x === 'number' && Number.isFinite(x);
export const dong = (x) => (so(x) ? `${x.toLocaleString('vi-VN', { maximumFractionDigits: 1 })}đ` : '–');
export const credit = (x) => (so(x) ? x.toLocaleString('vi-VN', { minimumFractionDigits: 4, maximumFractionDigits: 4 }) : '–');

// Credit của một dòng = tiền đồng / credit_to_vnd (ui-copy mục 10, brain.md mục 9): không dùng tỷ giá riêng
// trong event (credit_usd); không có hệ số thì null → "Chưa quy đổi được credit".
export function creditCuaDong(last, heSo) {
  if (!last) return null;
  return so(last.total_vnd) && so(heSo) && heSo > 0 ? last.total_vnd / heSo : null;
}

export function nhanTrangThai(last) {
  if (!last || last.completed === false) return 'Đang cập nhật';
  if (last.unknown) return 'Ước tính — còn khoản chưa xác định';
  if (last.estimated) return 'Ước tính';
  return 'Đã có số liệu sử dụng — chưa đối soát shop';
}

// Lượt đã mở request TTS shop: chữ câu trả lời đã gửi ra ngoài (ui-copy 13), kể cả khi VieNeu thắng.
const GUI_SHOP = ' · Đã gửi chữ sang dịch vụ đọc của shop';

export function chuTts(last) {
  return chuTtsGoc(last) + (last?.tts_text_sent ? GUI_SHOP : '');
}

function chuTtsGoc(last) {
  const e = last?.tts_by_engine;
  if (!e || !Object.keys(e).length) return so(last?.tts_vnd) ? dong(last.tts_vnd) : '–';
  return Object.entries(e).map(([k, v]) => `${TEN_ENGINE[k] ?? 'Chưa rõ giọng'}: ${dong(v?.vnd)}${v?.unknown || !(k in TEN_ENGINE) || k === 'unknown' ? ' (chưa xác định)' : ''}`).join(' · ');
}

export function chuModel(last) {
  const ds = [...new Set([last?.llm_model, ...(last?.models ?? [])].filter(Boolean))];
  return ds.length ? ds.join(', ') : '–';
}

// T5.57 (websocket.md 4.8, ui-copy 23): câu trả lời của lượt do nguồn LLM dự phòng tạo (attempt thắng). Chỉ dựa vào
// cờ brain gửi; thiếu thì không ghi. Lượt chỉ thử dự phòng mà không thắng thì không gắn dấu này.
export const CHU_DU_PHONG = 'Lượt này dùng nguồn dự phòng';
export const laDuPhong = (last) => last?.provider_is_fallback === true;
export function chuModelHien(last) {
  return chuModel(last) + (laDuPhong(last) ? ` · ${CHU_DU_PHONG}` : '');
}

export function chuToken(last) {
  const t = (x) => (so(x) ? x.toLocaleString('vi-VN') : 'Chưa rõ');
  return `${t(last?.input_tokens)} / ${t(last?.output_tokens)}`;
}

// CSV: cùng nhãn, số gốc, hệ số quy đổi và trạng thái; không có câu hỏi/trả lời/ảnh/token xác thực.
// T4.48: định danh dòng (session_id, turn) để gộp nhiều phiên không trùng lượt; credit_to_vnd là hệ số đã dùng cho
// chính dòng đó (lúc nhận tin cost của lượt), không áp hệ số mới cho dòng cũ.
const COT = ['session_id', 'turn', 'model_thuc_te', 'token_vao', 'token_ra', 'llm_vnd', 'tts_vnd', 'tts_theo_giong', 'trong_do_da_huy_vnd',
  'tong_vnd', 'tong_credit', 'credit_to_vnd', 'uoc_tinh', 'con_khoan_chua_xac_dinh', 'xong', 'trang_thai', 'da_gui_chu_giong_shop',
  'nguon_llm', 'nguon_du_phong'];   // T5.57: id nguồn và cờ dự phòng; trống khi brain không gửi
const oCsv = (v) => {
  const x = v === null || v === undefined ? '' : String(v);
  return /[",\n]/.test(x) ? `"${x.replace(/"/g, '""')}"` : x;
};
export const CHU_THICH_LAM_TRON = 'Mỗi ô trên trang làm tròn riêng; tổng tính từ số chưa làm tròn.';
// Dòng chú thích cuối file (bắt đầu bằng #) nói số trong file là số gốc.
const CHU_THICH_CSV = `# ${CHU_THICH_LAM_TRON} Số trong file này là số gốc, chưa làm tròn.`;

export function taoCsv(dongs, heSo) {
  const hang = dongs.map(({ turn, last, session, heSo: heSoDong }) => [session ?? '', turn, chuModel(last), last?.input_tokens ?? '', last?.output_tokens ?? '',
    last?.llm_vnd ?? '', last?.tts_vnd ?? '',
    Object.entries(last?.tts_by_engine ?? {}).map(([k, v]) => `${k}:${v?.vnd ?? ''}`).join(';'),
    last?.discarded_vnd ?? '', last?.total_vnd ?? '', creditCuaDong(last, heSoDong ?? heSo) ?? '', heSoDong ?? heSo ?? '',
    last?.estimated ?? '', last?.unknown ?? '', last?.completed ?? '', nhanTrangThai(last), last?.tts_text_sent ?? '',
    typeof last?.provider === 'string' ? last.provider : '', typeof last?.provider_is_fallback === 'boolean' ? last.provider_is_fallback : '']);
  return [COT, ...hang].map((r) => r.map(oCsv).join(',')).join('\n') + '\n' + CHU_THICH_CSV + '\n';
}

// T5.60: giữ GIOI_HAN.dongTien dòng mới nhất (CSV, window.__laTien), vẽ GIOI_HAN.dongTienHienThi dòng. Số đầy đủ ở
// data/logs/turns-*.jsonl của máy chủ (T5.50).
function catDong(dongs) {
  if (dongs.length > GIOI_HAN.dongTien) dongs.length = GIOI_HAN.dongTien;   // đã sắp mới nhất ở đầu
}

export function taoBangTien({ $, khiGuiChuShop = () => {} }) {
  const dongs = [];            // [{turn, last|null, phien, session}] mới nhất ở đầu
  let heSo = null;
  let phien = 0;
  let sessionId = null;        // session_id của máy chủ (welcome); selector ổn định cho QA
  let tongCuoi = null;         // tin cost gần nhất: tổng phiên/ngày/giờ đúng số máy chủ
  const COT_HIEN = ['luot', 'model', 'token', 'llm', 'tts', 'da_huy', 'credit', 'tong', 'trang_thai'];
  const dem = { capNhat: 0 };

  function tim(turn) { return dongs.find((d) => d.turn === turn && d.phien === phien); }

  function ve() {
    const tb = $('bt-bang').tBodies[0];
    tb.textContent = '';
    // ui-copy 23 (audit la-po C11): có dòng mang dấu dự phòng thì hiện lời giải thích dưới bảng
    $('bt-du-phong').hidden = !dongs.slice(0, GIOI_HAN.dongTienHienThi).some((d) => laDuPhong(d.last));
    // Vừa sang phiên mới mà chưa có dòng nào của phiên đó: vẫn kẻ vạch ở trên cùng.
    let phienTruoc = dongs.length && dongs[0].phien !== phien ? phien : null;
    for (const d of dongs.slice(0, GIOI_HAN.dongTienHienThi)) {
      if (phienTruoc !== null && d.phien !== phienTruoc) {
        const tr = tb.insertRow();
        const td = tr.insertCell();
        td.colSpan = 9;
        td.className = 'vach';
        td.textContent = 'Phiên mới';
      }
      phienTruoc = d.phien;
      const l = d.last;
      const tr = tb.insertRow();
      // Selector ổn định: tr[data-session][data-turn], td[data-cot] (T5.20).
      tr.dataset.turn = d.turn;
      tr.dataset.phien = d.phien;
      if (d.session) tr.dataset.session = d.session;
      if (l?.tts_text_sent) tr.dataset.ttsTextSent = '1';
      if (laDuPhong(l)) tr.dataset.nguonDuPhong = '1';
      tr.dataset.trangThai = l ? (l.completed === false ? 'dang_cap_nhat' : l.unknown ? 'chua_xac_dinh' : l.estimated ? 'uoc_tinh' : 'co_usage') : 'cho_tien';
      const cr = creditCuaDong(l, d.heSo ?? heSo);   // hệ số của chính dòng này
      [String(d.turn), chuModelHien(l), chuToken(l), dong(l?.llm_vnd), chuTts(l), dong(l?.discarded_vnd),
        l ? (cr === null ? 'Chưa quy đổi được credit' : credit(cr)) : '–', dong(l?.total_vnd), nhanTrangThai(l)].forEach((chu, i) => {
        const td = tr.insertCell();
        td.dataset.cot = COT_HIEN[i];
        td.textContent = chu;
      });
    }
  }

  function veTong(c) {
    const cr = (vnd) => (so(vnd) && so(heSo) && heSo > 0 ? `${credit(vnd / heSo)} credit · ` : '');
    $('bt-tong-phien').textContent = so(c.session) ? `Phiên này: ${cr(c.session)}${dong(c.session)}` : 'Phiên này: chưa tính được.';
    $('bt-tong-ngay').textContent = so(c.today) ? `Hôm nay: ${cr(c.today)}${dong(c.today)}${so(c.day_cap) ? ` / ${dong(c.day_cap)}` : ''}` : '';
    $('bt-gio').textContent = so(c.hour_rate)
      ? `Mức dùng quy đổi: ${so(heSo) ? `${credit(c.hour_rate / heSo)} credit/giờ · ` : ''}${dong(c.hour_rate)}/giờ`
      : 'Mức dùng mỗi giờ: chưa đủ số liệu';
  }

  function upsert(last, baoMoi = true) {
    if (!last || typeof last.turn !== 'number') return;
    const d = tim(last.turn);
    if (baoMoi && last.tts_text_sent && !d?.last?.tts_text_sent) khiGuiChuShop(last.turn);   // rows khi nối lại: không báo lại
    if (d) Object.assign(d, { last, heSo });
    else dongs.unshift({ turn: last.turn, last, phien, session: sessionId, heSo });
    dongs.sort((a, b) => (b.phien - a.phien) || (b.turn - a.turn));
    catDong(dongs);
    dem.capNhat++;
  }

  return {
    // Mỗi tin cost: hệ số, tổng, dòng của lượt (upsert), toàn bộ dòng khi nối lại (rows).
    nhanCost(c) {
      if (so(c.credit_to_vnd)) heSo = c.credit_to_vnd;
      if (Array.isArray(c.rows)) for (const r of c.rows) upsert(r, false);
      if (c.last) upsert(c.last);
      tongCuoi = { session: c.session ?? null, today: c.today ?? null, day_cap: c.day_cap ?? null,
        hour_rate: c.hour_rate ?? null, credit_to_vnd: heSo };
      veTong(c);
      ve();
    },
    // assistant_done: có lượt mà chưa có tiền thì thêm dòng "Đang cập nhật" (không điền 0, không dùng lượt trước).
    xongLuot(turn) {
      if (typeof turn !== 'number' || tim(turn)) return;
      dongs.unshift({ turn, last: null, phien, session: sessionId, heSo });
      dongs.sort((a, b) => (b.phien - a.phien) || (b.turn - a.turn));
      catDong(dongs);
      ve();
    },
    phienMoi() { phien++; ve(); },
    datSession(id) { sessionId = typeof id === 'string' ? id : null; },
    taiCsv() {
      try {
        const url = URL.createObjectURL(new Blob([taoCsv(dongs, heSo)], { type: 'text/csv;charset=utf-8' }));
        const ten = `chi-phi-tung-luot-${new Date().toISOString().replace(/[:.]/g, '-')}.csv`;
        Object.assign(document.createElement('a'), { href: url, download: ten }).click();
        setTimeout(() => URL.revokeObjectURL(url), 5000);
        $('bt-thong-bao').textContent = 'Đã tải bảng chi phí.';
      } catch {
        $('bt-thong-bao').textContent = 'Chưa tải được bảng chi phí. Thử lại.';
      }
    },
    soDo: () => ({ soDong: dongs.length, heSo, ...dem, dongs: dongs.map((d) => ({ turn: d.turn, phien: d.phien, trangThai: nhanTrangThai(d.last), tong: d.last?.total_vnd ?? null })) }),
    // Ảnh chụp tiền cho QA (T5.20): số gốc của máy chủ, không tự cộng; không có nội dung hỏi/đáp.
    anhChup: () => ({ session_id: sessionId, phien, credit_to_vnd: heSo, tong: tongCuoi,
      dongs: dongs.map((d) => ({ session_id: d.session ?? null, phien: d.phien, turn: d.turn, credit_to_vnd: d.heSo ?? null, trang_thai: nhanTrangThai(d.last),
        last: d.last ? { ...d.last } : null })) }),
    csv: () => taoCsv(dongs, heSo),
  };
}
