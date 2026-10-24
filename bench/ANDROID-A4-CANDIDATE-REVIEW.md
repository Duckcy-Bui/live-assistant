# Review ứng viên APK A4

**ĐẠT source/JVM cho `997188ae529df90a45f6d383bb765831b74acdcb`.**
Chuỗi review: main `53bb1e27223dd90ce775eab95ff19cdd94e188f2` →
`30bb636563404719e8f115feb49de0db1a3809c8` (mốc dba1bcc) →
`7a4e3526cae71032b2796524a27b0403788f8941` (mốc chữ cuối) →
`96a45e26bac4a35fa7b5851311b696d71362809e` (GUID) → `997188a` (kiểm bắt tay).
Không cài APK, không nhận số chạy trên A06 của bản khác làm nghiệm thu bản này.

## Giải xung đột và mốc lượt

`DieuPhien.khiNghe` giữ cả hai nhánh: xoá doanDangNghe/tamDangNghe khi
DUNG/TAM_DUNG/LOI và ghi nghe_lai khi NGHE sau kết thúc lượt. Trạng thái UI
pending được xoá khi chốt; log nghe_lai đúng một lần mỗi lượt đã kết thúc.

`chuNhanCuoi` đóng dấu trước `bocBo.nghe?.invoke(e)`, nên Xong/Doan chứa
“xong” chốt ngay vẫn ghi đúng thời điểm sự kiện đó. Probe QA dùng đồng hồ giả:
chốt tại10500ms thì chu_nhan_cuoi_ms=10500; lượt tiếp không có chữ mới giữ `-`.
Mốc không chứa chữ nhận dạng; log sentinel không xuất hiện trong bằng chứng.
`chu_nhan_cuoi_ms` là callback nhận chữ, không phải hết tiếng thật.

Mỗi lượt có một dòng moc khi xong/hủy/dừng/lỗi, mốc chưa có là `-`.
`am_dau_cb_ms` là callback TTS, không phải âm loa vật lý. Đồng hồ đơn điệu
lấy elapsedRealtime; tuong_chot_ms là epoch, không tự chứng minh đã căn clock.
Diff mốc không đổi format của dba1bcc. Mốc gui_ms ở NguonShop là trước start
sau lấy/so khung, không phải timestamp gói HTTP lên dây.

## Khớp đầu vào tool A4

Tool tại `449d892814a59f39f0b9aea9616a1d147c810f2e` đọc **JSON chuẩn hoá**,
không có CLI nhập logcat thô. Cần người vận hành ghép đúng run/SID/lượt/attempt,
không suy theo thứ tự sau restart; dòng moc tự nó không có SID. Dùng yeu_cau
trên dòng khung để nối request/ledger; request của NguonShop là SID-lượt.

- chot_ms → timing.turn_final_ms; am_dau_cb_ms → tts_on_start_ms; `-` → null.
- khung.seq/yeu_cau → frame_evidence.seq/request_id; các điểm pixel và
  khung_sau_doi_anh_ms giữ nguyên; SID/turn/attempt do bảng chạy xác nhận.
- 15 tên ảnh trong BoAnhA4 khớp FRAME_IMAGES của tool. Body khung lấy đúng
  snapshot JPEG/mốc/seq; owner test trong bộ301 kiểm ảnh gửi và log khi producer
  đổi khung xen giữa. Probe QA riêng dùng body formatter thật với điểm pixel giả;
  prefix request dựng theo schema đã kiểm, không gọi NguonShop/Shop từ probe đó.
- Probe JSON dùng log số JVM giả: callback150ms + hiệu chỉnh100±10ms + sai số
  lượt5ms → 250ms, biên235–265, PASS/ESTIMATED; không suy âm vật lý.
  Mất callback giữ UNASSESSED/null, không điền0. Cổng ảnh57ms vẫn nhận khi đủ
  nearest/hoa/gap/khop theo chốt lead22:23.

Đây là bằng chứng tên trường và phép chuẩn hoá; người vận hành vẫn phải ghim
nguồn và xác nhận dữ liệu thật. Chưa có hiệu chỉnh callback→loa trên A06/APK/
giọng/route này. Chấm độ trễ thật giữ UNASSESSED tới khi đủ chứng cứ đó hoặc
physical_audio; không lấy fixture callback làm số nghiệm thu.

## Mạng, tiền và bắt tay

So với nền53bb1e27, brain/ledger/giá/quỹ/Keystore/manifest/NSC/Gradle không đổi.
NguonShop chỉ thêm clock và log yeu_cau/gui_ms; tham số call, giữ chỗ, đọc key,
drain/settle không đổi. Không thêm đích mạng hoặc quyền.

Thay đổi mạng có chủ đích: GUID sửa về giá trị đã chốt của WS; sau đó phản hồi
bắt tay được kiểm trước khi trả kênh. Kiểm đúng HTTP/1.1/mã ba chữ số, Upgrade
đúng một websocket, token Connection upgrade, Accept duy nhất khớp nonce;
từ chối extension/protocol không yêu cầu và dòng header hỏng. Header mixed-case
và danh sách token hợp lệ vẫn nhận. Hỏng thì đóng socket bằng đường catch cũ,
chỉ trả mã lỗi, không in header/token. Host/port/path/request/frame giữ nguyên.

Điểm thiếu header đã được voice ghi nhận22:38 trên96a45e2 được khép trong
997188a bằng source và fixture chạy tại QA:13ca bắt tay, nonce/vector mẫu,
case thuần parser và5ca WS cũ nằm trong bộ301. Không nhận đây là kiểm kê hết
mọi biến thể giao thức hoặc bằng chứng kết nối A06 thật.

## Bằng chứng QA

Archive sạch bằng git archive từng pin Android, không sửa worktree peer.
JDK21, CUDA_VISIBLE_DEVICES rỗng, Gradle offline/max-workers2:

```sh
./gradlew --offline --no-daemon --max-workers=2 clean assembleDebug testDebugUnitTest lintDebug
```

Ứng viên cuối997188a: **301 PASS/0fail/error/skip,44s**, lint0 lỗi/9 cảnh báo.
APK23.504.273 byte, SHA256
`7d288a6d8030cf65af5551420ea67268fad8b951cef3d5b4adb36765cc993986`, khớp frontend.
Các unit HTTP/WS dùng server giả loopback/cổng tạm; không Shop/key thật/cổng dịch
vụ team. Không API trả tiền/adb/A06/GPU/Firefox.

Sau khi hash APK, chép `tests/fixtures/a4-candidate-review/QaA4CandidateReviewTest.kt`
vào archive và chạy focused `--tests '*QaA4CandidateReviewTest'`:3 PASS/7s.
Không nói cả bộ304 đã chạy. Fixture public chứa log số thật do JVM giả tạo,
không dữ liệu cá nhân/ảnh hay âm thanh owner.
`tests/test_android_a4_candidate_log.py`:3 PASS/0,02s dưới audit chặn hai key thật,
socket/DNS/Popen; kiểm chuẩn hoá bằng fixture. Không thay parser production.
Thời gian/SHA log và kết quả từng pin trong JSON báo cáo kèm theo.

Các build trung gian được giữ đúng pin:7a4e352=285PASS57s/APK35264115…;
96a45e2=286PASS44s/APK3fb03400…. Kết luận trên997188a, không cộng số test
trung gian thành một lượt chạy. Nhánh tool sạch la-qa-a4-clean vẫn ở449d8928;
report/test review ở nhánh la-qa-a4-apk-review, không gộp code Android vào QA.
