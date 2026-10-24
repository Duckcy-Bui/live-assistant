# Review màn ảnh mẫu A4 d1820e2

Lead11:47; pin **d1820e209fc9586fe0e78a67d90028bf9930b90b**, nền dd55e06.
**ĐẠT phần ảnh/đích mạng/quyền/log không nội dung; còn P2 bằng chứng snapshot khung.**
Không khẳng định request đã mang đúng ảnh từ dòng log hiện tại. Đã báo lead và
frontend ngay khi đọc nguồn; frontend11:53 nhận sửa snapshot JPEG+mốc cùng đối tượng.

## Bằng chứng QA

- Git archive android vào cây QA mới; clean assembleDebug/testDebugUnitTest/
  lintDebug offline/JDK21/max-workers2: **262PASS,0fail-error-skip;62s**.
  Lint **0lỗi/9cảnh báo** (có khóa hướng), không lấy số263 của nhánh mới làm QA.
- APK **23.455.121byte**, SHA256
  `11b7201af58985af07bb77ef7a6852d3100cd8ad66ad198d0a50910045653ad3`.
  aapt2: **7 quyền**, giống nguyên byte baseline. Không cài.
- **14/14 ảnh** đúng SHA hằng BoAnhA4, byte giống `3c35b5a:tests/fixtures/g2`,
  đúng14file/không thừa; kiểm lại bytes trong APK cũng trùng source assets.
  Đủ15mã theo rubric, L01 dùng lại general01, L04 limit-black. Hàm dungSha
  từ chối ảnh sai/không có trong bảng; test sửa byte/đổi ID ảnh đạt.
- Viewer chỉ đọc assets/a4 theo bảng đóng cứng, không lấy URI/path từ intent,
  không đọc Gallery hay dữ liệu người dùng. Activity exported là launcher có
  nhãn/taskAffinity riêng theo yêu cầu, không thêm đường mở dữ liệu từ ngoài.
  Ngang/fullscreen/FIT_CENTER, không chữ hỏi/đáp án hay nút có tên che ảnh.
- Không có URL/Socket mới trong diff. Vẫn ShopMessagesClient HTTPS và KetNoiWs
  loopback đã review; manifest thêm activity, không thêm permission/NSC.
- Log LA-A3 chỉ ca/ảnh từ bảng/SHA12ký tự, cờ có ảnh, ID lượt và số thời gian;
  không JPEG/base64, OCR/chữ màn hình, câu hỏi/đáp án hay key. NguonShop gọi
  moTaKhung production từ PhienChung với các giá trị đóng cứng/đồng hồ.

## Điểm còn mở

**F1 — P2, source-only, `phien/NguonShop.kt:96–99`,
`phien/PhienChung.kt:138–145`, `chup/ChupManHinhService.kt:182–183`:**
NguonShop lấy JPEG bằng layKhung rồi metadata callback đọc khungMoiLuc riêng.
Producer có thể cập nhật giữa hai lần đọc: request giữ byteA nhưng log dùng
mốcB, tạo khung_sau_doi_anh_ms không âm dù byteA cũ. Trong service, bytes/mốc
cũng là hai trường volatile riêng, không snapshot atomic. Đây là phân tích
interleaving từ nguồn, **chưa tái hiện capture trên A06**, không gọi là runtime FAIL.
Cần một snapshot bytes+mốc được chọn cùng nhau, metadata của đúng snapshot đó;
không dùng timestamp mới nhất thay timestamp byte đã chọn.

**F2 — P3 về ý nghĩa mốc, source-only, `xemanh/XemAnhActivity.kt:88–91`:**
`anh.post` xếp runnable, không phải bằng chứng frame đã vẽ xong/đã được capture.
Chú thích “sau khi khung kế tiếp đã vẽ” mạnh hơn điều mã chứng minh. Mốc acquisition
không đủ chứng minh đúng pixel/ảnh; cần mô tả đúng ranh giới hoặc dùng callback
frame phù hợp, vẫn giữ bước kiểm request/setup trên máy. Thiếu bằng chứng L04
không được dùng log≥0 để tự cộng PASS ảnh đen.

## Giới hạn và bước tiếp

[JSON bằng chứng](results/ANDROID-A4-VIEWER-REVIEW.json) ghim archive/build/APK,
262test và14SHA. Raw trong `.scratch/android-a4-view-d1820e2`, tiến trình đã xong.
Không adb/API/GET/key/GPU/cổng/thiết bị. Xoay màn hình, ảnh L04 thực sự tới model,
khung nổi có bị chụp, một-app đúng task và âm thật đều **UNRUN**.

Frontend đã có nền mới bf5a047/6e4c5ce ghép sửa filesDir79c5230; chưa lấy APK/SHA
hoặc test của nền đó thành bằng chứng QA cho d1820e2. Chờ hash sửa snapshot rồi
kiểm delta trên đúng nền ghép. Không merge peer/main, không sửa code owner.
