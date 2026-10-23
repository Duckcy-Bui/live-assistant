// CPU/DOM-BiDi giả; không mở Firefox/server/cổng, không âm thanh hoặc API.
import test from 'node:test';
import assert from 'node:assert/strict';
import { runInNewContext } from 'node:vm';
import { contrast, checkStyleCss, inspectUiPage, checkUiSnapshot, scanUiRedesign, checkMainTab } from '../ui_redesign_a11y.mjs';

const TOKENS = { nen:'#101214', khoi:'#15181b', o:'#1a1d21', chu:'#e8eaed', phu:'#a3aab4',
  nhan:'#7fd8cc', do:'#f28b7d', nghe:'#2f8f84', 'nghe-nen':'#13302c', 'nut-chinh-chu':'#08110f',
  'noi-chu':'#f3d9a8', 'noi-nen':'#2a2213', 'chen-chu':'#f2b48a', 'chen-nen':'#2b1b12', 'tin-user':'#1e2a3a' };
const css = (vars = TOKENS) => ':root { '+Object.entries(vars).map(([k,v]) => `--${k}: ${v};`).join(' ')+' color-scheme: dark; }\nbutton {color: var(--chu);}';
const good = () => ({ ids:['one','two','status'], mainButtons:['one','two'],
  buttons: ['one','two'].map((id, index) => ({ id, index, visible:true, width:44, height:44, name:'Bắt đầu',
    iconOnly:false, ariaLabel:'', disabled:false, inert:false, tabIndex:0 })),
  statuses:[{ id:'status', exists:true, visible:true, text:'Đang nghe' }] });

