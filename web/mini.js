// T5.94 cửa sổ "Thu gọn nổi" (L-53 artboard 4, ui-copy mục 26). Chỉ hiển thị trạng thái trang chính phát qua
// mini-bridge.js và gửi lệnh; không mở WebSocket, không tạo phiên. Mất trang chính thì báo và khoá nút.
import { taoDich, tieuDe, catCau, chuTien, chuHoSo, sacThai, CHU } from './mini-bridge.js';

// Mô tả màn hình (thuần, test bằng node): chữ và trạng thái nút từ {st, mat, cho}. cho: lệnh đang chờ ack, nút của
// lệnh đó khoá tới khi có ack để bấm hai lần không gửi hai lệnh.
export function moTa({ st, mat, cho = [] }) {
  if (mat || !st) {
    return { tieuDe: CHU.matCuaSoChinh, sacThai: 'canh-bao', cau: '', biNgat: false, hoSo: '', tien: '',
      nghe: { chu: 'Tạm dừng nghe', tat: true }, nhin: { chu: 'Tạm dừng nhìn', tat: true },
      huy: { tat: true }, moRong: { tat: true } };
  }
  const chay = st.phien === 'dang_chay' && st.ket_noi !== false;
  const tamNghe = st.nghe === 'tam_dung';
  const doi = new Set(cho);
  const m = {
    tieuDe: tieuDe(st),
    sacThai: sacThai(st),
    // nhãn "(bị ngắt)" vẽ ở #mn-bi-ngat, ngoài vùng clamp hai dòng của #mn-cau
    cau: catCau(st.cau ? { text: st.cau.text } : null),
    biNgat: st.cau?.interrupted === true,
    hoSo: chuHoSo(st),
    tien: chuTien(st.tien),
    nghe: { chu: tamNghe ? 'Tiếp tục nghe' : 'Tạm dừng nghe', tat: !chay },
    nhin: { chu: st.nhin === 'paused' ? 'Tiếp tục nhìn' : 'Tạm dừng nhìn', tat: !chay || st.nhin === 'off' },
    huy: { tat: !chay || !['noi', 'noi_chen', 'chuan_bi'].includes(st.luot) },
    moRong: { tat: false },
  };
  if (doi.has('listen_toggle')) m.nghe.tat = true;
  if (doi.has('vision_toggle')) m.nhin.tat = true;
  if (doi.has('interrupt')) m.huy.tat = true;
  if (doi.has('expand')) m.moRong.tat = true;
  return m;
}

function gan(doc, loc) {
  const sid = new URLSearchParams(loc.search).get('sid') ?? '';
  const $ = (id) => doc.getElementById(id);
  const ve = (trang) => {
    const m = moTa(trang);
    $('mn-tieu-de').textContent = m.tieuDe;
    doc.body.dataset.sacThai = m.sacThai;
    $('mn-cau').textContent = m.cau;
    $('mn-bi-ngat').hidden = !m.biNgat;
    $('mn-ho-so').textContent = m.hoSo;
    $('mn-tien').textContent = m.tien;
    $('mn-nghe').textContent = m.nghe.chu;
    $('mn-nghe').disabled = m.nghe.tat;
    $('mn-nhin').textContent = m.nhin.chu;
    $('mn-nhin').disabled = m.nhin.tat;
    $('mn-huy').disabled = m.huy.tat;
    $('mn-mo-rong').disabled = m.moRong.tat;
    doc.title = `${m.tieuDe} · Live Assistant`;
  };
  const dich = taoDich({ sid, ve });
  $('mn-nghe').onclick = () => dich.gui('listen_toggle');
  $('mn-nhin').onclick = () => dich.gui('vision_toggle');
  $('mn-huy').onclick = () => dich.gui('interrupt');
  // Mở rộng: trang chính nhận 'expand' rồi tự đóng cửa sổ nhỏ (nó giữ handle từ moCuaSoNho). Đóng ngay ở đây có thể
  // làm mất tin vừa gửi. Đưa cửa sổ chính lên trước nếu trình duyệt cho phép.
  $('mn-mo-rong').onclick = () => { if (dich.gui('expand')) globalThis.opener?.focus?.(); };
  doc.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !$('mn-huy').disabled) { e.preventDefault(); dich.gui('interrupt'); }
  });
  globalThis.addEventListener?.('pagehide', () => dich.dong());
}

if (typeof document !== 'undefined' && typeof location !== 'undefined') gan(document, location);
