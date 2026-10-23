import{test}from'node:test';import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const app=readFileSync(new URL('../app.js',import.meta.url),'utf8');
const start=app.indexOf('const lyDoPip =');const end=app.indexOf("window.addEventListener('pagehide'",start);assert.ok(start>=0&&end>start);const code=app.slice(start,end);
async function run(h){const nodes={},logs=[],warnings=[];const c={MA_TRANG:'fixture',thuGon:null,CHU_MINI:{khongMoDuoc:'Chưa mở được cửa sổ thu gọn.'},$:id=>nodes[id]??={},nhatKy:x=>logs.push(x),thongBao:x=>warnings.push(x),moThuGon:async()=>h};vm.createContext(c);vm.runInContext(code,c);await nodes['btn-thu-gon'].onclick();return{logs,warnings,c};}
test('C09: Nhật ký dịch loại khung/lý do, không lộ tên lỗi hoặc chi tiết nạp',async()=>{
 for(const[raw,copy]of [['unsupported','trình duyệt không hỗ trợ'],['NotAllowedError','chưa cho phép'],['het_gio','chưa nạp được'],['nap: PRIVATE-DETAIL','chưa nạp được'],['OtherPrivateError','chưa nạp được'],['dong_khi_nap','đã đóng khi đang nạp']]){
  const r=await run({kieu:'popup',loiPip:raw});assert.deepEqual(r.logs,[`Thu gọn: cửa sổ nhỏ dự phòng (khung nổi ${copy}).`]);assert.ok(!r.logs.join().includes(raw));
 }
});
test('C09: PiP bình thường và đóng lúc nạp có chữ đúng, không giữ handle đã đóng',async()=>{
 assert.deepEqual((await run({kieu:'pip',loiPip:null})).logs,['Thu gọn: khung nổi.']);
 const r=await run({kieu:'pip',daDong:true});assert.deepEqual(r.logs,['Thu gọn: khung nổi, đã đóng khi đang nạp.']);assert.equal(r.c.thuGon,null);
 // đúng cặp mini-bridge trả khi đóng lúc nạp: không lặp "đã đóng khi đang nạp"
 assert.deepEqual((await run({kieu:'pip',loiPip:'dong_khi_nap',daDong:true})).logs,['Thu gọn: khung nổi, đã đóng khi đang nạp.']);
});
test('C09: không mở được vẫn nhắc câu chung, không đoán lỗi',async()=>{const r=await run(null);assert.deepEqual(r.logs,[]);assert.deepEqual(r.warnings,['Chưa mở được cửa sổ thu gọn.']);});
