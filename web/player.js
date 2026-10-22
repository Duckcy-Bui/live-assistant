// Phát TTS_OUT (PCM s16 mono, thường 24 kHz) liền mạch; báo tts_state start/end/stopped (websocket.md mục 3.4, 4.4).
const DEM_TOI_THIEU_S = 0.1;

export class Player {
  // baoTrangThai(msg tts_state); tatTieng: chỉ dùng cho test tự động (không phát ra loa)
  constructor({ baoTrangThai, tatTieng = false }) {
    this.baoTrangThai = baoTrangThai;
    this.ctx = null;
    this.tatTieng = tatTieng;
    this.lucTiepTheo = 0;
    this.cau = new Map();      // `${turn}:${seg}` → câu
    this.daDungDen = 0;        // bỏ mọi gói có turn ≤ số này
    this.turnLonNhat = 0;
    this.dangPhat = false;
  }

  // Gọi trong thao tác của người dùng (bấm "Bắt đầu") để có AudioContext và outputLatency sớm.
  chuanBi() {
    this.#mo();
  }

  // Ước tính độ trễ đường ra (L-14b), ms; trình duyệt không có thì null.
  doTre() {
    const c = this.ctx;
    const ms = (x) => (typeof x === 'number' && Number.isFinite(x) ? Math.round(x * 10000) / 10 : null);
    return { sample_rate: c?.sampleRate ?? null, output_latency_ms: ms(c?.outputLatency), base_latency_ms: ms(c?.baseLatency) };
  }

  #mo() {
    if (!this.ctx) {
      this.ctx = new AudioContext();
      this.ra = new GainNode(this.ctx, { gain: this.tatTieng ? 0 : 1 });
      this.ra.connect(this.ctx.destination);
    }
    if (this.ctx.state === 'suspended') this.ctx.resume();
  }

  #lay(turn, seg, rate) {
    this.turnLonNhat = Math.max(this.turnLonNhat, turn);
    const k = `${turn}:${seg}`;
    let c = this.cau.get(k);
    if (!c) {
      c = { turn, seg, rate, cho: [], soMauCho: 0, nguon: [], batDau: null, ketThuc: 0, xong: false, daBao: false };
      this.cau.set(k, c);
    }
    return c;
  }

  batDauCau(turn, seg, rate) {
    if (turn <= this.daDungDen) return;
    this.#mo();
    this.#lay(turn, seg, rate);
  }

  goi({ turn, seg, rate, pcm }) {
    if (turn <= this.daDungDen) return;
    this.#mo();
    const c = this.#lay(turn, seg, rate);
    c.cho.push(pcm);
    c.soMauCho += pcm.length;
    if (c.batDau !== null || c.soMauCho / rate >= DEM_TOI_THIEU_S) this.#xep(c);
  }

  ketThucCau(turn, seg) {
    const c = this.cau.get(`${turn}:${seg}`);
    if (!c || turn <= this.daDungDen) return;
    c.xong = true;
    this.#xep(c);
    this.#kiemHet(c);
  }

  #xep(c) {
    const ctx = this.ctx;
    for (const pcm of c.cho) {
      const buf = new AudioBuffer({ length: pcm.length, sampleRate: c.rate, numberOfChannels: 1 });
      const kenh = buf.getChannelData(0);
      for (let i = 0; i < pcm.length; i++) kenh[i] = pcm[i] / 32768;
      const nguon = new AudioBufferSourceNode(ctx, { buffer: buf });
      nguon.connect(this.ra);
      const luc = Math.max(ctx.currentTime + 0.02, this.lucTiepTheo);
      nguon.start(luc);
      if (c.batDau === null) {
        c.batDau = luc;
        const tMs = Date.now() + (luc - ctx.currentTime) * 1000;
        // t_ms là lúc AudioContext bắt đầu phát theo lịch, không phải lúc callback chạy:
        // tab nền làm setTimeout trễ ≥1 s nhưng mốc playback_start_ms vẫn đúng (L-34, L-14).
        setTimeout(() => {
          if (c.dung) return;
          const { output_latency_ms, base_latency_ms } = this.doTre();
          this.baoTrangThai({ type: 'tts_state', turn: c.turn, seg: c.seg, state: 'start', t_ms: Math.round(tMs), output_latency_ms, base_latency_ms });
        }, Math.max(0, tMs - Date.now()));
      }
      this.lucTiepTheo = luc + buf.duration;
      c.ketThuc = this.lucTiepTheo;
      nguon.onended = () => this.#kiemHet(c);
      c.nguon.push(nguon);
    }
    c.cho = [];
    c.soMauCho = 0;
  }

  #kiemHet(c) {
    if (c.daBao || !c.xong || c.cho.length || !this.ctx || this.ctx.currentTime + 0.005 < c.ketThuc) return;
    c.daBao = true;
    this.cau.delete(`${c.turn}:${c.seg}`);
    this.baoTrangThai({ type: 'tts_state', turn: c.turn, seg: c.seg, state: 'end',
      played_ms: Math.round((c.ketThuc - c.batDau) * 1000), t_ms: Date.now() });
  }

  // Dừng ngay mọi câu của lượt ≤ turn (mặc định: tất cả). Báo `stopped` cho câu đang kêu; lượt chưa kịp kêu
  // câu nào thì báo `stopped` với played_ms 0 cho câu đầu còn chờ, để máy chủ không phải đợi.
  dung(turn = Infinity) {
    const bayGio = this.ctx?.currentTime ?? 0;
    const daBaoLuot = new Set();
    const choBao = new Map();
    for (const [k, c] of this.cau) {
      if (c.turn > turn) continue;
      c.dung = true;
      for (const n of c.nguon) { try { n.stop(); } catch { /* chưa start */ } }
      if (c.batDau !== null && c.batDau <= bayGio && !c.daBao) {
        this.baoTrangThai({ type: 'tts_state', turn: c.turn, seg: c.seg, state: 'stopped',
          played_ms: Math.round((Math.min(bayGio, c.ketThuc) - c.batDau) * 1000), t_ms: Date.now() });
        daBaoLuot.add(c.turn);
      } else if (!choBao.has(c.turn) || c.seg < choBao.get(c.turn)) {
        choBao.set(c.turn, c.seg);
      }
      this.cau.delete(k);
    }
    for (const [t, seg] of choBao) {
      if (!daBaoLuot.has(t)) this.baoTrangThai({ type: 'tts_state', turn: t, seg, state: 'stopped', played_ms: 0, t_ms: Date.now() });
    }
    this.daDungDen = Math.max(this.daDungDen, Number.isFinite(turn) ? turn : this.turnLonNhat);
    this.lucTiepTheo = 0;
  }

  // L-34: phiên máy chủ đổi (resumed=false, session_id mới) thì số lượt đếm lại từ 1. Xoá mọi mốc theo turn của
  // phiên cũ (daDungDen, turnLonNhat, câu đang chờ/đang phát, lịch phát). Không báo tts_state: các lượt cũ thuộc
  // phiên đã mất, báo sang phiên mới sẽ trùng số lượt.
  datLai() {
    for (const c of this.cau.values()) {
      c.dung = true;
      for (const n of c.nguon) { try { n.stop(); } catch { /* chưa start */ } }
    }
    this.cau.clear();
    this.daDungDen = 0;
    this.turnLonNhat = 0;
    this.lucTiepTheo = 0;
  }

  dangKeu() {
    return this.ctx ? this.lucTiepTheo > this.ctx.currentTime : false;
  }
}
