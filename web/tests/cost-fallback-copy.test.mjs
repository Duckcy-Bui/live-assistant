import{test}from'node:test';import assert from'node:assert/strict';import{readFileSync}from'node:fs';
import{taoBangTien}from'../cost-table.js';import{GIOI_HAN}from'../gioi-han.js';
function table(){const els={};const rows=[];const body={set textContent(v){rows.length=0;},insertRow(){const tr={dataset:{},insertCell:()=>({dataset:{}})};rows.push(tr);return tr;}};const $=id=>els[id]??=(id==='bt-bang'?{tBodies:[body]}:{});const b=taoBangTien({$});b.datSession('s-fixture');return{b,$,rows};}
test('C11: giải thích dấu dự phòng đúng câu đã chốt, mặc định ẩn',()=>{
 const html=readFileSync(new URL('../index.html',import.meta.url),'utf8');
 assert.match(html,/<p id="bt-du-phong"[^>]*hidden>Yêu cầu của lượt này đã được chuyển sang nguồn trả lời dự phòng\. Điều này chưa xác nhận câu trả lời đã thành công; tiền vẫn nằm trong trần ngày chung\.<\/p>/);
});
test('C11: chỉ hiện khi có dòng thực mang cờ dự phòng, không suy từ tên model/nguồn hoặc chuỗi true',()=>{
 const t=table();for(const last of [null,{turn:1,llm_model:'model-backup',provider:'provider-b'},{turn:1,provider_is_fallback:'true'},{turn:1,provider_is_fallback:false}]){t.b.nhanCost({last});assert.equal(t.$('bt-du-phong').hidden,true);}
 t.b.nhanCost({last:{turn:1,provider_is_fallback:true,total_vnd:7}});assert.equal(t.$('bt-du-phong').hidden,false);
 t.b.nhanCost({last:{turn:1,provider_is_fallback:false}});assert.equal(t.$('bt-du-phong').hidden,true);
});
test('C11: không đổi tổng tiền máy chủ; chú thích theo300dòng hiện chứ không suy mất dòng cũ',()=>{
 const t=table();const rows=Array.from({length:GIOI_HAN.dongTienHienThi+1},(_,i)=>({turn:i+1,provider_is_fallback:i===0,total_vnd:99}));
 t.b.nhanCost({rows,session:12,today:30,day_cap:20000,credit_to_vnd:3250});assert.equal(t.$('bt-du-phong').hidden,true);assert.equal(t.b.anhChup().dongs.length,301);assert.equal(t.b.anhChup().tong.session,12);
 t.b.nhanCost({last:{turn:301,provider_is_fallback:true},session:12,today:30});assert.equal(t.$('bt-du-phong').hidden,false);assert.equal(t.b.anhChup().tong.session,12);
});