test('sRGB chuẩn: đen/trắng21 và cùng màu1', () => {
  assert.equal(contrast('#000000','#ffffff'),21); assert.equal(contrast('#ffffff','#000000'),21);
  assert.equal(contrast('#123456','#123456'),1);
});
test('không làm tròn4,478 lên4,5 hoặc miễn chữ lớn', () => {
  assert.equal(checkStyleCss(css({a:'#777777',b:'#ffffff'}),[['a','b']]).ok,false);
  assert.equal(checkStyleCss(css({a:'#767676',b:'#ffffff'}).replace('var(--chu)','var(--a)'),[['a','b']]).ok,true);
});
test('20cặpL53 có nút chính/tinuser/nghe/nói/nói chen', () => {
  const result=checkStyleCss(css()); assert.equal(result.ok,true); assert.equal(result.pairs.length,20);
  assert.ok(result.pairs.every((p)=>p.ratio>=4.5)); assert.match(result.source_sha256,/^[a-f0-9]{64}$/);
});
test('đổi chữ phụ tối làm fail các cặp trên nền thật', () => {
  const r=checkStyleCss(css({...TOKENS,phu:'#333333'})); assert.equal(r.ok,false);
  assert.ok(r.errors.includes('contrast:phu/tin-user'));
});
test('màu tô không được dùng thay chữ', () => {
  assert.ok(checkStyleCss(css()+' .bad {color:var(--nghe);}').errors.includes('uncovered_text_color:var(--nghe)'));
});
test('màu chữ hardcode mới không được lặng lẽ lọt ngoài cặp kiểm', () => {
  assert.ok(checkStyleCss(css()+' .bad { color:#ffffff; }').errors.includes('uncovered_text_color:#ffffff'));
});
test('token thiếu, alias vòng, alpha không hỗ trợ đều fail thay vì bỏ qua', () => {
  for(const value of [undefined,'var(--phu)','#ffffff80','rgba(255,255,255,.5)']) {
    const tokens={...TOKENS}; if(value===undefined)delete tokens.phu; else tokens.phu=value;
    assert.equal(checkStyleCss(css(tokens)).ok,false);
  }
});
test('alias token hợp lệ được giải và đo màu thật', () => {
  assert.equal(checkStyleCss(css({...TOKENS,phu:'var(--chu)'})).ok,true);
});
test('palette rỗng, nhiều root hoặc light override không thành PASS', () => {
  for(const s of ['',css()+':root {--chu:#000000;}',css()+' @media(prefers-color-scheme: light) {}'])assert.equal(checkStyleCss(s).ok,false);
});
test('không comment làm giả cặp màu hoặc color-scheme', () => {
  assert.equal(checkStyleCss('/* '+css()+' */').ok,false);
  assert.equal(checkStyleCss(css()+' /* .bad {color:#222222;} */').ok,true);
});
test('không có cặp màu là lỗi', () => {assert.equal(checkStyleCss(css(),[]).ok,false);});
const settingsCss = () => css()+`
.l53-cd { --l53-nen:var(--nen); --l53-khung:var(--khoi); --l53-o:var(--o);
 --l53-chu:var(--chu); --l53-phu:var(--phu); --l53-nghe2:var(--nhan);
 --l53-tren-nghe:var(--nut-chinh-chu); --l53-nghe:var(--nghe); color:var(--l53-chu); }
.l53-cd .cd-ghi {color:var(--l53-phu);}
.l53-cd .cd-chinh {color:var(--l53-tren-nghe);}
.l53-cd .thong-bao {color:var(--l53-nghe2);}`;
test('settings scoped aliases thêm8cặp thật, không bỏ sáu lượt màu chữ',()=>{
  const r=checkStyleCss(settingsCss());assert.equal(r.ok,true);assert.equal(r.pairs.length,28);
  assert.equal(r.pairs.filter(p=>p.scope==='.l53-cd').length,8);
});
test('settings alias không hợp thức hóa dùng ngoài scope hoặc tên lớp gần giống',()=>{
  for(const selector of ['.khac','.l53-cd-khac','.l53-cd .ok, .khac','.l53-cd + .ngoai','.l53-cd ~ .ngoai'])
    assert.ok(checkStyleCss(settingsCss()+selector+' {color:var(--l53-chu);}').errors.includes('uncovered_text_color:var(--l53-chu)'));
});
test('settings alias chữ trỏ màu tô tối vẫn bị chấm tương phản',()=>{
  const r=checkStyleCss(settingsCss().replace('--l53-phu:var(--phu)','--l53-phu:var(--nghe-nen)'));
  assert.equal(r.ok,false);assert.ok(r.errors.some(e=>e.startsWith('contrast:.l53-cd:l53-phu/')));
});
test('settings thiếu token, vòng alias hoặc literal override đều fail closed',()=>{
  for(const replacement of ['', '--l53-phu:var(--l53-phu);','--l53-phu:#a3aab4;'])
    assert.equal(checkStyleCss(settingsCss().replace('--l53-phu:var(--phu);',replacement)).ok,false);
});
test('settings alias bị định nghĩa lại trong descendant hoặc root không bị bỏ qua',()=>{
  for(const selector of ['.l53-cd .cd-ghi',':root'])
    assert.ok(checkStyleCss(settingsCss()+selector+' {--l53-phu:var(--do);}').errors.includes('scoped_color_redefined:l53-phu'));
});
test('hai scope settings hoặc token định nghĩa trùng không nhận giá trị cuối để báo đạt',()=>{
  assert.equal(checkStyleCss(settingsCss()+'.l53-cd {--l53-phu:var(--phu);}').ok,false);
  assert.equal(checkStyleCss(settingsCss().replace('--l53-phu:var(--phu);','--l53-phu:var(--phu);--l53-phu:var(--chu);')).ok,false);
});
test('scope class hợp lệ có pseudo và selector list toàn settings được kiểm',()=>{
  assert.equal(checkStyleCss(settingsCss()+'.l53-cd:hover .a, .l53-cd .b {color:var(--l53-chu);}').ok,true);
});
test('settings foreground mới vẫn không được coverage chỉ nhờ prefix l53',()=>{
  assert.ok(checkStyleCss(settingsCss()+'.l53-cd .bad {color:var(--l53-noi);}').errors.includes('uncovered_text_color:var(--l53-noi)'));
});
test('snapshot hợp lệ đo vùng bấm44x44 và trạng thái chữ', () => {assert.equal(checkUiSnapshot(good()).ok,true);});
test('chiều rộng43 hoặc chiều cao43 đều fail dù min-height CSS khai44', () => {
  for(const key of ['width','height']){const s=good();s.buttons[0][key]=43.99;assert.ok(checkUiSnapshot(s).errors.includes('target_44px:one'));}
});
test('kích thước NaN không được coi là đạt',()=>{const s=good();s.buttons[0].width=NaN;assert.equal(checkUiSnapshot(s).ok,false);});
test('nút chỉicon phải có aria-label có nghĩa, không chỉ tooltip/emoji',()=>{
  const s=good();s.buttons[0].iconOnly=true;s.buttons[0].name='Đóng';
  assert.ok(checkUiSnapshot(s).errors.includes('icon_aria_label:one'));
  s.buttons[0].ariaLabel='✖';assert.equal(checkUiSnapshot(s).ok,false);
  s.buttons[0].ariaLabel='Đóng';assert.equal(checkUiSnapshot(s).ok,true);
});
test('nút chữ không tên và trạng thái chỉdấu màu đều fail',()=>{
  const s=good();s.buttons[0].name='';s.statuses[0].text='●';
  const r=checkUiSnapshot(s);assert.ok(r.errors.includes('accessible_name:one'));assert.ok(r.errors.includes('status_without_visible_words:status'));
});
test('status aria-only/ẩn không thay chữ nhìn thấy',()=>{const s=good();s.statuses[0].visible=false;assert.equal(checkUiSnapshot(s).ok,false);});
test('aria-hidden trên nút/status đang nhìn thấy bị bắt',()=>{
  const s=good();s.buttons[0].ariaHidden=true;s.statuses[0].ariaHidden=true;
  const r=checkUiSnapshot(s);assert.ok(r.errors.includes('visible_button_aria_hidden:one'));assert.ok(r.errors.includes('status_without_visible_words:status'));
});
test('status chỉsố hoặc caller chấm nhầm ID không được lặng lẽ qua',()=>{
  const s=good();s.statuses[0].text='123';assert.equal(checkUiSnapshot(s).ok,false);
  assert.ok(checkUiSnapshot(good(),{expectedStatusText:{khong_ton_tai:'Đang nghe'}}).errors.includes('expected_status_missing:khong_ton_tai'));
});
test('ID trùng hoặc nút chính thiếu không đạt bằng ID trên phần tử giả',()=>{
  const a=good();a.ids.push('one');assert.ok(checkUiSnapshot(a).errors.includes('duplicate_id:one'));
  const b=good();b.buttons.shift();assert.ok(checkUiSnapshot(b).errors.includes('missing_main_button:one'));
});
test('nút chính enabled tabindex-1 hoặc inert đều bị bắt',()=>{
  for(const fields of [{tabIndex:-1},{inert:true}]){const s=good();Object.assign(s.buttons[0],fields);assert.ok(checkUiSnapshot(s).errors.includes('main_not_keyboard_reachable:one'));}
});
test('nút disabled được bỏ khỏi Tab, nhưng vẫn có tên/vùng bấm',()=>{
  const s=good();Object.assign(s.buttons[0],{disabled:true,tabIndex:-1});assert.equal(checkUiSnapshot(s).ok,true);
  s.buttons[0].name='';assert.equal(checkUiSnapshot(s).ok,false);
});
test('copy trạng thái đối chiếu đúng nội dung được caller pin, không chỉ nonempty',()=>{
  assert.equal(checkUiSnapshot(good(),{expectedStatusText:{status:'Đang nghe'}}).ok,true);
  assert.ok(checkUiSnapshot(good(),{expectedStatusText:{status:'Đang nói'}}).errors.includes('wrong_status_text:status'));
});
test('snapshot rỗng không qua theo logic mọi-phần-tử-trong-mảng-rỗng',()=>{
  const s={ids:[],mainButtons:[],buttons:[],statuses:[]};assert.equal(checkUiSnapshot(s).ok,false);
  assert.throws(()=>checkUiSnapshot(null),/invalid_ui_snapshot/);
});

