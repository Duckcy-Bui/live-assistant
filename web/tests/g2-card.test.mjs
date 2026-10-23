// T5.83: đánh dấu thẻ G2 phía trang (web/g2-card.js). Không mạng, không DOM.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import {
  MA_THE, LUOT_PHU, KHOA_NHAN, batTheG2, maLanChay, cacLuaChon, docLuaChon, chuanNhan, taoTheG2, nhanCua,
  chuCauTiep, chuTrangThai, CHU_CHEP, CHU_MA_BUOI_SAI, chanXacNhan, CHU_CHAN_NGUON, CHU_NGUON_KHONG_RO, CHU_DA_DANH_DAU,
} from '../g2-card.js';

const CSV = fileURLToPath(new URL('../../tests/fixtures/g2/owner-turns.csv', import.meta.url));
const tham = (q) => new URLSearchParams(q);
const SID = 's_abc';

function boNhoGia() {
  const m = new Map();
  return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), m };
}

function taoThu({ ketNoi = true, runId = 'g2-bu-20261023', luuTru = boNhoGia() } = {}) {
  const gui = [];
  let so = 0;
  const the = taoTheG2({ gui: (m) => { gui.push(m); return ketNoi; }, coKetNoi: () => ketNoi, runId, luuTru,
    taoMa: () => `cm-${++so}` });
  return { the, gui, luuTru };
}

const nhan = (o = {}) => ({ run_id: 'g2-bu-20261023', kind: 'card', card_id: 'R1-A', auxiliary_id: null,
  card_attempt_id: 'R1-A-1', marker_id: 'm_1', ...o });

test('30 thẻ khớp owner-turns.csv; 5 lượt phụ đúng id và tên ui-copy 25', () => {
  const ids = readFileSync(CSV, 'utf8').trim().split('\n').slice(1).map((l) => l.split(',')[0]);
  assert.deepEqual([...MA_THE], ids);
  assert.equal(MA_THE.length, 30);
  assert.deepEqual(LUOT_PHU, [['cursor_y', 'Con trỏ sang Y (sau R1-C)'], ['cursor_x_return', 'Con trỏ về lại X (sau R1-C)'],
    ['think_ky', 'Nghĩ kỹ'], ['think_ki', 'Nghĩ kĩ'], ['cancel', 'Thử Hủy câu trả lời']]);
  assert.deepEqual([...KHOA_NHAN], ['run_id', 'kind', 'card_id', 'auxiliary_id', 'card_attempt_id', 'marker_id']);
  const ds = cacLuaChon();
  assert.equal(ds.length, 35);
  assert.deepEqual([...new Set(ds.map((o) => o.nhom))], ['30 thẻ chính', 'Lượt phụ']);
  for (const o of ds) assert.equal(docLuaChon(o.value).value, o.value);
  for (const sai of ['card:R4-A', 'aux:nghi', 'R1-A', '', null]) assert.equal(docLuaChon(sai), null);
  assert.equal(nhanCua(docLuaChon('card:R2-H')), 'thẻ R2-H');
  assert.equal(nhanCua(docLuaChon('aux:think_ki')), 'lượt phụ Nghĩ kĩ');
});

test('chỉ bật khi ?do_g2=1; mã buổi mặc định theo ngày, ?run_id= sai dạng thì null', () => {
  assert.equal(batTheG2(tham('do_g2=1')), true);
  for (const q of ['', 'do_g2=0', 'do_g2=true', 'do_g2=']) assert.equal(batTheG2(tham(q)), false, q);
  assert.equal(maLanChay(tham(''), new Date(2026, 9, 3)), 'g2-bu-20261003');
  assert.equal(maLanChay(tham('run_id=g2-retake-20261023-151617')), 'g2-retake-20261023-151617');
  for (const r of ['', 'có dấu', 'a b', 'x'.repeat(65), 'a/b']) assert.equal(maLanChay(tham(`run_id=${encodeURIComponent(r)}`)), null, r);
});

