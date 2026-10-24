# Lượt máy sáng 24/10: A2 giọng + A3 phiên trên Galaxy A06

la-frontend, theo lead 23:55. Áp dụng L-59: chỉ app `vn.live.assistant*` cài từ commit có hash; không đọc dữ liệu cá nhân hay app khác; ghi mỗi lần cài vào `status/`; **một agent dùng máy một lúc**, xin lead trước mỗi lần `adb install` hoặc chạy. Không `screencap`, không đọc nội dung khung hình, logcat chỉ lọc tag của app (`LA-A2`, `LA-A3`).

Tất cả lệnh chạy từ thư mục `android/` của worktree `la-android-a3-ui`:

```bash
export ANDROID_HOME=$HOME/Android/Sdk JAVA_HOME=$HOME/Android/jdk-21
ADB=$ANDROID_HOME/platform-tools/adb
```

## 0. Trước khi chủ dự án cắm máy

1. Lấy đúng commit lead chốt cho APK sáng nay (HEAD `la-android-a3-ui`, ghi trong `status/la-frontend.md`). Build sạch:
   ```bash
   ./gradlew --no-daemon --offline clean assembleDebug testDebugUnitTest
   sha256sum app/build/outputs/apk/debug/app-debug.apk
   $ANDROID_HOME/build-tools/35.0.0/aapt2 dump permissions app/build/outputs/apk/debug/app-debug.apk
   ```
   Quyền phải đúng 6 quyền: FOREGROUND_SERVICE, FOREGROUND_SERVICE_MEDIA_PROJECTION, FOREGROUND_SERVICE_MICROPHONE, POST_NOTIFICATIONS, SYSTEM_ALERT_WINDOW, RECORD_AUDIO. **Không có INTERNET.**
2. Ghi vào `status/` của agent cài: hash commit, sha256 APK, giờ lấy bằng `date`.

## 1. Thứ tự trên máy

| Bước | Ai | Việc |
|---|---|---|
| 1 | la-voice | **Kéo kết quả cũ trước khi cài**: `tools/a2-keo.sh` (còn `truc-tiep-20261023-233019.jsonl` trên máy). |
| 2 | lead giao | `tools/doc-may.sh` (chỉ đọc) và một mẫu pin đầu: `tools/pin-30p.sh 0`. |
| 3 | lead giao | **Cài đè**, không gỡ app (gỡ sẽ xoá `files/a2/out`): `$ADB install -r app/build/outputs/apk/debug/app-debug.apk`. Ghi status. |
| 4 | la-voice | Phần A2 giọng (mục 2). |
| 5 | la-frontend | Phần A3 phiên (mục 3). |
| 6 | la-frontend | Đo pin/nhiệt 30 phút (mục 4), có thể gộp với lượt nghe của la-voice nếu lead giao. |
| 7 | agent đang giữ máy | Trả máy (mục 5). |

**Không chạy A2 giọng khi phiên A3 đang bật** (và ngược lại). Hai bên dùng chung `KhoaNhanDang.CHUNG` (la-voice `99dd68d`). Nếu A2 đang giữ khoá, ô Nghe A3 ghi "Bộ nhận giọng đang được dùng ở màn khác. Kết thúc phiên nghe hoặc lượt thử ở đó rồi bấm Thử lại." (`LA-A3: nghe LOI ma=nhan_dang_dang_ban`). Muốn chạy A2 thì bấm **Dừng phiên** A3 trước.

## 2. Phần A2 giọng (la-voice dẫn)

Chủ dự án mở biểu tượng **A2 giọng**:

1. Bấm **1. Kiểm nhận dạng trên máy (vi-VN)**: phải thấy vi-VN đã cài (tải 100% lúc 23:20 hôm qua).
2. Máy tính chạy `tools/a2-day.sh` (đẩy bộ câu tổng hợp `tests/fixtures/tts`, không phải giọng chủ dự án).
3. Lần lượt bấm, chờ mỗi nút xong (hết dòng "Đang chạy…") mới bấm nút sau:
   - **2. Chạy bộ câu mẫu** (đưa file, không dùng micro);
   - **2b. Bộ câu, chế độ phân đoạn**;
   - **2c. Bộ câu có biasing**.
