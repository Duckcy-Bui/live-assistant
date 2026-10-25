# A5 O1 — cổng nguồn một app và dữ liệu nhạy cảm (offline)

Nền `f9ecff9a11df78a2a5da491f0c5b8f6ca3e454a1`, giao lead sau reboot 25/10. Tên lát O1 theo giao việc hiện tại: **cổng nguồn thuần**, là một phần mục 5/5a của plan v2 (bảng lát trong plan cũ gọi tích hợp nguồn là O3). Không tuyên bố đã làm candidate/stable/parser hoặc tích hợp MediaProjection.

## Điều kiện và interface

`ObserveSourceGate.evaluate(selected, frame, proof, nowMonoMs, rules)` chỉ trả một mã `SourceGateReason`, không throw cho metadata thiếu/không khớp, không trả chữ/ảnh. Mặc định master/session false, consent null, allowlist và fixture pins rỗng.

- Selection chốt `sessionId`, `projectionId`, `epoch`, `packageName`, `windowId`. Consent phải bằng toàn bộ selection, nên bật cũ không dùng lại cho phiên/nguồn mới.
- Proof phải là fixture harness được ghim, scope SINGLE_APP; FULL_DISPLAY/UNKNOWN bị chặn. Chưa có adapter runtime đáng tin thì origin UNVERIFIED, không có lựa chọn “đã xác minh trên Android” có thể bật bằng một cờ.
- Proof phải khớp selection và **toàn bộ** frame identity `(seq, epoch, sha256, capturedMonoMs)`. Không ghép proof của ảnh cũ vào ảnh mới. Ảnh tối đa 2.000ms, kiểm từ sau lúc ảnh được lấy tới hiện tại; giờ âm/lùi/tương lai bị chặn.
- Inventory cửa sổ phải được xác nhận đầy đủ, chỉ đúng một cửa sổ khớp ID và package. Hai cửa sổ cùng package cũng bị chặn; không suy overlay nằm ngoài JPEG.
- Package phải có trong allowlist; denylist thắng allowlist. Phân loại BANKING/SENSITIVE chặn, UNKNOWN chặn. Danh sách package là đầu vào cấu hình được ghim/duyệt, **không phải danh sách ngân hàng đầy đủ do code tự đoán**. Test dùng package giả; chưa thêm app thật để mở phạm vi.
- Mọi detector phải tường minh CLEAR: password input, bàn phím, FLAG_SECURE, overlay, thông báo, khóa máy, nguồn ẩn, projection bị thu hồi, capture lỗi/đen, đăng nhập, OTP, thanh toán, ngân hàng, note riêng, key, vùng người dùng đánh dấu riêng. Một BLOCKED → chặn nhạy cảm; thiếu hoặc UNKNOWN → chặn thiếu bằng chứng. Không coi thiếu cờ FLAG_SECURE hoặc ảnh đen là an toàn.
- SHA ảnh phải thuộc fixture pins. Không có nhánh cho ảnh thật ở O1. M2 không che JPEG; không thêm classifier mạng/OCR/quyền UsageStats/Accessibility.

`ObserveSourceProof`/`ObserveSourceRules` copy các collection đầu vào, không cho sửa qua cast; dữ liệu chỉ RAM, không tên cửa sổ/OCR/nội dung ảnh. Không log object chứa ID/package/SHA; chỉ mã quyết định được dùng làm thông báo chẩn đoán tương lai.

## Ranh giới bằng chứng và tích hợp còn thiếu

Các trường proof là **contract của một adapter đáng tin chưa có**, không phải bằng chứng Android tự sinh. Code capture hiện tại chỉ thấy resize/visibility/stop, chưa chứng minh package/window đầy đủ, các lớp nổi và màn nhạy cảm. Không nối service hiện tại vào cổng bằng cách gán CLEAR mặc định. Cho tới khi có nguồn chứng minh và instrumentation được review: fixture-only hoặc OFF.

Lát tích hợp phải đánh giá lại từ snapshot hiện hành ngay trước reserve/key/body và trước phát, cùng khóa/lifecycle invalidation. Kết quả ALLOWED_FIXTURE không phải token quyền có thể cache, không thay GO/quỹ/permission, không chống race trong một adapter chưa cài. Khi đổi epoch/nguồn/quyền, bỏ candidate/ảnh; request đã gửi vẫn drain/settle L-36. O1 không gọi ledger, không thực hiện POST hoặc hủy HTTP.

Cần review/slot riêng trước O3/A06: các API nào chứng minh từng trường, giới hạn SDK, quyền, hidden/resize/rotate/stop, app khác/overlay/thông báo/FLAG_SECURE/password/khóa máy, thay đổi giữa kiểm và ghi body. Không suy runtime 0POST từ test enum/spy của O1.

## Kiểm offline

`observe-source-v1.json` có 90 vector contract AO1/AO2: positive fixture, mặc định tắt, consent/phiên/nguồn/epoch/package/window, freshness, allow/deny/unknown package, mọi detector blocked/unknown/missing. Python tạo/check artifact, không dùng mạng/đĩa ngoài source/vector; đây là expected contract, **không phải oracle PC cho nhận diện app Android**.

JUnit 90 parameterized case + 5 ca default/mutation/current recheck/null/future/output: spy chỉ đếm bước qua cổng ở fixture, không mở HTTP/ledger/capture. Các negative đều đòi 0 bước gửi giả. Bộ O0/tiền không đổi; build.gradle, manifest, quyền và config sản phẩm không đổi.

```sh
python3 android/tools/observe_source_vectors.py --check
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 ./android/gradlew -p android --offline testDebugUnitTest assembleDebug
```

Kết quả, SHA vector/log/APK/JUnit ở `ANDROID-OBSERVE-O1-SOURCE-EVIDENCE.json`. Không adb/cài/model/GPU/GET/POST/key/tiền/ảnh thật. Chờ QA/lead, không gộp main.

Kết quả cuối: **546 JVM PASS, 0 fail/error/skip + assembleDebug (15 s)**; focused95PASS, exporter --check90case khớp. APK SHA `58349457f04aeaa91c6409e2eb169e75df43c0676d8b994631faff7c1954f17e` chưa cài; vector test không nằm trong APK (ZIP check).