test('Xác nhận thẻ gửi card_mark đủ trường; lần đếm theo mã buổi và còn sau khi tải lại trang', () => {
  const { the, gui, luuTru } = taoThu();
  assert.equal(the.xacNhan('card:R1-A'), 'cm-1');
  assert.deepEqual(gui[0], { type: 'card_mark', request_id: 'cm-1', action: 'mark', kind: 'card', run_id: 'g2-bu-20261023',
    card_id: 'R1-A', auxiliary_id: null, card_attempt_id: 'R1-A-1' });
  assert.equal(the.dangCho, true);
  assert.equal(the.xacNhan('card:R1-B'), null);                      // đang chờ ACK: không gửi thêm
  assert.equal(the.boNhan(), null);
  the.nhanKetQua({ request_id: 'cm-1', ok: true, marker_id: 'm_1', code: null });
  the.xacNhan('aux:think_ky');
  assert.deepEqual(gui[1], { type: 'card_mark', request_id: 'cm-2', action: 'mark', kind: 'auxiliary', run_id: 'g2-bu-20261023',
    card_id: null, auxiliary_id: 'think_ky', card_attempt_id: 'think_ky-1' });
  the.nhanKetQua({ request_id: 'cm-2', ok: true, marker_id: 'm_2', code: null });
  // tải lại trang: đối tượng mới, cùng localStorage → R1-A lần 2, không trùng card_attempt_id
  const lai = taoThu({ luuTru });
  lai.the.xacNhan('card:R1-A');
  assert.equal(lai.gui[0].card_attempt_id, 'R1-A-2');
  const buoiKhac = taoThu({ luuTru, runId: 'g2-bu-khac' });
  buoiKhac.the.xacNhan('card:R1-A');
  assert.equal(buoiKhac.gui[0].card_attempt_id, 'R1-A-1');
  // localStorage hỏng/không có: vẫn đếm trong trang
  const hong = taoThu({ luuTru: { getItem: () => { throw new Error('x'); }, setItem: () => { throw new Error('x'); } } });
  hong.the.xacNhan('card:R1-A');
  hong.the.nhanKetQua({ request_id: 'cm-1', ok: true, marker_id: 'm', code: null });
  hong.the.xacNhan('card:R1-A');
  assert.equal(hong.gui[1].card_attempt_id, 'R1-A-2');
});

test('đủ 5 lượt phụ: card_mark, câu chờ, ACK không lộ tên, card_turn, bản chép; lần đếm riêng từng lượt phụ', () => {
  const { the, gui } = taoThu();
  let so = 0;
  for (const [id, ten] of LUOT_PHU) {
    // hai lần cho mỗi lượt phụ: lần đếm tăng riêng theo id, không lẫn với thẻ hay lượt phụ khác
    for (const lan of [1, 2]) {
      const turn = ++so;
      const rid = the.xacNhan(`aux:${id}`);
      assert.deepEqual(gui.at(-1), { type: 'card_mark', request_id: rid, action: 'mark', kind: 'auxiliary', run_id: 'g2-bu-20261023',
        card_id: null, auxiliary_id: id, card_attempt_id: `${id}-${lan}` }, `${id} lần ${lan}`);
      assert.equal(chuTrangThai(the, `aux:${id}`, true), `Đang xác nhận lượt phụ ${ten}… Chưa hỏi câu tiếp.`);
      the.nhanKetQua({ request_id: rid, ok: true, marker_id: `m_${turn}`, code: null });
      assert.equal(chuCauTiep(the), CHU_DA_DANH_DAU);
      assert.equal(chuTrangThai(the, '', true), `${CHU_DA_DANH_DAU} (lần ${lan}). Bây giờ hãy hỏi.`);
      const acc = nhan({ kind: 'auxiliary', card_id: null, auxiliary_id: id, card_attempt_id: `${id}-${lan}`, marker_id: `m_${turn}` });
      assert.equal(the.nhanLuot(SID, { turn, acceptance: acc }), true, id);
      assert.equal(the.arm, null);
      assert.doesNotMatch(chuTrangThai(the, '', true), new RegExp(ten.replace(/[()]/g, '\\$&')));   // không lộ tên sau ACK
      the.ghiUser(SID, turn, `hỏi ${id}`);
      the.ghiTroLy(SID, turn, `đáp ${id}`);
    }
  }
  const msg = the.banChep().messages;
  assert.equal(msg.length, LUOT_PHU.length * 2 * 2);
  for (const m of msg) {
    assert.equal(m.acceptance.kind, 'auxiliary');
    assert.equal(m.acceptance.card_id, null);
    assert.equal(m.text.split(' ')[1], m.acceptance.auxiliary_id);       // nhãn đúng lượt của nó
  }
  // thẻ chính vẫn đếm từ 1 sau các lượt phụ
  the.xacNhan('card:R1-C');
  assert.equal(gui.at(-1).card_attempt_id, 'R1-C-1');
});

