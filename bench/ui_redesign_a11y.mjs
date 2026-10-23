// T5.96: validator CPU và hook cho Firefox fake do frontend sở hữu; import không mở trình duyệt/cổng.
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { pathToFileURL } from 'node:url';

export const L53_PAIRS = Object.freeze([
  ...['chu', 'phu', 'nhan', 'do'].flatMap((fg) => ['nen', 'khoi', 'o'].map((bg) => [fg, bg])),
  ['nut-chinh-chu', 'nghe'], ['noi-chu', 'noi-nen'], ['noi-chu', 'khoi'],
  ['chen-chu', 'chen-nen'], ['chen-chu', 'khoi'], ['nhan', 'nghe-nen'],
  ['chu', 'tin-user'], ['phu', 'tin-user'],
]);
export const MAIN_BUTTONS = Object.freeze(['btn-bat-dau', 'btn-dung-phien', 'btn-dung-tra-loi',
  'btn-chia-se', 'btn-dung-chia-se', 'btn-kiem-con-tro', 'btn-tam-nghe', 'btn-tam-nhin', 'btn-gui-ngay-luot']);
export const STATUS_IDS = Object.freeze(['den-he-thong', 'den-ket-noi', 'den-phien', 'den-nghe', 'den-nhin', 'den-xu-ly']);
export const SETTINGS_PAIRS = Object.freeze([
  ...['l53-nen', 'l53-khung', 'l53-o'].map((bg) => ['l53-chu', bg]),
  ...['l53-nen', 'l53-khung'].flatMap((bg) => [['l53-phu', bg], ['l53-nghe2', bg]]),
  ['l53-tren-nghe', 'l53-nghe'],
]);
const words = (value) => typeof value === 'string' && /[\p{L}\p{N}]/u.test(value);

