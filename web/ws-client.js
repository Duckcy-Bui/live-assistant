// Kết nối /ws: hello/welcome, ping 5 s, tự đóng khi im 15 s, kết nối lại có backoff (websocket.md mục 4.2, 5).
import { PROTO, NO_RETRY_CODES, decodeTtsOut } from './protocol.js';

const BACKOFF_S = [0.5, 1, 2, 4, 8];
const PING_MS = 5000;
const IM_LANG_MS = 15000;
const NGHEN_KHUNG = 512 * 1024;
const NGHEN_DONG = 2 * 1024 * 1024;
const KHOA_PHIEN = 'la.session_id';

// Đồng bộ đồng hồ kiểu NTP từ một cặp ping/pong (websocket.md mục 4.2). Trả {offset_ms (máy chủ − trang), rtt_ms}.
export function doDongHo(t1, t2, t3, t4) {
  return { offset_ms: ((t2 - t1) + (t3 - t4)) / 2, rtt_ms: Math.max(0, (t4 - t1) - (t3 - t2)) };
}

// Thời gian chờ trước lần thử thứ `lan` (0-based), cộng ngẫu nhiên 0–20%.
export function thoiGianChoS(lan, ngauNhien = Math.random()) {
  const goc = lan < BACKOFF_S.length ? BACKOFF_S[lan] : 10;
  return goc * (1 + 0.2 * ngauNhien);
}

function docPhien() { try { return sessionStorage.getItem(KHOA_PHIEN); } catch { return null; } }
function ghiPhien(id) { try { sessionStorage.setItem(KHOA_PHIEN, id); } catch { /* bỏ qua */ } }

export class KetNoi {
  // trangThaiHello(): {session, controls, sharing}; onJson(msg); onTts(goi); onTrangThai({ketNoi, ma, lyDo})
  constructor({ url, trangThaiHello, onJson, onTts, onTrangThai }) {
    Object.assign(this, { url, trangThaiHello, onJson, onTts, onTrangThai });
    this.ws = null;
    this.sanSang = false;
    this.lanThu = 0;
    this.hen = null;
    this.nhip = null;
    this.lucNhan = 0;
    this.khungCho = null;   // khung mới nhất chờ gửi khi hết nghẽn
    this.boKhung = 0;
    this.dungHan = false;   // bị đóng 4000/4001/4003: chờ người dùng bấm "Kết nối lại"
    this.mauDongHo = [];    // 20 mẫu {offset_ms, rtt_ms} gần nhất
    this.dongHo = null;     // mẫu có rtt nhỏ nhất
    // L-34: nhịp ping/kiểm im lặng chạy trong Worker để tab nền không bị bóp timer.
    this.nhipWorker = typeof Worker !== 'undefined' ? new Worker('tick-worker.js') : null;
    if (this.nhipWorker) this.nhipWorker.onmessage = () => this.#nhip();
    // Có mạng lại / trang hiện lại / máy thức dậy: thử nối ngay, không chờ hết backoff.
    if (typeof window !== 'undefined') {
      window.addEventListener('online', () => this.thuNgay('online'));
      document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') this.thuNgay('hiện lại'); });
    }
  }

  // Đang mất kết nối (không phải bị từ chối hẳn) thì nối lại ngay.
  thuNgay(lyDo) {
    if (this.sanSang || this.dungHan) return;
    if (this.ws && this.ws.readyState === WebSocket.CONNECTING) return;
    clearTimeout(this.hen);
    this.lanThu = 0;
    this.lyDoThuNgay = lyDo;
    this.mo();
  }

  // Quy thời điểm của máy chủ về đồng hồ trang (chưa đo thì coi như cùng đồng hồ).
  sangGioTrang(tMayChu) {
    return tMayChu - (this.dongHo?.offset_ms ?? 0);
  }