test('chưa kết nối hoặc mã buổi sai: không gửi; câu báo đúng ui-copy 25', () => {
  const { the, gui } = taoThu({ ketNoi: false });
  assert.equal(the.xacNhan('card:R1-A'), null);
  assert.equal(gui.length, 0);
  assert.equal(chuTrangThai(the, 'card:R1-A', false), 'Chưa kết nối máy chủ nên chưa xác nhận được thẻ.');
  const sai = taoThu({ runId: null });
  assert.equal(sai.the.xacNhan('card:R1-A'), null);
  assert.equal(sai.gui.length, 0);
  assert.equal(chuTrangThai(sai.the, 'card:R1-A', true), CHU_MA_BUOI_SAI);
});

test('chỉ ACK đúng request_id, ok=true và có marker_id mới thành đã xác nhận', () => {
  const { the } = taoThu();
  the.xacNhan('card:R1-A');
  assert.equal(chuTrangThai(the, 'card:R1-A', true), 'Đang xác nhận thẻ R1-A… Chưa hỏi câu tiếp.');
  assert.equal(chuCauTiep(the), 'Đang chờ xác nhận');
  assert.equal(the.nhanKetQua({ request_id: 'cm-cu', ok: true, marker_id: 'm_x', code: null }), false);   // ACK khác request
  assert.equal(the.arm, null);
  assert.equal(the.nhanKetQua({ request_id: 'cm-1', ok: true, marker_id: 'm_1', code: null }), true);
  assert.equal(chuCauTiep(the), 'Đã đánh dấu câu tiếp');
  assert.equal(chuTrangThai(the, '', true), 'Đã đánh dấu câu tiếp (lần 1). Bây giờ hãy hỏi.');   // ô chọn đã về trống
  assert.equal(chuTrangThai(the, 'card:R1-A', true), 'Đã đánh dấu câu tiếp (lần 1). Bây giờ hãy hỏi.');
  assert.equal(chuTrangThai(the, 'card:R1-B', true), 'Đang chờ hỏi câu đã đánh dấu. Bấm “Xác nhận thẻ” để chuyển sang thẻ R1-B.');
  assert.equal(the.arm.marker_id, 'm_1');
  // ok mà thiếu marker_id: lỗi, không coi là đã đặt nhãn
  const { the: t2 } = taoThu();
  t2.xacNhan('card:R1-A');
  t2.nhanKetQua({ request_id: 'cm-1', ok: true, marker_id: null, code: null });
  assert.equal(t2.arm, null);
  assert.equal(chuTrangThai(t2, 'card:R1-A', true), 'Chưa xác nhận được thẻ R1-A. Dữ liệu đánh dấu chưa hợp lệ. Chưa hỏi câu tiếp; nhờ QA kiểm tra.');
});

test('ACK lỗi: câu gợi ý theo mã, không bảo tải lại trang', () => {
  const ca = {
    session_stopped: 'Chưa xác nhận được thẻ R1-A. Phiên đã dừng. Bấm “Bắt đầu” rồi xác nhận lại.',
    duplicate_request: 'Chưa xác nhận được thẻ R1-A. Yêu cầu này bị trùng. Xác nhận lại với một lần mới trước khi hỏi.',
    unknown_card: 'Chưa xác nhận được thẻ R1-A. Dữ liệu đánh dấu chưa hợp lệ. Chưa hỏi câu tiếp; nhờ QA kiểm tra.',
  };
  for (const [code, chu] of Object.entries(ca)) {
    const { the } = taoThu();
    the.xacNhan('card:R1-A');
    the.nhanKetQua({ request_id: 'cm-1', ok: false, marker_id: null, code });
    assert.equal(the.arm, null);
    assert.equal(chuTrangThai(the, 'card:R1-A', true), chu);
    assert.doesNotMatch(chu, /[Tt]ải lại/);
  }
});