function bidi(snapshot, order) {
  const sent=[];let index=-1;
  return {ctx:'fixture-context',sent,
    chay:async(expr)=>expr.startsWith('JSON.stringify')?JSON.stringify(snapshot):expr.includes('.blur()')?true:order[index%order.length],
    lenh:async(method,args)=>{assert.equal(method,'input.performActions');assert.equal(args.context,'fixture-context');sent.push(args.actions[0].actions);index++;} };
}
test('hook scan dùng snapshot từ trang chứ không kích thước CSS khai báo',async()=>{
  const s=good();s.buttons[1].height=33;const r=await scanUiRedesign(bidi(s,[]));
  assert.equal(r.ok,false);assert.ok(r.errors.includes('target_44px:two'));
});
test('Tab đi đủ12nút, không dừng ở8bước cũ',async()=>{
  const s=good();s.mainButtons=Array.from({length:12},(_,i)=>'b'+i);s.ids=[...s.mainButtons,'status'];
  s.buttons=s.mainButtons.map((id)=>({...s.buttons[0],id}));
  const ff=bidi(s,['unrelated',...s.mainButtons]);const r=await checkMainTab(ff,{snapshot:s});
  assert.equal(r.ok,true);assert.equal(r.seen.length,12);assert.equal(ff.sent.length,13);
});
test('vòngfocus bẫy không tới nút còn thiếu báo fail',async()=>{
  const r=await checkMainTab(bidi(good(),['one','other','one']),{snapshot:good()});
  assert.equal(r.ok,false);assert.deepEqual(r.missing,['two']);assert.equal(r.reason,'focus_cycle_before_all');
});
test('Shift+Tab phát cặp down/up Shift đúng và đi đủ',async()=>{
  const ff=bidi(good(),['two','one']);const r=await checkMainTab(ff,{snapshot:good(),reverse:true});
  assert.equal(r.ok,true);assert.equal(r.direction,'Shift+Tab');
  assert.deepEqual(ff.sent[0].map((k)=>[k.type,k.value]),[['keyDown','\uE008'],['keyDown','\uE004'],['keyUp','\uE004'],['keyUp','\uE008']]);
});
test('nút tạm khóa bỏ qua ở pha này, mở khóa phải tới được ở pha sau',async()=>{
  const s=good();s.buttons[1].disabled=true;
  assert.equal((await checkMainTab(bidi(s,['one']),{snapshot:s})).ok,true);
  s.buttons[1].disabled=false;
  assert.equal((await checkMainTab(bidi(s,['one','one']),{snapshot:s})).ok,false);
});
test('không có nút được phép dùng và hết maxTabs không giả PASS',async()=>{
  const s=good();s.buttons.forEach((b)=>b.disabled=true);
  assert.equal((await checkMainTab(bidi(s,[]),{snapshot:s})).ok,false);
  assert.equal((await checkMainTab(bidi(good(),['one']),{snapshot:good(),maxTabs:1})).ok,false);
  await assert.rejects(checkMainTab(bidi(s,[]),{snapshot:s,maxTabs:0}),/invalid_tab_bound/);
});