export function contrast(fg, bg) {
  function luminance(value) {
    if (!/^#[\da-f]{6}$/i.test(value)) throw new Error('need_opaque_srgb_hex6');
    const channels = [1, 3, 5].map((i) => parseInt(value.slice(i, i+2), 16)/255)
      .map((v) => v <= .04045 ? v/12.92 : ((v+.055)/1.055)**2.4);
    return channels[0]*.2126+channels[1]*.7152+channels[2]*.0722;
  }
  const [a, b] = [luminance(fg), luminance(bg)].sort((x, y) => y-x);
  return (a+.05)/(b+.05);
}

export function checkStyleCss(source, pairs = L53_PAIRS) {
  const css = source.replace(/\/\*[\s\S]*?\*\//g, '');
  const roots = [...css.matchAll(/:root\s*\{([^{}]*)\}/g)];
  const errors = [], results = [];
  if (roots.length !== 1 || /prefers-color-scheme/.test(css) || !/color-scheme\s*:\s*dark\s*[;}]/.test(css)) {
    errors.push('need_one_L53_dark_palette');
  }
  const vars = Object.fromEntries([...(roots[0]?.[1] || '').matchAll(/--([\w-]+)\s*:\s*([^;]+);/g)]
    .map((m) => [m[1], m[2].trim()]));
  const blocks = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)]
    .map((m) => ({ selector: m[1].trim(), body: m[2] }));
  const settings = blocks.filter((b) => b.selector === '.l53-cd');
  const scopedVars = {};
  if (settings.length > 1) errors.push('ambiguous_settings_palette');
  for (const block of blocks) for (const m of block.body.matchAll(/--(l53-[\w-]+)\s*:\s*([^;]+);/g)) {
    if (block.selector !== '.l53-cd') errors.push('scoped_color_redefined:'+m[1]);
    else if (m[1] in scopedVars) errors.push('duplicate_scoped_color:'+m[1]);
    else {
      scopedVars[m[1]] = m[2].trim();
      if (!/^var\(--[\w-]+\)$/.test(m[2].trim())) errors.push('scoped_color_requires_alias:'+m[1]);
    }
  }
  function resolve(name, seen = new Set(), scoped = false) {
    if (seen.has(name)) throw new Error('cyclic_color_token');
    const palette = scoped ? { ...vars, ...scopedVars } : vars;
    if (!(name in palette)) throw new Error('missing_color_token');
    seen.add(name);
    const ref = /^var\(--([\w-]+)\)$/.exec(palette[name]);
    return ref ? resolve(ref[1], seen, scoped) : palette[name];
  }
  if (!Array.isArray(pairs) || !pairs.length) errors.push('empty_color_pairs');
  else for (const pair of pairs) {
    try {
      if (!Array.isArray(pair) || pair.length !== 2 || pair.some((x) => typeof x !== 'string')) throw new Error('invalid_color_pair');
      const [fg, bg] = pair, foreground = resolve(fg), background = resolve(bg);
      const ratio = contrast(foreground, background);
      results.push({ fg, bg, foreground, background, ratio, ok: ratio >= 4.5 });
      if (ratio < 4.5) errors.push(`contrast:${fg}/${bg}`); // không làm tròn trước khi chấm
    } catch (error) { errors.push(`color_pair:${pair?.join?.('/') || 'invalid'}:${error.message}`); }
  }
  if (settings.length) for (const [fg, bg] of SETTINGS_PAIRS) {
    try {
      const foreground = resolve(fg, new Set(), true), background = resolve(bg, new Set(), true);
      const ratio = contrast(foreground, background);
      results.push({ fg, bg, foreground, background, ratio, ok: ratio >= 4.5, scope: '.l53-cd' });
      if (ratio < 4.5) errors.push(`contrast:.l53-cd:${fg}/${bg}`);
    } catch (error) { errors.push(`color_pair:.l53-cd:${fg}/${bg}:${error.message}`); }
  }
  // Cặp mới phải khai rõ: không cho đổi chữ thành màu tô hay hardcode màu ngoài tập được kiểm.
  const foregrounds = new Set((Array.isArray(pairs) ? pairs : []).filter(Array.isArray).map((p) => p[0]));
  const settingsForegrounds = new Set(SETTINGS_PAIRS.map(([fg]) => fg));
  for (const block of blocks) for (const m of block.body.matchAll(/(?:^|;)\s*color\s*:\s*([^;}]+)/g)) {
    const value = m[1].trim(), ref = /^var\(--([\w-]+)\)$/.exec(value);
    const inSettings = block.selector.split(',').every((s) =>
      /^\.l53-cd(?:$|[\s.:#>\[])/.test(s.trim()) && !/[+~]/.test(s));
    const covered = ref && (foregrounds.has(ref[1]) ||
      (settings.length === 1 && inSettings && settingsForegrounds.has(ref[1])));
    if (ref ? !covered : !['inherit', 'currentColor'].includes(value)) errors.push('uncovered_text_color:'+value);
  }
  return { ok: errors.length === 0, errors, pairs: results, source_sha256: createHash('sha256').update(source).digest('hex'),
    scope: 'L53 dark :root + .l53-cd scoped aliases; actual DOM/theme/alpha require smoke, not inferred here' };
}

// Hàm khép kín để serialize sang BiDi. Không lấy text hội thoại hoặc ô người dùng đã gõ.
export function inspectUiPage({ mainButtons = MAIN_BUTTONS, statusIds = STATUS_IDS } = {}) {
  function visible(e) {
    if (!e) return false;
    if (e.closest('.sr-only, .visually-hidden')) return false;
    const r = e.getBoundingClientRect();
    if (!(r.width > 0 && r.height > 0)) return false;
    for (let x = e; x; x = x.parentElement) {
      const s = getComputedStyle(x);
      if (x.hidden || s.display === 'none' || s.visibility === 'hidden' || s.visibility === 'collapse' || Number(s.opacity) === 0) return false;
      if (x.tagName === 'DETAILS' && !x.open && !e.closest('summary')) return false;
    }
    return true;
  }
  function text(e) {
    const c = e.cloneNode(true);
    // Ghép node gốc/bản sao TRƯỚC khi loại: textContent trên clone riêng lẻ vẫn chứa chữ CSS display:none.
    const originals = [...e.querySelectorAll('*')], copies = [...c.querySelectorAll('*')];
    originals.forEach((node, index) => {
      const s = getComputedStyle(node);
      if (node.matches('svg, [aria-hidden="true"], .sr-only, .visually-hidden, script, style') ||
          node.hidden || s.display === 'none' || s.visibility === 'hidden' || Number(s.opacity) === 0) copies[index]?.remove();
    });
    return (c.textContent || '').trim();
  }
  function name(e) {
    const by = (e.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean)
      .map((id) => document.getElementById(id)?.textContent || '').join(' ').trim();
    return (e.getAttribute('aria-label') || by || [...(e.labels || [])].map((l) => l.textContent).join(' ') || text(e) || '').trim();
  }
  const ids = [...document.querySelectorAll('[id]')].map((e) => e.id);
  const buttons = [...document.querySelectorAll('button, [role="button"]')].map((e, i) => {
    const rect = e.getBoundingClientRect(), label = e.getAttribute('aria-label') || '';
    return { id: e.id || null, index: i, visible: visible(e), width: rect.width, height: rect.height,
      name: name(e), iconOnly: !/[\p{L}\p{N}]/u.test(text(e)), ariaLabel: label.trim(),
      ariaHidden: !!e.closest('[aria-hidden="true"]'),
      disabled: !!e.disabled || e.getAttribute('aria-disabled') === 'true', inert: !!e.closest('[inert]'), tabIndex: e.tabIndex };
  });
  return { ids, mainButtons, buttons,
    statuses: statusIds.map((id) => { const e = document.getElementById(id); return {
      id, exists: !!e, visible: visible(e), ariaHidden: !!e?.closest('[aria-hidden="true"]'), text: e ? text(e) : '' }; }) };
}

export function checkUiSnapshot(snapshot, { expectedStatusText = {} } = {}) {
  const errors = [];
  if (!snapshot || !Array.isArray(snapshot.ids) || !Array.isArray(snapshot.buttons) ||
      !Array.isArray(snapshot.statuses) || !Array.isArray(snapshot.mainButtons)) throw new Error('invalid_ui_snapshot');
  const counts = new Map();
  snapshot.ids.forEach((id) => counts.set(id, (counts.get(id) || 0)+1));
  for (const [id, count] of counts) if (count > 1) errors.push('duplicate_id:'+id);
  const visible = snapshot.buttons.filter((b) => b.visible);
  if (!visible.length) errors.push('no_visible_buttons');
  for (const b of visible) {
    const id = b.id || 'button@'+b.index;
    if (!Number.isFinite(b.width) || !Number.isFinite(b.height) || b.width < 44 || b.height < 44) errors.push('target_44px:'+id);
    if (!words(b.name)) errors.push('accessible_name:'+id);
    if (b.ariaHidden) errors.push('visible_button_aria_hidden:'+id);
    if (b.iconOnly && !words(b.ariaLabel)) errors.push('icon_aria_label:'+id);
  }
  if (!snapshot.mainButtons.length) errors.push('no_main_buttons');
  for (const id of snapshot.mainButtons) {
    const button = snapshot.buttons.find((b) => b.id === id);
    if (!button || counts.get(id) !== 1) errors.push('missing_main_button:'+id);
    else if (button.visible && !button.disabled && (button.inert || !(button.tabIndex >= 0))) errors.push('main_not_keyboard_reachable:'+id);
  }
  if (!snapshot.statuses.length) errors.push('no_statuses');
  for (const s of snapshot.statuses) {
    if (!s.exists || !s.visible || s.ariaHidden || typeof s.text !== 'string' || !/\p{L}/u.test(s.text)) errors.push('status_without_visible_words:'+s.id);
    const expected = expectedStatusText[s.id];
    if (expected !== undefined && (typeof expected !== 'string' || s.text !== expected)) errors.push('wrong_status_text:'+s.id);
  }
  for (const id of Object.keys(expectedStatusText)) if (!snapshot.statuses.some((s) => s.id === id)) errors.push('expected_status_missing:'+id);
  return { ok: !errors.length, errors, checkedButtons: visible.length, checkedStatuses: snapshot.statuses.length };
}

export async function scanUiRedesign(ff, options = {}) {
  const args = { mainButtons: options.mainButtons || [...MAIN_BUTTONS], statusIds: options.statusIds || [...STATUS_IDS] };
  const raw = await ff.chay(`JSON.stringify((${inspectUiPage.toString()})(${JSON.stringify(args)}))`);
  const snapshot = JSON.parse(raw);
  return { ...checkUiSnapshot(snapshot, options), snapshot };
}

export async function checkMainTab(ff, { snapshot, reverse = false, maxTabs = 600 } = {}) {
  if (!Number.isInteger(maxTabs) || maxTabs < 1 || maxTabs > 1000) throw new Error('invalid_tab_bound');
  const base = checkUiSnapshot(snapshot);
  if (!base.ok) return { ok: false, errors: base.errors, expected: [], seen: [], missing: [] };
  const expected = snapshot.mainButtons.filter((id) => snapshot.buttons.some((b) =>
    b.id === id && b.visible && !b.disabled && !b.inert));
  if (!expected.length) return { ok: false, errors: ['no_eligible_main_buttons'], expected, seen: [], missing: [] };
  await ff.chay('document.activeElement?.blur(); window.focus(); true');
  const seen = [], order = [], allFocus = new Set();
  let reason = 'tab_bound_exhausted';
  for (let i = 0; i < maxTabs; i++) {
    const tab = '\uE004', shift = '\uE008';
    const actions = [...(reverse ? [{ type: 'keyDown', value: shift }] : []),
      { type: 'keyDown', value: tab }, { type: 'keyUp', value: tab }, ...(reverse ? [{ type: 'keyUp', value: shift }] : [])];
    await ff.lenh('input.performActions', { context: ff.ctx, actions: [{ type: 'key', id: 'qa-ui-tab', actions }] });
    const id = await ff.chay("document.activeElement?.id || ''");
    order.push(id);
    if (expected.includes(id) && !seen.includes(id)) seen.push(id);
    if (expected.every((target) => seen.includes(target))) { reason = 'all_reached'; break; }
    if (id && allFocus.has(id)) { reason = 'focus_cycle_before_all'; break; }
    if (id) allFocus.add(id);
  }
  const missing = expected.filter((id) => !seen.includes(id));
  return { ok: !missing.length, expected, seen, missing, order, reason, direction: reverse ? 'Shift+Tab' : 'Tab' };
}

// CPU-only: node bench/ui_redesign_a11y.mjs --style /path/to/la-ui/web/style.css
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  if (process.argv.length !== 4 || process.argv[2] !== '--style') {
    console.error('Cần --style PATH; chỉ đọc CSS, không mở Firefox/cổng.'); process.exitCode = 2;
  } else {
    try {
      const result = checkStyleCss(readFileSync(process.argv[3], 'utf8'));
      console.log(JSON.stringify(result, null, 2)); process.exitCode = result.ok ? 0 : 1;
    } catch { console.error('Không kiểm được stylesheet; không ghi đạt.'); process.exitCode = 2; }
  }
}