test('Bỏ nhãn cần ACK ok với marker_id null; hết giờ chờ ACK thì báo chưa chắc, ACK muộn vẫn nhận', () => {
  const { the, gui } = taoThu();
  the.xacNhan('card:R1-A');
  the.nhanKetQua({ request_id: 'cm-1', ok: true, marker_id: 'm_1', code: null });
  assert.equal(the.boNhan(), 'cm-2');
  assert.deepEqual(gui[1], { type: 'card_mark', request_id: 'cm-2', action: 'clear' });
  assert.equal(chuTrangThai(the, 'card:R1-A', true), 'Đang bỏ nhãn… Chưa hỏi câu tiếp.');
  the.nhanKetQua({ request_id: 'cm-2', ok: true, marker_id: null, code: null });
  assert.equal(the.arm, null);
  assert.equal(chuCauTiep(the), 'Chưa đánh dấu');
  assert.equal(chuTrangThai(the, 'card:R1-A', true), 'Đã bỏ nhãn. Câu hỏi tiếp theo sẽ không có nhãn.');
  // hết giờ chờ ACK đặt nhãn
  const rid = the.xacNhan('card:R1-B');
  assert.equal(the.hetHanCho('khac'), false);
  assert.equal(the.hetHanCho(rid), true);
  assert.equal(the.dangCho, false);                                     // mở lại nút
  assert.equal(chuTrangThai(the, 'card:R1-B', true), 'Chưa nhận được xác nhận, chưa chắc nhãn đã được đặt. Chưa hỏi câu tiếp.');
  assert.equal(the.nhanKetQua({ request_id: rid, ok: true, marker_id: 'm_3', code: null }), true);   // ACK muộn
  assert.equal(chuCauTiep(the), 'Đã đánh dấu câu tiếp');
  const ridBo = the.boNhan();
  the.hetHanCho(ridBo);
  assert.equal(chuTrangThai(the, 'card:R1-B', true), 'Chưa nhận được xác nhận đã bỏ nhãn. Chưa hỏi câu tiếp.');
  the.nhanKetQua({ request_id: ridBo, ok: false, marker_id: null, code: 'session_stopped' });
  assert.equal(chuTrangThai(the, 'card:R1-B', true), 'Chưa bỏ được nhãn. Chưa hỏi câu tiếp.');
  assert.equal(the.arm.marker_id, 'm_3');                               // bỏ nhãn lỗi: nhãn vẫn chờ
});

test('card_turn: nhãn dùng một lần, gắn đúng lượt; lượt mang nhãn bị bỏ thì nhắc xác nhận lần mới', () => {
  const { the } = taoThu();
  the.xacNhan('card:R1-A');
  the.nhanKetQua({ request_id: 'cm-1', ok: true, marker_id: 'm_1', code: null });
  assert.equal(the.nhanLuot(SID, { turn: 4, acceptance: { ...nhan(), card_id: 'R9-Z' } }), false);   // sai dạng: bỏ qua
  assert.equal(the.nhanLuot(SID, { turn: 4, acceptance: nhan() }), true);
  assert.equal(the.arm, null);
  assert.equal(chuCauTiep(the), 'Chưa đánh dấu');
  assert.equal(chuTrangThai(the, 'card:R1-A', true), 'Đã gắn nhãn (lần 1) cho lượt 4. Xác nhận thẻ hoặc lượt phụ trước câu tiếp.');
  assert.equal(the.boUser(SID, 4), true);
  assert.equal(chuTrangThai(the, 'card:R1-A', true),
    'Lượt 4 có nhãn đã bị bỏ. Chọn lại đúng thẻ vừa hỏi và bấm “Xác nhận thẻ” để xác nhận lần mới rồi hỏi lại.');
  assert.doesNotMatch(chuTrangThai(the, 'card:R1-A', true), /nghe rõ/);    // không đoán lý do
  assert.equal(the.boUser(SID, 5), false);                                   // lượt không có bản ghi
  assert.equal(the.arm, null);                                               // không tự khôi phục nhãn
});

