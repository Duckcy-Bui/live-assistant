// T5.41: mặc định chỉ in kế hoạch. Execute chỉ sau GO GPU+Firefox mới.
import { readFileSync, writeFileSync, mkdirSync, mkdtempSync, rmSync, realpathSync, existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { homedir } from 'node:os';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import { bargePlan, assessBarge, bargeSummary, preloadBarge } from './barge_core.mjs';
import { readPcmWav } from './soak_core.mjs';
const ROOT=dirname(dirname(fileURLToPath(import.meta.url)));
const sleep=ms=>new Promise(ok=>setTimeout(ok,ms));
const quote=s=>"'"+s.replaceAll("'","'\\''")+"'";
async function bounded(promise,ms) {
  let timer;
  try{return await Promise.race([promise,new Promise((_,reject)=>{
    timer=setTimeout(()=>reject(new Error('BiDi quá hạn')),ms);
  })]);}finally{clearTimeout(timer);}
}
export function parseArgs(args) {
  const o={execute:false,port:8770};
  for(let i=0;i<args.length;i++) {
    const a=args[i];
    if(a==='--execute')o.execute=true;
    else if(a==='--plan')o.execute=false;
    else if(['--port','--run-dir','--server-revision','--go-gpu-firefox'].includes(a)) {
      if(!args[i+1])throw new Error(`Thiếu ${a}`);
      const key={'--port':'port','--run-dir':'runDir','--server-revision':'revision','--go-gpu-firefox':'grant'}[a];
      o[key]=a==='--port'?Number(args[++i]):args[++i];
    } else throw new Error(`Không hiểu ${a}`);
  }
  if(!Number.isInteger(o.port)||o.port<1024||o.port>65535)throw new Error('Cổng không hợp lệ');
  if(o.execute&&(!o.runDir||!o.revision||!o.grant))throw new Error('Execute cần GO GPU+Firefox mới, revision và run-dir');
  return o;
}
export function validateProbe(m,revision) {
  if(m.probe?.brain!=='fake'||m.probe?.voice!=='real'||m.probe?.tts_mode!=='fake'||
      m.probe?.vad!=='silero_onnx_cpu'||m.probe?.source_revision!==revision||
      m.guard?.calls!==0||m.tts?.nonzero_cost!==0)throw new Error('Chỉ được đo server soak brain/TTS giả đúng revision, không shop');
}
export async function execute(o) {
  const run=resolve(o.runDir);
  if(existsSync(run)||!run.startsWith(ROOT+'/')||!realpathSync(dirname(run)).startsWith(realpathSync(ROOT)+'/'))
    throw new Error('run-dir phải mới trong project, không symlink ra ngoài');
  // Không tự bật server hoặc giành GPU. Lead cấp cả tiến trình soak và Firefox trong cùng grant.
  const revision=execFileSync('git',['rev-parse',`${o.revision}^{commit}`],{cwd:ROOT,encoding:'utf8'}).trim();
  execFileSync('git',['diff','--quiet',o.revision,'--','server','web','bench/soak_server.py'],{cwd:ROOT});
  if(!readFileSync(join(ROOT,'web/player.js'),'utf8').includes('tts_stop_timing'))
    throw new Error('Chờ T5.48 đã gộp, không merge WIP frontend');
  const metrics=async()=>{
    const response=await fetch(`http://127.0.0.1:${o.port}/soak-metrics`,{signal:AbortSignal.timeout(3000)});
    if(!response.ok)throw new Error('Không đọc được metrics soak');
    const m=await response.json();validateProbe(m,revision);return m;
  };
  await metrics();
  const manifest=JSON.parse(readFileSync(join(ROOT,'tests/fixtures/tts/g2-questions/manifest.json')));
  const item=manifest.items.find(x=>x.id==='C01');
  const question=JSON.parse(readFileSync(join(ROOT,'tests/fixtures/g2/cases.json'))).guidance.find(x=>x.id==='C01').question;
  if(!item||item.text!==question||item.file!=='C01.wav'||item.source!=='C01'||item.voice!=='coral')throw new Error('Audio fixture không đúng pin');
  const pcm=readPcmWav(readFileSync(join(ROOT,'tests/fixtures/tts/g2-questions',item.file)),item.sha256).toString('base64');
  mkdirSync(run,{mode:0o700});
  const report={schema_version:1,plan:bargePlan(),status:'RUNNING',server_revision:revision,
    grant:o.grant,started_at:new Date().toISOString(),trials:[],paid_api_calls:0,shop_usage_gets:0,
    acceptance:'UNASSESSED',fixture_sha256:item.sha256};
  const save=()=>writeFileSync(join(run,'report.json'),JSON.stringify(report,null,2)+'\n',{mode:0o600});
  // Ngoại lệ AppArmor do lead cho phép23:47; chỉ profile do lần chạy này tạo.
  const profile=mkdtempSync(join(homedir(),'.mozilla/la-qa-soak-'));
  const wrapper=join(run,'firefox-wrapper');
  writeFileSync(wrapper,`#!/bin/bash\nprintf '%s\\n' "$$" > ${quote(join(run,'firefox.pid'))}\nexec /usr/bin/firefox "$@"\n`,{mode:0o700});
  let ff=null,bg=null;
  const oldTmp=process.env.TMPDIR;
  const {moFirefox}=await import('../web/tests/firefox-bidi.mjs');
  const evaluate=async expression=>JSON.parse(await bounded(ff.chay(`(async()=>JSON.stringify((await (${expression}))??null))()`),10000));
  const until=async(expression,ms=10000)=>{
    const deadline=performance.now()+ms;
    while(performance.now()<deadline){const v=await evaluate(expression);if(v)return v;await sleep(50);}
    throw new Error('Chờ điều kiện trang quá hạn');
  };
  try {
    process.env.TMPDIR=profile;
    try {ff=await bounded(moFirefox(wrapper),45000);} finally {if(oldTmp===undefined)delete process.env.TMPDIR;else process.env.TMPDIR=oldTmp;}
    await bounded(ff.lenh('script.addPreloadScript',{functionDeclaration:preloadBarge.toString(),contexts:[ff.ctx]}),10000);
    await bounded(ff.mo(`http://127.0.0.1:${o.port}/?nguon=gia&tu_chay=1&tat_loa=1&mic_chu_ky=0&do_noi_chen=1`),30000);
    await until('window.__laSoDo?.().phien==="active" && window.__qaBarge.sink!==null',45000);
    for(let index=0;index<14;index++) {
      const kind=index>=12?'silence':'speech',background=index>=6&&index<12;
      await bounded(ff.kichHoat(ff.ctx),10000);
      if(index)await evaluate('window.__laDieuKhien.batDau("button")');
      await until('window.__laSoDo().phien==="active"');
      // Chỉ tạo câu trả lời nền bằng brain giả; đoạn nói chen vẫn qua mic/worklet/VAD thật.
      await evaluate(`(()=>{window.__qaBarge.last_start=null;const e=document.querySelector('#o-chu');e.value='Hãy đọc chậm để kiểm đường dừng tiếng trong máy';document.querySelector('#form-chu').requestSubmit();return true})()`);
      await until('window.__qaBarge.last_start && window.__laSoDo().loaDangKeu');
      if(background){bg??=await bounded(ff.taoTab(),10000);await bounded(ff.kichHoat(bg),10000);}
      const before=await metrics();
      const row=await evaluate(`(()=>{const q=window.__qaBarge,m=window.__laSoDo();q.source_stops=[];
        q.trial={id:${JSON.stringify('B'+String(index+1).padStart(2,'0'))},kind:${JSON.stringify(kind)},
        target_turn:q.last_start.turn,session_id:q.session_id,audio_playing_at_arm:m.loaDangKeu,
        barge_in_enabled:q.barge_in===true,
        visibility:document.visibilityState,server_offset_ms:m.dongHo?.offset_ms??null,clock_rtt_ms:m.dongHo?.rtt_ms??null};
        return q.trial})()`);
      if(row.visibility!==(background?'hidden':'visible'))throw new Error('Visibility chưa đúng setup');
      await evaluate(`window.__qaBarge.play(${JSON.stringify(pcm)},${kind==='silence'})`);
      if(kind==='speech'){
        try {await until('window.__qaBarge.trial.timing',3000);} catch {row.error='missing_stop_timing';}
      } else await sleep(1200);
      const current=await evaluate(`({...window.__qaBarge.trial,source_stops:window.__qaBarge.source_stops,
        audio_still_playing:window.__laSoDo().loaDangKeu})`);
      const after=await metrics();
      const previous=new Set(before.speech_starts.map(e=>e.t_mono_ns));
      const starts=after.speech_starts.filter(e=>!previous.has(e.t_mono_ns));
      Object.assign(row,current,{vad:starts.find(e=>e.barge_in===true&&e.prev_state==='speaking')??null});
      row.assessment=assessBarge(row);report.trials.push(row);save();
      await evaluate(`(()=>{window.__qaBarge.trial=null;window.__qaBarge.input_source?.stop();return window.__laDieuKhien.dungPhien('button')})()`);
      await until('window.__laSoDo().phien!=="active"');
      await sleep(1000);
    }
    report.status='COMPLETED_REVIEW_REQUIRED';
  } catch(error){report.status='FAILED';report.error=error.message;throw error;}
  finally {
    if(ff){try{await evaluate('window.__laDieuKhien.dungPhien("button")');}catch{/* đã mất trang */}
      await Promise.race([ff.dong(),sleep(5000)]);}
    let pid=null;try{pid=Number(readFileSync(join(run,'firefox.pid'),'utf8'));}catch{/* chưa spawn */}
    if(Number.isInteger(pid)&&pid>1){try{process.kill(pid,'SIGTERM');}catch{/* đã dọn */}}
    await sleep(1000);
    let alive=false;if(pid){try{process.kill(pid,0);alive=true;}catch{/* đã dọn */}}
    report.browser_cleanup={pid,alive};
    if(!alive)rmSync(profile,{recursive:true,force:true}); // profile riêng, không thư mục người khác
    report.ended_at=new Date().toISOString();report.summary=bargeSummary(report.trials);save();
  }
  return report;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  const o=parseArgs(process.argv.slice(2));
  if(o.execute)await execute(o);else console.log(JSON.stringify(bargePlan(),null,2));
}
