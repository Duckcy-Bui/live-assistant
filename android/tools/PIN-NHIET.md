# T6.2c — ghi pin/nhiệt trong phiên khi rút cáp

Mặc định **tắt**. Không đổi luật tiền, GO A3/A4, giọng, nguồn STT hoặc quyền
Android. Ghi bằng FGS phiên hiện có; không tự mở phiên/micro/mạng/thiết bị.
Chỉ lead đặt cờ cho lượt máy được giao. Các lệnh dưới là hướng dẫn, không phải
quyền chạy trong lúc phát triển; không chạy adb/cài/API từ việc soạn này.

## Cờ riêng trong app

`files/go/pin-nhiet.json`, file thường 0600/cùng UID/1 hardlink, không symlink;
parent `go` không symlink. Tối đa 4096 byte, đúng năm trường sau (không key):

```json
{"version":1,"enabled":true,"run_id":"pin-20261025-1200","go_ref":"T6_2c","het_han":"2026-10-25T14:00:00+07:00"}
```

Mã run/ref chỉ chữ ASCII, số, gạch ngang/gạch dưới, dài1–64. Lead thay mã/hạn
cho đúng lượt; hạn ISO có múi giờ, còn hiệu lực và không quá **2 giờ** kể từ
lúc app kiểm. Thiếu cờ/false/sai dạng/hết hạn thì không đo. Không dùng
`files/go/a3-run.json` làm cờ pin, không thêm trường vào GO trả tiền.

Khi có slot, lead đặt JSON metadata đã ghim ở host (`PIN_GO`, 0600), sau đó:

```bash
# ADB/ANDROID_SERIAL hoặc -s chỉ đúng A06 được giao; JSON không có bí mật.
"$ADB" -s "$SERIAL" shell "run-as vn.live.assistant sh -c 'umask 077; mkdir -p files/go; test ! -e files/go/pin-nhiet.json && test ! -L files/go/pin-nhiet.json && test ! -e files/go/pin-nhiet.json.pending && test ! -L files/go/pin-nhiet.json.pending && cat > files/go/pin-nhiet.json.pending && chmod 600 files/go/pin-nhiet.json.pending && mv files/go/pin-nhiet.json.pending files/go/pin-nhiet.json'" < "$PIN_GO"
"$ADB" -s "$SERIAL" exec-out run-as vn.live.assistant cat files/go/pin-nhiet.json
```

Readback phải khớp metadata đã đặt. Không tự ghi đè cờ cũ hoặc tái sử dụng run.
Rút cáp và để phiên chạy theo lượt lead. Khi phiên dừng/GO thu hồi/hết hạn,
ngừng ghi; file đã có không nối lại sau restart hoặc bật lại cùng run_id.
Muốn đo lượt khác phải có mã run/cờ mới do lead đặt.

## Chỉ số và giới hạn

- File `files/pin-nhiet/pin-<epoch_ms_tạo>-<run_id>.jsonl`, dir0700/file0600,
  CREATE_NEW, không ghi đè/không nối run cũ, từ chối link/quyền lỏng/file bị thay.
- Mỗi dòng schema2 chỉ có `schema_version:2`, `elapsed_ms`, `wall_ms` và bốn chỉ số
  `level`, `temperature`, `plugged`, `thermal_status`: level
  0–100% từ BatteryManager; temperature nguyên theo EXTRA_TEMPERATURE, đơn vị
  **0,1°C** (312 =31,2°C); plugged theo EXTRA_PLUGGED (chỉ ghi khi0); thermal
  0–6 theo PowerManager. Thiếu/không hỗ trợ giữ null, không tự điền0.
- `elapsed_ms` là SystemClock.elapsedRealtime và `wall_ms` là System.currentTimeMillis
  ở đầu tick lấy mẫu, đơn vịms nguyên không âm. Elapsed là thời gian từ boot, không
  phải số thứ tự ×60s; wall có thể nhảy. Khoảng đo dùng chênh elapsed trong cùng
  run/boot, không lấy chênh wall khi đồng hồ đổi. Không thêm dữ liệu khác.
- Reader `MauPin.docJson` nhận dòng cũ bốn chỉ số (schema1 ngầm); hai clock giữnull,
  không suy từ tên file/nhịp. Dòng cũ chưa đủ bằng chứng tính %pin/giờ. Writer mới
  bắt buộc đủ hai clock/schema2; không đổi/ghi đè tệp cũ. Trần file30720byte
  (120×256byte) để đủ120dòng schema2, giới hạn120mẫu/2giờ giữ nguyên.
- Chỉ đo khi phiên DANG_CHAY và plugged=0; đang sạc/cắm nguồn hoặc chưa biết
  plugged thì bỏ mẫu. Không ghi bộ nhớ app, hội thoại, âm/ảnh, key, định danh
  thiết bị hoặc dữ liệu app khác. Tên file chỉ có thời điểm tạo và mã run GO.
- Lấy mẫu đầu khi đủ điều kiện, rồi nhịp60s; tối đa120mẫu và không quá2giờ
  theo elapsedRealtime, còn bị chặn bởi hạn GO. Không lấy bù nhiều mẫu khi
  bị trễ. Android ngủ/đình chỉ tiến trình có thể làm nhịp thưa; không có
  wake-lock/quyền mới, không dùng số dòng thay thời lượng đo thực của lead.
- Xóa file đúng mẫu/quyền của bộ ghi khi tuổi **>7ngày**, tính theo epoch tên
  file, không kéo dài bằng mtime. Dọn khi app mở (kể cả GO tắt) và mỗi nhịp
  phiên. App/PC tắt không có tác vụ xóa; dọn lần app mở kế. Không xóa file lạ,
  symlink/hardlink hoặc thư mục khác. Không thêm timer/service hệ thống.

## Lead lấy kết quả sau lượt

Dừng phiên và chờ thu nốt tiền theo quy trình cũ; cắm lại máy khi lead giao.
Lấy **tên file chính xác** từ danh sách của thư mục riêng, không đọc app khác:

```bash
"$ADB" -s "$SERIAL" shell run-as vn.live.assistant ls files/pin-nhiet
# Chọn đúng TEN_FILE; OUT chưa tồn tại, thư mục host0700.
(umask 077; set -o noclobber; "$ADB" -s "$SERIAL" exec-out run-as vn.live.assistant cat "files/pin-nhiet/$TEN_FILE" > "$OUT")
"$ADB" -s "$SERIAL" shell run-as vn.live.assistant rm -f files/go/pin-nhiet.json
```

Đối chiếu tên/run và quyền0600 của bản kéo; không chmod/ghi đè bản cũ. Chỉ gỡ
cờ pin của đúng lượt, không xóa ledger/GO trả tiền. Owner tắt USB debugging,
bật lại Auto Blocker khi xong lượt máy. Chưa có kiểm pin/nhiệt/nhịp trên A06.

## Kiểm offline

Trích commit bằng git archive vào thư mục mới; từ `android/` của bản trích:

```bash
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= \
 ./gradlew --offline --no-daemon --max-workers=2 clean :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
```

Unit dùng pin/đồng hồ/GO giả và files tạm; không cảm biến/key/API/adb/GPU.
Kiểm mặc định tắt, đang sạc/ngoài phiên,60s/2giờ/120mẫu,thu hồi/lặp run,
retention7ngày/quyền/link/tính nguyên file và bốn chỉ số + cặp clock/schema2; đọc legacy không bịa timestamp.