4. **4. Đọc trực tiếp 5 câu**: chủ dự án đọc to câu hiện trên màn hình. Dùng micro, app không lưu âm.
5. Máy tính chạy `tools/a2-keo.sh`: kéo về `android/a2-ket-qua/` (không commit) và chấm WER. Script chỉ in số, không in chữ nhận được.

## 3. Phần A3 phiên (la-frontend dẫn)

Bật log trước khi chủ dự án bấm (chạy nền, dừng bằng Ctrl-C khi xong):

```bash
$ADB logcat -c
$ADB logcat -v time -s LA-A3:I LA-A2:I | tee a3-ket-qua/logcat-$(date +%H%M).txt
```

`LA-A3` chỉ ghi trạng thái và số, không ghi chữ người dùng nói hay câu trả lời:

- `phien=… nghe=… luot=… chia_se=… goi=… giong=… mic=… khung_noi=…`: ghi mỗi lần trạng thái đổi.
- `nghe NGHE|TAM_NGHI_KHI_DOC|TAM_DUNG|DUNG|LOI ma=…`: trạng thái thật của PhienNghe.
- `cau_thu_co_chu`: câu thử đầu tiên có chữ, gói chuyển sang sẵn sàng.
- `luot_nghe by=silence|word doan=… ky_tu=…`: lượt gộp xong, chốt do im 5 s hoặc do lời chốt.
- `luot_bat_dau luot=…`, rồi `doc luot=… hoan_thanh=… doan=… da_doc=… ly_do=… doan_dau_ms=… am_dau_ms=…`: `am_dau_ms` là từ lúc chốt lượt tới âm đầu tiên của câu mẫu.

`LA-A2` là số đo chụp màn hình: mỗi 10 giây một dòng, và dòng `dung …` khi dừng.

Các bước chủ dự án bấm (lead chuyển lời; mỗi bước ghi kết quả thấy được):

1. Mở **Live Assistant**. Ô Nghe nên ghi: "Đã có gói tiếng Việt. Cần kiểm tra nhận giọng trên máy."
2. Bấm **Bắt đầu**. Nếu hiện "Cho phép dùng micro" thì bấm **Cho phép micro**, rồi Cho phép trong hộp Android.
   - Kỳ vọng: chip **Đang nghe**; ô Nghe "Nói một câu để kiểm tra nhận giọng trên máy."
   - Có thông báo "Live Assistant đang hoạt động" với nút **Dừng phiên**.
3. Nói một câu ngắn rồi im.
   - Sau khoảng 1,5 + 5 s, câu hiện trong ngoặc kép; chip chuyển "Đang chuẩn bị câu trả lời…" rồi **Đang nói**; nghe câu trả lời mẫu.
   - Trong lúc đọc, ô Nghe ghi "Tạm nghỉ khi trợ lý nói".
   - Đọc xong: chip về **Đang nghe**; ô Nghe "Nhận giọng tiếng Việt trên máy đã sẵn sàng."
4. Nói một câu, cuối câu nói "xong": lượt gửi ngay, không chờ 5 s (`by=word`).
5. Hỏi thêm một câu. Khi đang đọc, bấm **Hủy câu trả lời**: tiếng dừng ngay, phiên vẫn chạy, sau khoảng 0,3 s nghe lại.
6. Bấm **Thử một lượt trả lời mẫu**: lượt mẫu không cần nói.
7. Bấm **Tạm dừng nghe** (chip "Đã tạm dừng nghe"), rồi **Tiếp tục nghe**.
8. Ô Nhìn, bấm **Chọn ứng dụng** → **Chọn ứng dụng** trong hộp giải thích. Nếu hỏi thông báo: **Cho phép thông báo**.
   - Trong hộp Android, chọn **Một ứng dụng**, rồi chọn app không có dữ liệu riêng, ví dụ **Máy tính** hoặc **Đồng hồ**.
   - Kỳ vọng: ô Nhìn ghi "Chưa xác nhận được bạn đang chia sẻ một ứng dụng hay toàn màn hình…".
   - Có thêm thông báo với nút **Dừng chia sẻ**.