function element(id,{text='',label='',width=44,height=44,tag='BUTTON',hidden=false}={}) {
  return {id,tagName:tag,disabled:false,hidden,tabIndex:0,labels:[],parentElement:null,textContent:text,
    getBoundingClientRect:()=>({width,height}),closest:()=>null,querySelectorAll:()=>[],getAttribute:(k)=>k==='aria-label'?label:null,
    cloneNode:()=>({textContent:text,querySelectorAll:()=>[]})};
}
test('hàm serialize chạy trong context không có module/closure, lấy rect/aria thực từ DOM giả',async()=>{
  const button=element('one',{text:'▶',label:'Bắt đầu',width:43}),status=element('status',{text:'Đang nghe',tag:'SPAN'});
  const document={querySelectorAll:(q)=>q==='[id]'?[button,status]:[button],getElementById:(id)=>[button,status].find((e)=>e.id===id)};
  const options={mainButtons:['one'],statusIds:['status']};
  const ff={chay:async(expr)=>runInNewContext(expr,{document,getComputedStyle:()=>({display:'block',visibility:'visible'})})};
  const r=await scanUiRedesign(ff,options);
  assert.equal(r.snapshot.buttons[0].ariaLabel,'Bắt đầu');assert.equal(r.snapshot.buttons[0].iconOnly,true);
  assert.equal(r.snapshot.buttons[0].width,43);assert.equal(r.ok,false);
});
test('probe không coi nút hidden là mục bắt buộc Tab nhưng phải có trong ID',()=>{
  const button=element('one',{text:'Bắt đầu',hidden:true}),status=element('status',{text:'Đang nghe',tag:'SPAN'});
  const document={querySelectorAll:(q)=>q==='[id]'?[button,status]:[button],getElementById:(id)=>[button,status].find((e)=>e.id===id)};
  const s=runInNewContext(`(${inspectUiPage.toString()})(${JSON.stringify({mainButtons:['one'],statusIds:['status']})})`,
    {document,getComputedStyle:()=>({display:'block',visibility:'visible'})});
  assert.equal(s.buttons[0].visible,false);assert.equal(s.ids.includes('one'),true);
});
test('probe không coi opacity0 là chữ/nút đang nhìn thấy',async()=>{
  const button=element('one',{text:'Bắt đầu'}),status=element('status',{text:'Đang nghe',tag:'SPAN'});
  const document={querySelectorAll:(q)=>q==='[id]'?[button,status]:[button],getElementById:(id)=>[button,status].find((e)=>e.id===id)};
  const ff={chay:async(expr)=>runInNewContext(expr,{document,getComputedStyle:(e)=>({display:'block',visibility:'visible',opacity:e.id==='one'?'0':'1'})})};
  const r=await scanUiRedesign(ff,{mainButtons:['one'],statusIds:['status']});assert.equal(r.snapshot.buttons[0].visible,false);assert.equal(r.ok,false);
});
test('chữ con display:none không giả tên/iconlabel cho nút đang hiện',async()=>{
  const button=element('one',{text:'Bắt đầu'}),status=element('status',{text:'Đang nghe',tag:'SPAN'});
  const hiddenChild={hidden:false,matches:()=>false};button.querySelectorAll=()=>[hiddenChild];
  button.cloneNode=()=>{let removed=false;return{querySelectorAll:()=>[{remove:()=>{removed=true;}}],get textContent(){return removed?'':'Bắt đầu';}};};
  const document={querySelectorAll:(q)=>q==='[id]'?[button,status]:[button],getElementById:(id)=>[button,status].find((e)=>e.id===id)};
  const ff={chay:async(expr)=>runInNewContext(expr,{document,getComputedStyle:(e)=>({display:e===hiddenChild?'none':'block',visibility:'visible',opacity:'1'})})};
  const r=await scanUiRedesign(ff,{mainButtons:['one'],statusIds:['status']});
  assert.equal(r.snapshot.buttons[0].iconOnly,true);assert.ok(r.errors.includes('accessible_name:one'));assert.ok(r.errors.includes('icon_aria_label:one'));
});
