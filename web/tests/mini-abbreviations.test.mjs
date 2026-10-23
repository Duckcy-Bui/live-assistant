import{test}from'node:test';import assert from'node:assert/strict';
import{cauDau,catCau,chuanTrangThai}from'../mini-bridge.js';
test('C10: TP. HCM và viết tắt thường gặp không cắt câu đầu quá sớm',()=>{
 for(const[first,next]of [['Bạn chọn TP. HCM ở dòng đầu.','Rồi bấm Lưu.'],['Bạn mở mục Q. 1 trong bảng.','Không phải câu này.'],['Gửi TS. An kiểm tra.','Rồi chờ.'],['Xem vd. trong dòng hai.','Câu khác.'],['Giữ v.v. ở trong câu.','Không đọc câu này.']])assert.equal(cauDau(first+' '+next),first);
});
test('C10: không đoán mọi chữ hoa đơn, giữ quy tắc kết câu cũ/ngoặc/số thập phân',()=>{
 for(const[text,first]of [['A. B.','A.'],['Chọn dòng X. Sau đó bấm Lưu.','Chọn dòng X.'],['“Đã lưu.” Câu khác.','“Đã lưu.”'],['Chờ 3.5 giây! Rồi thử.','Chờ 3.5 giây!'],['Bạn chọn TP. HCM ở dòng đầu! Sau đó chờ.','Bạn chọn TP. HCM ở dòng đầu!']])assert.equal(cauDau(text),first);
});
test('C10: chữ câu đầu giữ nguyên, giới hạn160 và nhãn ngắt riêng qua chuẩn hóa',()=>{
 const text='Bạn chọn TP. HCM ở dòng đầu. KHÔNG GỬI CÂU SAU.';assert.equal(chuanTrangThai({cau:{text,interrupted:true}}).cau.text,'Bạn chọn TP. HCM ở dòng đầu.');
 assert.equal(catCau({text,interrupted:true}),'Bạn chọn TP. HCM ở dòng đầu. (bị ngắt)');
 const long='Bạn chọn TP. HCM '+('mẫu '.repeat(100));const c=chuanTrangThai({cau:{text:long,interrupted:true}}).cau;assert.ok(c.text.length<=160);assert.ok(c.text.endsWith('…'));assert.equal(c.interrupted,true);
});
