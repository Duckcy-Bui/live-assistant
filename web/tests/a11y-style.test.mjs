// T5.31: độ tương phản (WCAG 2.x, AA ≥ 4.5 cho chữ thường) của các cặp màu dùng cho chữ, và cỡ chữ tối thiểu,
// đọc thẳng từ web/style.css. T5.91 (L-53, lead 17:10): trang luôn nền tối, một bộ token.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const css = readFileSync(new URL('../style.css', import.meta.url), 'utf8');

function bienMau(khoi) {
  const out = {};
  for (const m of khoi.matchAll(/--([a-z-]+):\s*(#[0-9a-f]{6})/gi)) out[m[1]] = m[2];
  return out;
}
const token = bienMau(css.slice(css.indexOf(':root {'), css.indexOf('}', css.indexOf(':root {'))));

const kenh = (c) => { const v = c / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
const doSang = (hex) => {
  const n = parseInt(hex.slice(1), 16);
  return 0.2126 * kenh(n >> 16) + 0.7152 * kenh((n >> 8) & 255) + 0.0722 * kenh(n & 255);
};
export const tuongPhan = (a, b) => { const [x, y] = [doSang(a), doSang(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

test('một bộ token nền tối; tương phản chữ/nền ≥ 4.5 cho mọi cặp chữ đang dùng', () => {
  assert.ok(Object.keys(token).length >= 15, 'đọc được bộ token');
  assert.doesNotMatch(css, /prefers-color-scheme/);                  // không còn bộ màu sáng
  assert.match(css, /color-scheme:\s*dark/);
  const cap = [
    ...['chu', 'phu', 'nhan', 'do'].flatMap((chu) => ['nen', 'khoi', 'o'].map((nen) => [chu, nen])),
    ['nut-chinh-chu', 'nghe'],                                       // chữ nút Bắt đầu trên nền xanh ngọc
    ['noi-chu', 'noi-nen'], ['noi-chu', 'khoi'],                     // nói
    ['chen-chu', 'chen-nen'], ['chen-chu', 'khoi'],                  // nói chen
    ['chu', 'tin-user'], ['phu', 'tin-user'],                        // tin của người dùng
  ];
  for (const [chu, nen] of cap) {
    assert.ok(token[chu] && token[nen], `thiếu token --${chu} hoặc --${nen}`);
    const r = tuongPhan(token[chu], token[nen]);
    assert.ok(r >= 4.5, `--${chu} trên --${nen} = ${r.toFixed(2)}`);
  }
  // màu tô (--nghe, --noi, --chen) chỉ cần ≥ 3 so với nền khi là đồ hoạ (vạch mức, chấm, viền)
  for (const to of ['nghe', 'noi', 'chen']) for (const nen of ['nen', 'khoi', 'o']) {
    assert.ok(tuongPhan(token[to], token[nen]) >= 3, `--${to} trên --${nen}`);
  }
  // không còn màu chữ cố định ngoài biến
  assert.doesNotMatch(css, /[^-]color:\s*#[0-9a-f]{3,6}/i);
});

test('font tự host qua @font-face (CSP chỉ cho font-src self), có license từng font', () => {
  assert.doesNotMatch(css, /https?:/);
  const src = [...css.matchAll(/url\('fonts\/([^']+)'\)/g)].map((m) => m[1]);
  assert.deepEqual(src, ['BeVietnamPro-Regular.ttf', 'BeVietnamPro-Medium.ttf', 'BeVietnamPro-SemiBold.ttf',
    'BeVietnamPro-Bold.ttf', 'JetBrainsMono-Regular.ttf', 'JetBrainsMono-Medium.ttf']);
  for (const f of [...src, 'LICENSE-BeVietnamPro.txt', 'LICENSE-JetBrainsMono.txt']) {
    assert.doesNotThrow(() => readFileSync(new URL(`../fonts/${f}`, import.meta.url)), f);
  }
});

test('nút và ô nhập cao ≥ 44 px', () => {
  assert.match(css, /button \{[^}]*min-height: 44px/);
  assert.match(css, /select, input\[type="text"\], input:not\(\[type\]\) \{[^}]*min-height: 44px/);
});

test('cỡ chữ: nền 16px, không chỗ nào dưới 0.85rem', () => {
  assert.match(css, /font:\s*16px\//);
  for (const m of css.matchAll(/font-size:\s*([0-9.]+)(rem|px)/g)) {
    const px = m[2] === 'rem' ? Number(m[1]) * 16 : Number(m[1]);
    assert.ok(px >= 13.6, `font-size ${m[1]}${m[2]} quá nhỏ`);
  }
});

test('có kiểu focus-visible rõ cho mọi phần tử nhận focus', () => {
  assert.match(css, /:focus-visible\s*\{\s*outline:\s*3px solid/);
});