test('nguồn chia sẻ: chỉ chặn cả màn hình; không rõ thì cho bấm và cảnh báo (lead 16:30)', () => {
  assert.equal(CHU_CHAN_NGUON, 'Không thể xác nhận thẻ G2 khi đang chia sẻ cả màn hình. Chọn lại cửa sổ viewer rồi xác nhận.');
  assert.equal(CHU_NGUON_KHONG_RO, 'Không xác định được kiểu nguồn; chỉ chia sẻ cửa sổ viewer.');
  assert.deepEqual(chanXacNhan({ dangChiaSe: true, loai: 'monitor' }), { chan: true, chu: CHU_CHAN_NGUON });
  for (const loai of [null, undefined]) {
    assert.deepEqual(chanXacNhan({ dangChiaSe: true, loai }), { chan: false, chu: CHU_NGUON_KHONG_RO }, String(loai));
  }
  for (const loai of ['window', 'browser']) assert.equal(chanXacNhan({ dangChiaSe: true, loai }), null, loai);
  assert.equal(chanXacNhan({ dangChiaSe: false, loai: 'monitor' }), null);          // không chia sẻ: không có ảnh
  assert.equal(chanXacNhan({ dangChiaSe: true, loai: null, nguonGia: true }), null); // nguồn thử của trang
});

test('sau khi xác nhận thành công, mọi câu trong khung không có mã thẻ hay tên lượt phụ', () => {
  const ma = new RegExp([...MA_THE, ...LUOT_PHU.map(([, ten]) => ten)].map((x) => x.replace(/[()]/g, '\\$&')).join('|'));
  for (const value of ['card:R2-H', 'aux:think_ky']) {
    const { the } = taoThu();
    the.xacNhan(value);                                                    // lúc chờ ACK ô chọn vẫn hiện thẻ vừa bấm
    the.nhanKetQua({ request_id: 'cm-1', ok: true, marker_id: 'm_1', code: null });
    assert.equal(chuCauTiep(the), CHU_DA_DANH_DAU);
    for (const chon of ['', value]) assert.doesNotMatch(chuTrangThai(the, chon, true), ma, chon);
    const acc = { ...nhan({ marker_id: 'm_1' }), ...(value.startsWith('aux:')
      ? { kind: 'auxiliary', card_id: null, auxiliary_id: 'think_ky', card_attempt_id: 'think_ky-1' } : { card_id: 'R2-H', card_attempt_id: 'R2-H-1' }) };
    assert.equal(the.nhanLuot(SID, { turn: 2, acceptance: acc }), true);
    assert.doesNotMatch(chuTrangThai(the, '', true), ma);                                     // đã gắn cho lượt
    assert.equal(the.boUser(SID, 2), true);
    assert.doesNotMatch(chuTrangThai(the, '', true), ma);                                     // lượt bị bỏ
  }
});

test('la-po P2: đổi A→B rồi mất ACK hoặc ACK lỗi thì lời chưa chắc/lỗi được ưu tiên; nhãn A giữ nguyên', () => {
  const doiSangB = () => {
    const t = taoThu();
    t.the.xacNhan('card:R1-A');
    t.the.nhanKetQua({ request_id: 'cm-1', ok: true, marker_id: 'm_1', code: null });
    const rid = t.the.xacNhan('card:R1-B');
    assert.equal(chuCauTiep(t.the), 'Đang chờ xác nhận');
    assert.equal(chuTrangThai(t.the, 'card:R1-B', true), 'Đang xác nhận thẻ R1-B… Chưa hỏi câu tiếp.');
    return { ...t, rid };
  };
  // hết giờ chờ ACK
  const a = doiSangB();
  a.the.hetHanCho(a.rid);
  assert.equal(chuCauTiep(a.the), 'Chưa rõ nhãn câu tiếp');
  for (const chon of ['card:R1-B', 'card:R1-A', '']) {
    assert.equal(chuTrangThai(a.the, chon, true), 'Chưa nhận được xác nhận, chưa chắc nhãn đã được đặt. Chưa hỏi câu tiếp.', chon);
  }
  assert.equal(a.the.arm.marker_id, 'm_1');                              // không tự bỏ/sửa nhãn cũ để đổi chữ
  a.the.nhanKetQua({ request_id: a.rid, ok: true, marker_id: 'm_2', code: null });   // ACK đúng đến muộn
  assert.equal(chuCauTiep(a.the), CHU_DA_DANH_DAU);
  assert.equal(a.the.arm.marker_id, 'm_2');
  // ACK lỗi
  const b = doiSangB();
  b.the.nhanKetQua({ request_id: b.rid, ok: false, marker_id: null, code: 'duplicate_request' });
  assert.equal(chuTrangThai(b.the, 'card:R1-B', true),
    'Chưa xác nhận được thẻ R1-B. Yêu cầu này bị trùng. Xác nhận lại với một lần mới trước khi hỏi.');
  assert.equal(b.the.arm.marker_id, 'm_1');
  // bỏ nhãn mất ACK khi ô chọn khác
  const c = doiSangB();
  c.the.nhanKetQua({ request_id: c.rid, ok: true, marker_id: 'm_2', code: null });
  c.the.hetHanCho(c.the.boNhan());
  assert.equal(chuCauTiep(c.the), 'Chưa rõ nhãn câu tiếp');
  assert.equal(chuTrangThai(c.the, 'card:R1-C', true), 'Chưa nhận được xác nhận đã bỏ nhãn. Chưa hỏi câu tiếp.');
  // card_turn sau đó vẫn gắn đúng marker
  assert.equal(c.the.nhanLuot(SID, { turn: 3, acceptance: nhan({ card_id: 'R1-B', card_attempt_id: 'R1-B-1', marker_id: 'm_2' }) }), true);
  assert.equal(c.the.arm, null);
  assert.equal(chuCauTiep(c.the), 'Chưa đánh dấu');
});

