// T5.31: độ tương phản (WCAG 2.x, AA ≥ 4.5 cho chữ thường) của các cặp màu dùng cho chữ, ở cả nền sáng và tối,
// và cỡ chữ tối thiểu, đọc thẳng từ web/style.css.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const css = readFileSync(new URL('../style.css', import.meta.url), 'utf8');

function bienMau(khoi) {
  const out = {};
  for (const m of khoi.matchAll(/--([a-z-]+):\s*(#[0-9a-f]{6})/gi)) out[m[1]] = m[2];
  return out;
}
const sang = bienMau(css.slice(css.indexOf(':root {'), css.indexOf('}', css.indexOf(':root {'))));
const iToi = css.indexOf('@media (prefers-color-scheme: dark)');
const toi = { ...sang, ...bienMau(css.slice(iToi, css.indexOf('}', css.indexOf(':root {', iToi)))) };

const kenh = (c) => { const v = c / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
const doSang = (hex) => {
  const n = parseInt(hex.slice(1), 16);
  return 0.2126 * kenh(n >> 16) + 0.7152 * kenh((n >> 8) & 255) + 0.0722 * kenh(n & 255);
};
export const tuongPhan = (a, b) => { const [x, y] = [doSang(a), doSang(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

test('tương phản chữ/nền ≥ 4.5 ở cả nền sáng và tối', () => {
  assert.ok(Object.keys(sang).length >= 6 && toi.nen !== sang.nen, 'đọc được biến màu hai chế độ');
  for (const [ten, bang] of [['sáng', sang], ['tối', toi]]) {
    for (const chu of ['chu', 'phu', 'nhan', 'do']) {
      for (const nen of ['nen', 'khoi']) {
        const r = tuongPhan(bang[chu], bang[nen]);
        assert.ok(r >= 4.5, `${ten}: --${chu} trên --${nen} = ${r.toFixed(2)}`);
      }
    }
  }
  // không còn màu chữ cố định ngoài biến (đỏ đã thành --do có giá trị riêng cho nền tối)
  assert.doesNotMatch(css, /[^-]color:\s*#[0-9a-f]{3,6}/i);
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
