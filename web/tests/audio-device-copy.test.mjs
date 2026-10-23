import{test}from'node:test';import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const app=readFileSync(new URL('../app.js',import.meta.url),'utf8');
function part(a,b){const i=app.indexOf(a),j=app.indexOf(b,i);assert.ok(i>=0&&j>i);return app.slice(i,j);}
function page(){const els={},log=[],sent=[];const c={$:id=>els[id]??={},nhatKy:x=>log.push(x),tinhNang:{barge_in:false,keep:'fixture'},ketNoi:{guiJson:m=>sent.push(m)},veXuLy(){}};vm.createContext(c);return{c,els,log,sent};}
for(const[headphones,barge_in,text]of [[true,true,'Đang dùng tai nghe: cho phép nói chen.'],[true,false,'Đang dùng tai nghe; nói chen chưa sẵn sàng.'],[false,false,'Dùng loa: không nghe khi trợ lý đang nói.'],[false,true,'Đang dùng loa; máy chủ cho phép nói chen.']]){
 test(`C12 ACK headphones=${headphones}, barge_in=${barge_in}`,()=>{const f=page();f.c.m={headphones,barge_in};vm.runInContext(`switch('audio_device'){${part("case 'audio_device':","case 'cost':")}}`,f.c);assert.deepEqual(f.log,[text]);assert.equal(f.els['tai-nghe'].checked,headphones);assert.equal(f.c.tinhNang.barge_in,barge_in);assert.equal(f.c.tinhNang.keep,'fixture');});
}
test('C12: thay ô chỉ ghi đã yêu cầu/chờ, không tuyên bố áp dụng trước ACK',()=>{
 for(const checked of [true,false]){const f=page();vm.runInContext(part("$('tai-nghe').onchange =", "$('btn-gui-ngay-luot').onclick"),f.c);f.els['tai-nghe'].onchange({target:{checked}});assert.equal(f.sent.length,1);assert.equal(f.sent[0].headphones,checked);assert.equal(f.c.tinhNang.barge_in,false);assert.match(f.log[0],/^Đã yêu cầu dùng /);assert.match(f.log[0],/chờ/);assert.ok(!f.log[0].startsWith('Đang dùng'));}
});