test('bỏ arm khi mất kết nối, kết nối lại, phiên mới, phiên dừng; không có nhãn thì không báo', () => {
  const ca = {
    mat_ket_noi: 'Đã bỏ xác nhận vì mất kết nối. Kết nối lại rồi chọn thẻ và xác nhận lại trước khi hỏi.',
    ket_noi_lai: 'Đã bỏ xác nhận vì kết nối lại. Chọn thẻ và xác nhận lại trước khi hỏi.',
    phien_moi: 'Phiên mới bắt đầu. Chọn thẻ và xác nhận lại trước khi hỏi.',
    phien_dung: 'Phiên đã dừng. Bấm “Bắt đầu”, rồi chọn thẻ và xác nhận lại trước khi hỏi.',
  };
  for (const [lyDo, chu] of Object.entries(ca)) {
    const { the } = taoThu();
    assert.equal(the.boArm(lyDo), false);
    assert.equal(chuTrangThai(the, 'card:R1-A', true),
      'Câu hỏi lúc này sẽ không có nhãn. Chọn thẻ hoặc lượt phụ rồi bấm “Xác nhận thẻ” trước khi hỏi.');
    the.xacNhan('card:R1-A');
    assert.equal(the.boArm(lyDo), true);                                    // đang chờ ACK cũng bỏ
    assert.equal(the.dangCho, false);
    the.xacNhan('card:R1-A');
    the.nhanKetQua({ request_id: 'cm-2', ok: true, marker_id: 'm', code: null });
    assert.equal(the.boArm(lyDo), true);
    assert.equal(the.arm, null);
    assert.equal(chuTrangThai(the, 'card:R1-A', true), chu);
  }
});