  mo() {
    clearTimeout(this.hen);
    this.dungHan = false;
    const ws = new WebSocket(this.url);
    ws.binaryType = 'arraybuffer';
    this.ws = ws;
    this.onTrangThai({ ketNoi: 'dang-noi' });
    ws.onopen = () => {
      this.lucNhan = Date.now();
      const id = docPhien();
      ws.send(JSON.stringify({
        type: 'hello', proto: PROTO, client: 'web/0.2',
        ...(id ? { resume: { session_id: id } } : {}),
        audio_in: { format: 's16le', rate: 16000, frame_ms: 20 },
        ...this.trangThaiHello(),
      }));
    };
    ws.onmessage = (e) => {
      this.lucNhan = Date.now();
      if (typeof e.data === 'string') {
        let m;
        try { m = JSON.parse(e.data); } catch { return; }
        if (m.type === 'welcome') {
          this.sanSang = true;
          this.lanThu = 0;
          ghiPhien(m.session_id);
          this.onTrangThai({ ketNoi: 'da-noi', resumed: m.resumed });
          this.#batNhip();
          // 3 ping nhanh để có offset đồng hồ ngay từ đầu
          for (const ms of [0, 200, 400]) setTimeout(() => this.#ping(), ms);
        } else if (m.type === 'pong' && typeof m.server_rx_ms === 'number') {
          this.#nhanPong(m, Date.now());
        }
        this.onJson(m);
      } else {
        const goi = decodeTtsOut(e.data);
        if (goi) this.onTts(goi);
      }
    };
    ws.onclose = (e) => {
      if (this.ws !== ws) return;
      this.sanSang = false;
      clearInterval(this.nhip);
      this.nhipWorker?.postMessage({ chuKyMs: 0 });
      if (NO_RETRY_CODES.has(e.code)) {
        this.dungHan = true;
        this.onTrangThai({ ketNoi: 'dung', ma: e.code, lyDo: e.reason });
        return;
      }
      const cho = thoiGianChoS(this.lanThu++);
      this.onTrangThai({ ketNoi: 'mat', ma: e.code, choS: cho, lan: this.lanThu });
      this.hen = setTimeout(() => this.mo(), cho * 1000);
    };
  }

  #batNhip() {
    clearInterval(this.nhip);
    if (this.nhipWorker) this.nhipWorker.postMessage({ chuKyMs: PING_MS });
    else this.nhip = setInterval(() => this.#nhip(), PING_MS);
  }

  #nhip() {
    if (!this.sanSang) return;
    // Im quá 15 s (vd máy vừa thức dậy, kết nối nửa sống nửa chết): đóng để nối lại.
    if (Date.now() - this.lucNhan > IM_LANG_MS) { this.ws.close(4008, 'im lặng'); return; }
    this.#ping();
    this.#guiKhungCho();
  }

  #ping() {
    this.guiJson({ type: 'ping', t_ms: Date.now(), ...(this.dongHo ? { clock: this.dongHo } : {}) });
  }

  #nhanPong(m, t4) {
    if (typeof m.t_ms !== 'number') return;
    const mau = doDongHo(m.t_ms, m.server_rx_ms, m.server_tx_ms ?? m.server_rx_ms, t4);
    this.mauDongHo.push(mau);
    if (this.mauDongHo.length > 20) this.mauDongHo.shift();
    this.dongHo = this.mauDongHo.reduce((a, b) => (b.rtt_ms < a.rtt_ms ? b : a));
  }

  // true khi đã giao cho socket; false khi chưa sẵn sàng (tin bị bỏ, người gọi tự quyết thử lại hay báo).
  guiJson(msg) {
    if (!this.sanSang) return false;
    this.ws.send(JSON.stringify(msg));
    return true;
  }

  guiAmThanh(buf) {
    if (!this.sanSang) return;
    if (this.ws.bufferedAmount > NGHEN_DONG) { this.ws.close(4008, 'nghẽn'); return; }
    this.ws.send(buf);
  }

  // Nghẽn > 512 KB: giữ khung mới nhất, gửi khi hết nghẽn. Không bao giờ bỏ âm thanh.
  guiKhung(buf) {
    if (!this.sanSang) return false;
    if (this.ws.bufferedAmount > NGHEN_KHUNG) {
      if (this.khungCho) this.boKhung++;
      this.khungCho = buf;
      return false;
    }
    this.ws.send(buf);
    return true;
  }

  #guiKhungCho() {
    if (this.khungCho && this.ws.bufferedAmount <= NGHEN_KHUNG) {
      this.ws.send(this.khungCho);
      this.khungCho = null;
    }
  }
}