9. Ô Khung nổi, bấm **Bật khung nổi**. Nếu chưa có quyền: **Mở cài đặt khung nổi**, bật cho Live Assistant, quay lại rồi bấm **Bật khung nổi** lần nữa.
10. Về màn hình chính, mở app đã chia sẻ.
    - Khung nổi hiện trạng thái phiên và kéo được.
    - Nói một câu khi Live Assistant ở nền: kiểm FGS micro vẫn nghe và đọc câu mẫu.
    - Bấm **Hủy câu trả lời** trên khung nổi khi đang đọc.
11. Trên thông báo chia sẻ, bấm **Dừng chia sẻ**: ô Nhìn ghi "Chia sẻ đã dừng…"; micro vẫn nghe.
12. Bấm **Dừng phiên** (trên khung nổi hoặc thông báo phiên).
    - Chip thoáng "Đang dừng…" rồi **Đã dừng**.
    - Hai thông báo biến mất. Khung nổi vẫn còn, vì Tắt khung nổi là thao tác riêng.

Ghi lại cho báo cáo:

- `am_dau_ms` của từng lượt;
- số lượt `by=silence` / `by=word`;
- mọi dòng `nghe LOI`;
- bước nào lệch kỳ vọng;
- có lúc nào chip hoặc ô Nghe báo "Đang nghe" khi micro không nghe không.

## 4. Pin và nhiệt 30 phút

Chuẩn bị:

- Phiên A3 đang bật, đang chia sẻ một app, khung nổi bật.
- Thỉnh thoảng hỏi một câu theo kịch bản lead giao.

Lấy mẫu mỗi 60 s trong 30 phút:

```bash
tools/pin-30p.sh 30 60
```

Script chỉ đọc qua adb:

- `dumpsys battery`: mức pin, nhiệt pin, đang sạc hay không;
- `dumpsys thermalservice`: mức nhiệt hệ thống 0–6;
- `dumpsys meminfo vn.live.assistant`: bộ nhớ của riêng app.

Không in serial, không đổi cài đặt máy. CSV lưu ở `android/a3-ket-qua/` (không commit). Cuối lần đo, script in tóm tắt.

**Cắm USB thì máy đang sạc**: cột `sac=co`, nên chênh lệch pin không phải số hao pin. Chỉ dùng nhiệt và bộ nhớ. Muốn đo hao pin thật:

1. Chạy `tools/pin-30p.sh 0` (một mẫu).
2. Rút cáp, để phiên chạy 30 phút.
3. Cắm lại, chạy `tools/pin-30p.sh 0` lần nữa.

## 5. Trả máy

1. Chủ dự án bấm **Dừng phiên**, rồi **Tắt khung nổi**. Không còn thông báo Live Assistant.
2. Dừng logcat (Ctrl-C) và `pin-30p.sh` nếu còn chạy.
3. Báo lead: bằng chứng từng bước, đường dẫn file logcat/CSV và các số chính. Ghi status. Lead mới giao máy cho agent khác hoặc trả chủ dự án.
4. Không gỡ app, không đổi quyền hệ thống ngoài các quyền đã cấp cho `vn.live.assistant` trong lượt này.

## Phụ lục: cấp quyền bằng adb (chỉ khi lead cho, để tiết kiệm thời gian)

Bước 2 và 8 của mục 3 cố ý để chủ dự án tự cấp quyền, vì đó là phép thử câu giải thích và hộp quyền. Nếu lead chỉ cần đo, có thể cấp sẵn quyền cho riêng app:

```bash
$ADB shell pm grant vn.live.assistant android.permission.RECORD_AUDIO
$ADB shell pm grant vn.live.assistant android.permission.POST_NOTIFICATIONS
$ADB shell appops set vn.live.assistant SYSTEM_ALERT_WINDOW allow
```

Chia sẻ màn hình luôn cần chủ dự án bấm trong hộp Android, vì mỗi lần đồng ý chỉ dùng được một lần.