test('bản chép: schema 1, 5 trường, cùng dict acceptance cho user và assistant, UNMARKED null', () => {
  const { the } = taoThu();
  the.ghiUser(SID, 1, 'câu không nhãn');
  the.ghiTroLy(SID, 1, 'đáp một');
  the.nhanLuot(SID, { turn: 2, acceptance: nhan() });
  the.ghiUser(SID, 2, 'Lỗi này nói gì?');
  the.ghiTroLy(SID, 2, 'Python chưa có fastapi.');
  the.nhanLuot(SID, { turn: 3, acceptance: nhan({ kind: 'auxiliary', card_id: null, auxiliary_id: 'cancel', card_attempt_id: 'cancel-1', marker_id: 'm_3' }) });
  the.ghiUser(SID, 3, 'hỏi rồi hủy');                    // chưa có assistant_done: chỉ dòng user
  the.ghiTroLy(SID, 3, undefined);
  the.ghiUser('s_moi', 1, 'phiên mới');                  // phiên sau, lượt đếm lại từ 1
  the.napLichSu(SID, [{ turn: 0, role: 'user', text: 'x' }, { turn: 2, role: 'bot', text: 'x' }]);   // mục sai: bỏ
  const b = the.banChep();
  assert.equal(b.schema_version, 1);
  assert.deepEqual(b.messages.map((m) => [m.session_id, m.turn, m.role]),
    [[SID, 1, 'user'], [SID, 1, 'assistant'], [SID, 2, 'user'], [SID, 2, 'assistant'], [SID, 3, 'user'], ['s_moi', 1, 'user']]);
  for (const m of b.messages) assert.deepEqual(Object.keys(m), ['session_id', 'turn', 'role', 'text', 'acceptance']);
  assert.equal(b.messages[0].acceptance, null);
  assert.deepEqual(b.messages[2].acceptance, nhan());
  assert.deepEqual(b.messages[2].acceptance, b.messages[3].acceptance);
  assert.notEqual(b.messages[2].acceptance, b.messages[3].acceptance);      // bản sao riêng
  assert.deepEqual(Object.keys(b.messages[2].acceptance), [...KHOA_NHAN]);
  assert.equal(b.messages[4].acceptance.auxiliary_id, 'cancel');
  assert.equal(b.messages[3].text, 'Python chưa có fastapi.');
  assert.doesNotThrow(() => JSON.parse(JSON.stringify(b)));
  // lượt user bị bỏ: không còn dòng user
  the.boUser(SID, 2);
  assert.deepEqual(the.banChep().messages.filter((m) => m.turn === 2 && m.session_id === SID).map((m) => m.role), ['assistant']);
});

test('bản chép khi có lượt Hủy và lượt nói chen: đúng lượt, đúng nhãn, chữ assistant là phần đã nghe', () => {
  // Gọi theo đúng thứ tự app.js nhận tin (websocket.md mục 4: ghép theo turn, không theo thứ tự đến).
  const { the } = taoThu();
  const huy = nhan({ kind: 'auxiliary', card_id: null, auxiliary_id: 'cancel', card_attempt_id: 'cancel-1', marker_id: 'm_h' });
  const accA = nhan({ card_id: 'R1-A', card_attempt_id: 'R1-A-1', marker_id: 'm_a' });
  const accB = nhan({ card_id: 'R1-B', card_attempt_id: 'R1-B-1', marker_id: 'm_b' });
  // Lượt 3: lượt phụ "Thử Hủy câu trả lời". Hủy trước khi nghe được gì: assistant_done interrupted, text ''.
  the.nhanLuot(SID, { turn: 3, acceptance: huy });
  the.ghiUser(SID, 3, 'Nút lưu');                       // final sớm, rồi bản final sửa sau
  the.ghiUser(SID, 3, 'Nút lưu ở đâu?');
  the.ghiTroLy(SID, 3, '');
  // Lượt 4 (thẻ R1-A) bị nói chen: user_text và card_turn của lượt 5 đến TRƯỚC assistant_done của lượt 4.
  the.nhanLuot(SID, { turn: 4, acceptance: accA });
  the.ghiUser(SID, 4, 'Lỗi này nói gì?');
  the.nhanLuot(SID, { turn: 5, acceptance: accB });     // nói chen: nhãn R1-B vào lượt mới
  the.ghiUser(SID, 5, 'Khoan, còn dòng thứ hai?');
  the.ghiTroLy(SID, 4, 'Python chưa có');               // phần đã nghe trước khi bị ngắt
  the.ghiTroLy(SID, 5, 'Dòng thứ hai là đường dẫn.');
  // Lượt 6: không xác nhận lại, nói chen vào lượt 5 đã xong → UNMARKED.
  the.ghiUser(SID, 6, 'Cảm ơn');
  the.ghiTroLy(SID, 6, 'Không có gì.');

  const b = the.banChep();
  assert.deepEqual(b.messages.map((m) => [m.turn, m.role, m.text, m.acceptance?.marker_id ?? null]), [
    [3, 'user', 'Nút lưu ở đâu?', 'm_h'], [3, 'assistant', '', 'm_h'],
    [4, 'user', 'Lỗi này nói gì?', 'm_a'], [4, 'assistant', 'Python chưa có', 'm_a'],
    [5, 'user', 'Khoan, còn dòng thứ hai?', 'm_b'], [5, 'assistant', 'Dòng thứ hai là đường dẫn.', 'm_b'],
    [6, 'user', 'Cảm ơn', null], [6, 'assistant', 'Không có gì.', null],
  ]);
  assert.equal(b.messages[1].acceptance.auxiliary_id, 'cancel');
  assert.equal(JSON.stringify(JSON.parse(JSON.stringify(b))), JSON.stringify(b));   // chép JSON giữ nguyên

  // Nối lại: history mang lại cùng các lượt (có cờ interrupted) → không nhân đôi mục, nhãn giữ theo máy chủ.
  the.napLichSu(SID, [
    { turn: 4, role: 'user', text: 'Lỗi này nói gì?', acceptance: accA },
    { turn: 4, role: 'assistant', text: 'Python chưa có', interrupted: true, acceptance: accA },
    { turn: 5, role: 'user', text: 'Khoan, còn dòng thứ hai?', acceptance: accB },
  ]);
  assert.deepEqual(the.banChep(), b);

  // Lượt nói chen bị bỏ (tiếng ồn, user_text dropped) trước khi có trả lời: không còn mục nào của lượt đó,
  // các lượt khác không đổi, nhãn không dời sang lượt khác.
  const { the: t2 } = taoThu();
  t2.nhanLuot(SID, { turn: 4, acceptance: accA });
  t2.ghiUser(SID, 4, 'Lỗi này nói gì?');
  t2.nhanLuot(SID, { turn: 5, acceptance: accB });
  t2.ghiUser(SID, 5, 'ừm');
  t2.ghiTroLy(SID, 4, 'Python chưa có');
  assert.equal(t2.boUser(SID, 5), true);
  assert.deepEqual(t2.banChep().messages.map((m) => [m.turn, m.role, m.acceptance?.marker_id ?? null]),
    [[4, 'user', 'm_a'], [4, 'assistant', 'm_a']]);
});

