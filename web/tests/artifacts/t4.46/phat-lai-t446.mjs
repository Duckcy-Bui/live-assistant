// Phát lại fixture T4.46 (la-brain) vào bảng tiền thật trong Firefox headless. Chỉ đọc fixture; không /ws, không GPU.
import { moFirefox, ngu } from '/home/duckcy/work/live-assistant/.worktrees/la-frontend/web/tests/firefox-bidi.mjs';
import { spawn } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
const F = JSON.parse(readFileSync('/home/duckcy/work/live-assistant/.worktrees/la-brain/server/brain/t4.46-cost-fixture.json', 'utf8'));
const may = spawn('python3', ['/home/duckcy/work/live-assistant/.worktrees/la-frontend/web/serve.py', '--port', '8783'], { stdio: ['ignore', 'pipe', 'pipe'] });
await ngu(1500);
const ff = await moFirefox();
try {
  await ff.mo('http://127.0.0.1:8783/?ws=0');
  await ngu(800);
  const kq = JSON.parse(await ff.chay(`(async () => {
    const m = await import('/cost-table.js');
    const b = m.taoBangTien({ $: (id) => document.getElementById(id) });
    const msgs = ${JSON.stringify(F.messages)};
    for (const x of msgs) { if (x.type === 'cost') b.nhanCost(x); else if (x.type === 'assistant_done') b.xongLuot(x.turn); }
    const rows = [...document.querySelectorAll('#bt-bang tbody tr[data-turn]')].map((tr) => ({ turn: tr.dataset.turn, trangThai: tr.dataset.trangThai,
      o: Object.fromEntries([...tr.querySelectorAll('td[data-cot]')].map((td) => [td.dataset.cot, td.textContent])) }));
    return JSON.stringify({ rows, csv: b.csv(), tongPhien: document.getElementById('bt-tong-phien').textContent,
      tongNgay: document.getElementById('bt-tong-ngay').textContent, gio: document.getElementById('bt-gio').textContent, soDo: b.soDo() });
  })()`));
  const tachCsv = (l) => { const o = []; let cur = '', q = false; for (let i = 0; i < l.length; i++) { const c = l[i];
    if (q) { if (c === '"' && l[i + 1] === '"') { cur += '"'; i++; } else if (c === '"') q = false; else cur += c; }
    else if (c === '"') q = true; else if (c === ',') { o.push(cur); cur = ''; } else cur += c; } o.push(cur); return o; };
  const csv = kq.csv.trim().split('\n').map(tachCsv);
  const cot = csv[0]; const idx = (t) => cot.indexOf(t);
  const dong = csv.slice(1).map((r) => ({ turn: r[idx('luot')], llm: r[idx('llm_vnd')], tts: r[idx('tts_vnd')], huy: r[idx('trong_do_da_huy_vnd')], tong: Number(r[idx('tong_vnd')]), shop: r[idx('da_gui_chu_giong_shop')] }));
  const tong = dong.reduce((a, r) => a + r.tong, 0);
  const lech = Object.entries(F.expected_rows).filter(([t, [l, s, h]]) => { const r = dong.find((d) => d.turn === t); return !r || Number(r.llm) !== Number(l) || Number(r.tts) !== Number(s) || Number(r.huy) !== Number(h); });
  const bao = { soDong: kq.rows.length, tongCacDongCsv: Number(tong.toFixed(5)), tongMongDoi: F.expected_total_vnd, dongLech: lech.map(([t]) => t),
    tongPhien: kq.tongPhien, tongNgay: kq.tongNgay, gio: kq.gio, trangThai: kq.rows.map((r) => r.turn + ':' + r.trangThai), tts: kq.rows.map((r) => r.turn + ':' + r.o.tts), credit: kq.rows.map((r) => r.turn + ':' + r.o.credit) };
  bao.cacDongTong = { tongPhien: kq.tongPhien, tongNgay: kq.tongNgay, gio: kq.gio };
  bao.dongCsv = dong;
  console.log(JSON.stringify(bao, null, 1));
  writeFileSync(process.env.RA + '/bang.csv', kq.csv);
  writeFileSync(process.env.RA + '/ket-qua.json', JSON.stringify(bao, null, 1) + '\n');
} finally { await ff.dong(); may.kill(); }
