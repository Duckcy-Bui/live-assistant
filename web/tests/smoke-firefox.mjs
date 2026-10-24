// Smoke test trên Firefox thật (headless) qua WebDriver BiDi, không cần thư viện ngoài.
// Dùng chế độ nguồn giả (?nguon=gia): hình lấy từ tests/fixtures, tiếng là âm 220 Hz. Không nối /ws (?ws=0).
// Không đụng màn hình hay micro thật.
//
// Chạy:  node web/tests/smoke-firefox.mjs        (mặc định chạy 35 s)
//        SMOKE_GIAY=70 node web/tests/smoke-firefox.mjs
//        SMOKE_DOI_MOI=500 node web/tests/smoke-firefox.mjs   (màn hình đổi liên tục, đo trường hợp xấu nhất)
import { spawn } from 'node:child_process';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { moFirefox, ngu } from './firefox-bidi.mjs';

const WEB = dirname(dirname(fileURLToPath(import.meta.url)));
const CONG = Number(process.env.SMOKE_CONG || 8777);   // 8771 dành cho /stt qua cáp (L-61, lead 11:05)
const GIAY = Number(process.env.SMOKE_GIAY || 35);
const DOI_MOI = Number(process.env.SMOKE_DOI_MOI || 10000);

const may = spawn('python3', [join(WEB, 'serve.py'), '--port', String(CONG)], { stdio: ['ignore', 'pipe', 'ignore'] });
const ff = await moFirefox();
const { chay, loiTrang } = ff;

