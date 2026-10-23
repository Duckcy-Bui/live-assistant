// C03: chạy chính vòng phục hồi và hàm chọn chữ của app trong VM, không thiết bị/timer thật/DOM/WS.
import {test} from 'node:test';import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';import vm from 'node:vm';
const source=readFileSync(new URL('../app.js',import.meta.url),'utf8');
const between=(a,b)=>{const start=source.indexOf(a);assert.ok(start>=0);const end=source.indexOf(b,start);assert.ok(end>start);return source.slice(start,end);};
const code=between('let lanMoLaiMic = 0;','\nfunction tatMicro()')+'\n'+between('function veNghe()','// T5.91 M3:')+'\n'+between('function moTaDai()','\nfunction veDai()');
const TRY='Đang thử mở lại; phiên vẫn bật.';
const STOP='Chưa mở lại được micro. Kiểm tra micro rồi bấm Dừng phiên và Bắt đầu để thử lại.';
function fixture({fail=20,paused=false,partial=false,stopAt=null}={}){
 const nodes={},views=[],waits=[];let attempts=0;
 const c={phien:'active',mc:{stream:{},tamNghe:paused,soGoi:1},ketNoi:{sanSang:true},tinhNang:{barge_in:true},cho:{turn:null},nho:{noiChen:false},trangThaiXuLy:'idle',dangPhatMau:false,
  $:id=>nodes[id]??=( {textContent:''}),mucTranHienTai:()=>null,chuSoGiay:()=>5,
  nhatKy(){},thongBao(){},cauLoiMicro:()=>'',nguonNho:{phat(){}},
  setTimeout(fn,ms){waits.push(ms);if(stopAt===attempts)c.phien='stopped';queueMicrotask(fn);},
  tatMicro(){c.mc.stream=null;},datTamNghe(on){c.mc.tamNghe=on;},
  async batMicro(){attempts++;if(partial)c.mc.stream={partial:true};if(attempts<=fail)throw Error('fixture');c.mc.stream={};c.mc.tamNghe=false;},
  capNhatNut(){c.veNghe();c.veDai();},veDai(){views.push(c.moTaDai());}};
 vm.createContext(c);vm.runInContext(code,c);
 return{c,nodes,views,waits,get attempts(){return attempts;}};
}
test('20 lần lỗi: ngừng thử, không còn hứa đang thử; vẫn bật phiên và không đổi thành tạm dừng',async()=>{
 const f=fixture();const done=f.c.micBiDong();assert.equal(f.views[0].moTa,TRY);await done;
 assert.equal(f.attempts,20);assert.equal(f.waits.length,19);assert.ok(f.waits.every(ms=>ms===3000));
 assert.equal(f.c.phien,'active');assert.equal(f.c.mc.tamNghe,false);assert.equal(f.nodes['den-nghe'].textContent,'Micro chưa sẵn sàng');
 assert.equal(f.c.moTaDai().moTa,STOP);assert.equal(f.views.at(-1).moTa,STOP);
});
test('phục hồi thành công trước trần: hết lời thử lại, trả trạng thái nghe',async()=>{
 const f=fixture({fail:2});await f.c.micBiDong();assert.equal(f.attempts,3);assert.equal(f.waits.length,2);assert.equal(f.nodes['den-nghe'].textContent,'Đang nghe');assert.equal(f.c.moTaDai().tieuDe,'Đang nghe');
});
test('mở lỗi sau khi có stream: đóng stream dở, không mời nói',async()=>{
 const f=fixture({partial:true});await f.c.micBiDong();assert.equal(f.c.mc.stream,null);assert.ok(f.views.every(v=>v.tieuDe==='Micro chưa sẵn sàng.'));assert.equal(f.c.moTaDai().moTa,STOP);
});
test('người dùng đã tạm dừng: giữ lựa chọn đó khi phục hồi, không gán thiếu micro là tạm dừng',async()=>{
 const f=fixture({fail:1,paused:true});await f.c.micBiDong();assert.equal(f.attempts,2);assert.equal(f.nodes['den-nghe'].textContent,'Đã tạm dừng nghe');assert.equal(f.c.moTaDai().tieuDe,'Đã tạm dừng nghe');
});
test('Dừng phiên trong khi chờ: không mở lần tiếp, dải không hứa phiên còn bật',async()=>{
 const f=fixture({stopAt:1});await f.c.micBiDong();assert.equal(f.attempts,1);assert.equal(f.c.phien,'stopped');assert.equal(f.c.moTaDai(),null);
});
test('phiên mới sau lần hết thử: được phục hồi lại, không mắc số đếm20 cũ',async()=>{
 const f=fixture();await f.c.micBiDong();assert.equal(f.attempts,20);f.c.mc.stream={};await f.c.micBiDong();assert.equal(f.attempts,21);assert.equal(f.c.moTaDai().tieuDe,'Đang nghe');
});
