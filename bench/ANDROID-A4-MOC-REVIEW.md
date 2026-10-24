# Review mốc A4 trên Android

Pin **dba1bcc80363229ad98e3a6d460286dd784e6ede** (la-android-a4-moc).
**ĐẠT source/JVM/build; các mốc callback không tự thành âm vật lý.**

- Mỗi lượt MocLuot giữ mốc đơn điệu tại đầu lượt, chữ đầu, đoạn giao TTS
  đầu, CoAm callback đầu, kết thúc. ghiMoc lấy rồi xóa tham chiếu trước
  doc.huy/callback hoàn tất nên không ghi đôi khi hủy/dừng. Callback khác
  lượt bị chặn theo luot/doc; mốc chưa có dùng `-`, không0 giả.
- chot_ms→turn_final_ms, am_dau_cb_ms→tts_on_start_ms. tuong_chot_ms là
  mẫu epoch phụ để căn thiết bị ngoài; **không tự chứng minh hai đồng hồ
  đồng bộ**. chu_nhan_cuoi_ms là callback nhận chữ, không speech_end.
- nghe_lai chỉ lần NGHE đầu sau khi đã ghi lượt kết thúc. Đây là state nghe
  lại, chưa phải mẫu âm micro đầu tiên. yeu_cau/gui_ms trên khung từ cùng
  lượt/request NguonShop, mốc gui trước start sau so khung, không mốc POST
  thực đã tới shop. Các loại mốc được giữ riêng, không thay nghĩa cho đẹp số.
- Log chỉ số, mẫu/dừng/lý do từ cổng có sẵn và request id; không có text/JPEG/
  key. moc không có SID trực tiếp: phải join yeu_cau và mapping của đúng buổi/
  tiến trình; turn trùng hoặc thiếu request thì chưa đủ bằng chứng, không
  đoán thứ tự qua reboot/phiên.
- Diff5file quanh điều phối/nguồn/mốc và test; không đổi brain/tiền/manifest/
  quyền/NSC/giọng. Đây là nhánh A4, không thay bảnA3bafdefc đã review riêng.

## Bằng chứng QA

Archive sạch, offline/JDK21/max-workers2: `clean assembleDebug
testDebugUnitTest lintDebug` **274PASS,0fail/error/skip,43s**, lint0lỗi/9warn.
Bao gồm ownertest mocLuotDuMocVaMotDongMoiLuot/ngheLaiSauLuotGhiMotLan
và NguonShop request/gui; QA thực chạy cả bộ, không lấy số báo cáo owner.
APK23.487.889byte SHA256
`723a1c8f8eeb369d3411b7b91bdf3f230646a46382bc1484ddddb898aa89420d`,
khớp frontend. Không adb/cài/API/GPU/key/thu âm hay loa thật.
[JSON bằng chứng](results/ANDROID-A4-MOC-REVIEW.json); raw
`.scratch/qa-a4-moc-dba1bcc/qa-build.log`.

## Phần ngoài app

Còn thiếu first_audible_ms vật lý. Theo lead21:37, parser hỗ trợ
calibrated_callback với đúngA06/APK/giọng/route, correction/uncertainty và
nhãnESTIMATED, chỉ PASS khi biên trên≤6s; vượt giao biên thì UNASSESSED.
Hiệu chỉnh0đ chỉ thực hiện khi có đồng ý/slot; source/JVM không thay bằng
chứng hiệu chỉnh hoặc âm nghe thật. physical_audio vẫn ưu tiên.