let ketQua = 1;
try {
  await ff.mo(`http://127.0.0.1:${CONG}/?nguon=gia&tu_chay=1&ws=0&doi_moi=${DOI_MOI}`);
  await chay('window.__laSanSang.then(() => true)');
  console.log(`Đã bật nguồn giả, chờ ${GIAY} s…`);
  await ngu(GIAY * 1000);
  const sd = JSON.parse(await chay('JSON.stringify(window.__laSoDo())'));
  const { manHinh: m, micro } = sd;

  // Cảnh giả đổi mỗi DOI_MOI ms; con trỏ giả chạy liên tục nhưng không được tính là đổi.
  // Đổi chậm hơn chu kỳ lấy mẫu: mỗi cảnh một khung. Đổi liên tục: một khung mỗi ~4 s (chờ 3 s + 1 nhịp).
  const lienTuc = DOI_MOI < 1000;
  const khungMongDoi = lienTuc ? 1 + Math.floor((GIAY - 1) / 4) : Math.floor((GIAY * 1000) / DOI_MOI) + 1;
  const saiSo = lienTuc ? 2 : 1;
  const kiem = [
    [`khung gửi ${m.soKhungLay} ≈ ${khungMongDoi} (±${saiSo})${lienTuc ? ': đổi liên tục bị chặn trần' : ': con trỏ nguồn giả chạy vòng tròn (chu kỳ ~4,4 s) bị bộ lọc đổi qua lại có chu kỳ bỏ qua (T5.76), không gửi thêm'}`, Math.abs(m.soKhungLay - khungMongDoi) <= saiSo],
    [`số lần lấy mẫu ${m.soMau} ≈ ${GIAY} (±3)`, Math.abs(m.soMau - GIAY) <= 3],
    [`JPEG cạnh dài ≤1280`, m.cacKhung.every((k) => Math.max(k.rong, k.cao) <= 1280)],
    [`JPEG có dữ liệu (tb ${m.jpegByte?.tb} byte)`, (m.jpegByte?.tb ?? 0) > 1000],
    [`micro AudioContext ${micro.tanSoAudioContext} Hz, ${micro.goiMoiGiay} gói/giây ≈ 50 (±3)`, Math.abs(micro.goiMoiGiay - 50) <= 3],
    [`âm thanh nhận ${micro.giayAmThanh} s ≈ ${GIAY} s (±2)`, Math.abs(micro.giayAmThanh - GIAY) <= 2],
    [`có tín hiệu (mức ${micro.dbCuoi} dBFS)`, micro.dbCuoi !== null],
    [`không có lỗi/cảnh báo trong console trang`, loiTrang.length === 0],
  ];
  // S3 / T4.58: tạm dừng đúng nguồn. Tạm dừng một nguồn thì chỉ nguồn đó ngừng, nguồn kia vẫn chạy; rồi cả hai.
  const do3s = async () => {
    await ngu(500);
    const t = JSON.parse(await chay('JSON.stringify(window.__laSoDo())'));
    await ngu(3000);
    const x = JSON.parse(await chay('JSON.stringify(window.__laSoDo())'));
    return { mau: [t.manHinh.soMau, x.manHinh.soMau], goi: [t.micro.soGoi20ms, x.micro.soGoi20ms] };
  };
  const bam = (id) => chay(`document.getElementById('${id}').click(); true`);
  await bam('btn-tam-nhin');                                   // chỉ tạm dừng nhìn
  const n = await do3s();
  kiem.push(
    [`chỉ tạm dừng nhìn: lấy mẫu đứng yên (${n.mau.join(' → ')})`, n.mau[1] === n.mau[0]],
    [`chỉ tạm dừng nhìn: micro vẫn gửi (${n.goi.join(' → ')}, mong ≈150 gói/3 s)`, n.goi[1] - n.goi[0] >= 120],
  );
  await bam('btn-tam-nhin'); await bam('btn-tam-nghe');        // tiếp tục nhìn, chỉ tạm dừng nghe
  const g = await do3s();
  kiem.push(
    [`chỉ tạm dừng nghe: số gói đứng yên (${g.goi.join(' → ')})`, g.goi[1] === g.goi[0]],
    [`chỉ tạm dừng nghe: vẫn lấy mẫu hình (${g.mau.join(' → ')}, mong ≈3 lần/3 s)`, g.mau[1] - g.mau[0] >= 2],
  );
  await bam('btn-tam-nhin');                                   // cả hai
  const ca = await do3s();
  kiem.push(
    [`tạm dừng nhìn: số lần lấy mẫu đứng yên (${ca.mau.join(' → ')})`, ca.mau[1] === ca.mau[0]],
    [`tạm dừng nghe: số gói đứng yên (${ca.goi.join(' → ')})`, ca.goi[1] === ca.goi[0]],
  );
  // T5.21: nguồn giả không vẽ con trỏ (?con_tro=0) → "Chưa thấy con trỏ…"; có con trỏ → "Phát hiện chuyển động giống con trỏ…"
  await chay("document.getElementById('btn-tam-nhin').click(); true");
  await chay("document.getElementById('btn-kiem-con-tro').click(); true");
  await ngu(5800);
  kiem.push([`kiểm con trỏ (nguồn có con trỏ): ${await chay("document.getElementById('con-tro-chu').textContent")}`,
    (await chay("document.getElementById('con-tro-chu').textContent")).startsWith('Phát hiện chuyển động giống con trỏ.')]);
  await ff.mo(`http://127.0.0.1:${CONG}/?nguon=gia&tu_chay=1&ws=0&doi_moi=600000&con_tro=0`);
  await chay('window.__laSanSang.then(() => true)');
  await ngu(1500);
  await chay("document.getElementById('btn-kiem-con-tro').click(); true");
  await ngu(5800);
  const ctKhong = await chay("document.getElementById('con-tro-chu').textContent");
  kiem.push([`kiểm con trỏ (nguồn không có con trỏ): ${ctKhong}`, ctKhong.startsWith('Chưa thấy con trỏ trong hình.')]);
  for (const [ten, dat] of kiem) console.log(`${dat ? 'ĐẠT ' : 'HỎNG'}  ${ten}`);
  if (loiTrang.length) console.log(loiTrang.join('\n'));
  console.log(JSON.stringify({ trinhDuyet: sd.trinhDuyet, giayChay: sd.giayChay, manHinh: { ...m, cacKhung: m.cacKhung }, micro }, null, 2));
  ketQua = kiem.every(([, dat]) => dat) ? 0 : 1;
} catch (e) {
  console.error(e);
} finally {
  await ff.dong();
  may.kill();
}
process.exitCode = ketQua;