test('history lúc nối lại nạp chữ và nhãn máy chủ đã chụp', () => {
  const { the } = taoThu();
  the.napLichSu(SID, [
    { turn: 7, role: 'user', text: 'a', acceptance: nhan({ marker_id: 'm_7' }) },
    { turn: 7, role: 'assistant', text: 'b', interrupted: true, acceptance: nhan({ marker_id: 'm_7' }) },
    { turn: 8, role: 'user', text: 'c', acceptance: null },
    { turn: 9, role: 'user', text: 'd', acceptance: { marker_id: 'thiếu khoá' } },
  ]);
  const ms = the.banChep().messages;
  assert.deepEqual(ms.map((m) => m.acceptance?.marker_id ?? null), ['m_7', 'm_7', null, null]);
  assert.equal(ms[1].text, 'b');                                             // không thêm "(bị ngắt)"
});

test('chuanNhan giữ đúng 6 khoá, loại nhãn sai dạng', () => {
  assert.deepEqual(chuanNhan({ ...nhan(), them: 1 }), nhan());
  for (const sai of [null, 'x', {}, nhan({ kind: 'phu' }), nhan({ auxiliary_id: 'cancel' }), nhan({ marker_id: '' }),
    nhan({ kind: 'auxiliary', card_id: null, auxiliary_id: 'nghi' }), nhan({ run_id: 'có dấu' })]) {
    assert.equal(chuanNhan(sai), null, JSON.stringify(sai));
  }
});

test('câu chép đúng ui-copy 25: {n} là số mục messages', () => {
  assert.equal(CHU_CHEP.daChep(4), 'Đã chép 4 mục hội thoại (JSON). Dán vào tệp QA đã tạo sẵn; chỉ lưu trong máy.');
  assert.equal(CHU_CHEP.rong, 'Chưa có lượt nào để chép.');
  assert.equal(CHU_CHEP.thuCong, 'Chưa chép tự động được. Bấm Ctrl+C để chép phần đã chọn, rồi dán vào tệp QA đã tạo sẵn.');
  assert.equal(CHU_CHEP.loi, 'Chưa chuẩn bị được hội thoại để chép. Giữ trang mở và nhờ QA hỗ trợ.');
});
