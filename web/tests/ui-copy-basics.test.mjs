import {test}from'node:test';import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
import{phanTram,nhacMucThu}from'../mic-level.js';
const html=readFileSync(new URL('../index.html',import.meta.url),'utf8');
const app=readFileSync(new URL('../app.js',import.meta.url),'utf8');
test('C05: Gửi ngay nhắc nói tách riêng và giữ hướng dẫn bàn phím',()=>{
 const tag=html.match(/<button\b[^>]*id="btn-gui-ngay-luot"[^>]*>/)?.[0];assert.ok(tag);
 assert.ok(tag.includes('bấm vào chỗ trống trên trang rồi nhấn Enter/Space.'));
 assert.ok(tag.includes('Ngừng một nhịp rồi nói rõ “Xong.” hoặc “Hết.”, sau đó im; nếu chưa thấy gửi thì bấm Gửi ngay.'));
});
test('C08: hướng người dùng xem model thực tế, không hứa metadata luôn có',()=>{
 assert.ok(html.includes('Xem model thực tế của lượt trong bảng Chi phí từng lượt.'));
 assert.ok(!html.includes('Model được báo đúng ở mỗi câu trả lời.'));
});
test('C13: tin mức thu và Nhật ký cùng số35,5%; không làm tròn thành36%',()=>{
 const start=app.indexOf("case 'mic_level': {");const body=app.slice(start,app.indexOf("case 'trial_result':",start));assert.ok(start>=0);
 const elements={},log=[];const m={volume:0.355,muted:false,expected:0.5,ok:false};
 vm.runInNewContext(`switch(m.type || 'mic_level'){${body}}`,{m,dem:{},nhacMucThu,phanTram,$:id=>elements[id]??={},nhatKy:x=>log.push(x)});
 assert.equal(phanTram(0.355),'35,5');assert.ok(elements['muc-thu-chu'].textContent.includes('35,5%'));
 assert.deepEqual(log,['Mức thu micro: 35,5%.']);
});
