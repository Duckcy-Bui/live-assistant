import{test}from'node:test';import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
import{loaiNguon}from'../share-warn.js';
const app=readFileSync(new URL('../app.js',import.meta.url),'utf8');const html=readFileSync(new URL('../index.html',import.meta.url),'utf8');
function part(a,b){const i=app.indexOf(a),j=app.indexOf(b,i);assert.ok(i>=0&&j>i);return app.slice(i,j);}
const buttons=part('function capNhatNut()','// Phiên và giữ máy thức');
function page(){const els={};return{$:id=>els[id]??={},els,phien:'active',mh:{stream:{},tamNhin:false,tenNguon:'Tên mẫu'},mc:{stream:{},tamNghe:false},kiemCT:{dangChay:false},veNghe(){},veDai(){},vePhien(){},veXuLy(){},nguonNho:{phat(){}}};}
test('C06: loại nguồn từ metadata; tiêu đề cửa sổ không đoán loại; giữ pause/off',()=>{
 for(const[settings,expected]of [[{displaySurface:'window'},'Cửa sổ: Tên mẫu'],[{displaySurface:'monitor'},'Toàn màn hình: Tên mẫu'],[{mediaSource:'browser'},'Tab trình duyệt: Tên mẫu'],[{mediaSource:'screen'},'Đang chia sẻ — chưa rõ kiểu nguồn'],[{},'Đang chia sẻ — chưa rõ kiểu nguồn']]){
  const c=page();c.mh.nguon=loaiNguon(settings);vm.createContext(c);vm.runInContext(buttons,c);c.capNhatNut();assert.equal(c.els['den-nhin'].textContent,expected);
  c.mh.tamNhin=true;c.capNhatNut();assert.equal(c.els['den-nhin'].textContent,'Đã tạm dừng nhìn');c.mh.stream=null;c.capNhatNut();assert.equal(c.els['den-nhin'].textContent,'Chưa chia sẻ cửa sổ');
 }
});
test('C07: thẻ Hồ sơ việc có ID riêng; thay lựa chọn chỉ gửi yêu cầu, ACK mới đổi tên',()=>{
 assert.match(html,/<b>Hồ sơ việc<\/b>\s*<span id="den-ho-so">–<\/span>/);
 const c=page();c.$('den-ho-so').textContent='Chung';const sends=[];c.ketNoi={guiJson:m=>sends.push(m)};c.ghiNho={doiHoSoHoiThoai(){}};c.thongBao=()=>{};
 vm.createContext(c);vm.runInContext(part("$('ho-so').onchange =", "$('btn-quan-sat').onclick"),c);
 c.$('ho-so').onchange({target:{value:'code'}});assert.equal(c.$('den-ho-so').textContent,'Chung');assert.equal(sends[0].id,'code');
 c.m={id:'code',name:'Code'};vm.runInContext(`switch('profile'){${part("case 'profile':","case 'history':")}}`,c);assert.equal(c.$('den-ho-so').textContent,'Code');
 const welcome=part("case 'welcome': {","case 'state':");assert.ok(welcome.includes("hoSoDaXacNhan = m.profile?.name ?? null") && welcome.includes("$('den-ho-so').textContent = hoSoDaXacNhan ?? '–'"));
});
test('C07: mini chỉ lấy tên hồ sơ đã ACK, không lấy ô chọn còn chờ',()=>{
 const c=page();c.$('den-ho-so').textContent='Chung';c.$('ho-so').selectedOptions=[{text:'Code chưa ACK'}];c.$('tai-nghe').checked=true;
 Object.assign(c,{chiPhiCuoi:null,ketNoi:{sanSang:true},cho:{turn:null},nho:{noiChen:false,cau:null},dangPhatMau:false,luotMau:null,trangThaiXuLy:'idle',trangThaiNhin:()=> 'off',chuModel:()=> 'Model mẫu',caiDat:{modelDangDung:()=>null,tenModel:()=>''},modelCuoi:null,mucTranHienTai:()=>null});
 vm.createContext(c);vm.runInContext(part('function trangThaiNho()','\nnguonNho = taoNguon'),c);c.hoSoDaXacNhan='Chung';assert.equal(c.trangThaiNho().ho_so,'Chung');c.hoSoDaXacNhan='Code';assert.equal(c.trangThaiNho().ho_so,'Code');c.hoSoDaXacNhan=null;assert.equal(c.trangThaiNho().ho_so,null);
});
