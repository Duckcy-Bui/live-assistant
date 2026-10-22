// Đổi tần số lấy mẫu dạng luồng (vd 48 kHz → 16 kHz): lọc thông thấp FIR rồi nội suy tuyến tính.
// Dùng chung cho AudioWorklet (pcm-worklet.js) và test node.

export class Resampler {
  constructor(tanSoVao, tanSoRa = 16000, soHeSo = 63) {
    this.buoc = tanSoVao / tanSoRa;
    this.locBo = tanSoVao <= tanSoRa;
    this.heSo = this.locBo ? new Float32Array([1]) : thietKeFir(soHeSo, (0.45 * tanSoRa) / tanSoVao);
    this.lichSu = new Float32Array(this.heSo.length - 1);
    this.viTri = 0;     // vị trí mẫu ra kế tiếp, tính theo chỉ số mẫu vào của khối hiện tại
    this.mauTruoc = 0;  // mẫu đã lọc cuối của khối trước (chỉ số -1)
  }

  // Nhận Float32Array mẫu vào, trả Float32Array mẫu ra.
  push(vao) {
    const n = vao.length;
    if (n === 0) return new Float32Array(0);
    const loc = this.#loc(vao);
    const ra = [];
    let p = this.viTri;
    while (Math.floor(p) + 1 < n) {
      const i = Math.floor(p);
      const t = p - i;
      const a = i < 0 ? this.mauTruoc : loc[i];
      ra.push(a + (loc[i + 1] - a) * t);
      p += this.buoc;
    }
    this.viTri = p - n;
    this.mauTruoc = loc[n - 1];
    return Float32Array.from(ra);
  }

  #loc(vao) {
    const h = this.heSo;
    const m = h.length - 1;
    const n = vao.length;
    const noi = new Float32Array(m + n);
    noi.set(this.lichSu, 0);
    noi.set(vao, m);
    const out = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      let s = 0;
      for (let k = 0; k <= m; k++) s += h[k] * noi[i + m - k];
      out[i] = s;
    }
    if (m > 0) this.lichSu = noi.slice(n);
    return out;
  }
}

// FIR thông thấp windowed-sinc (cửa sổ Hamming). `catChuan`: tần số cắt / tần số lấy mẫu.
function thietKeFir(soHeSo, catChuan) {
  const h = new Float32Array(soHeSo);
  const giua = (soHeSo - 1) / 2;
  let tong = 0;
  for (let k = 0; k < soHeSo; k++) {
    const x = k - giua;
    const sinc = x === 0 ? 2 * catChuan : Math.sin(2 * Math.PI * catChuan * x) / (Math.PI * x);
    const cuaSo = 0.54 - 0.46 * Math.cos((2 * Math.PI * k) / (soHeSo - 1));
    h[k] = sinc * cuaSo;
    tong += h[k];
  }
  for (let k = 0; k < soHeSo; k++) h[k] /= tong;
  return h;
}

export function sangInt16(f32) {
  const out = new Int16Array(f32.length);
  for (let i = 0; i < f32.length; i++) {
    const s = Math.max(-1, Math.min(1, f32[i]));
    out[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
  }
  return out;
}
