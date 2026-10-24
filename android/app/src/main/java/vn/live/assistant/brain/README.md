# A3 — lõi brain Kotlin, JVM offline

Mốc 2026-10-23T23:35:59+07:00; nền `a9f30f1`, nhánh `la-brain-android-a3` theo lead23:25.
Không gọi mạng, không key/Keystore, không thêm INTERNET, không cài/chạy A06.
Không thay UI, capture, manifest, plugin, SDK hoặc dependency runtime.

## Interface ghép app

- `BudgetLedger(LedgerStore, BrainClock)`: reserve atomically trước khi gửi; trả
  RESERVED/DUPLICATE/BUDGET/SPECULATIVE_CAP. Tiền string → BigDecimal, không float
  hoặc làm tròn. Day5000 (Asia/Bangkok), rolling hour7000 luôn bật.
- `TurnBudgetGate(ledger, bucket, speculative)`: bucket `sid:turn:utt` cả trước/sau
  promote; phần sau promote không tính vào subtotal nền40. `reserveHedge` trả
  SPECULATIVE_CAP để caller hoãn, không tự đợi hay mở request. Promote không bỏ
  cổng ngày/giờ; 0đ qua các trần nhưng duplicate vẫn bị từ chối.
- `settle(id,vnd,ESTIMATED|FINAL)` thay amount, không cộng; duplicate khác tiền
  bị từ chối, final không hạ xuống. Usage thật vượt reserve vẫn ghi đủ và chặn
  khoản trả tiền tiếp theo. `markUnknown` chỉ đổi reserved→unknown, giữ nguyên
  tiền; không release hay tự đổi unknown thành0.
- `SqliteLedgerStore(context)` giữ DB `brain-ledger-v1.db` trong private app,
  WAL + transaction; số tiền TEXT, metadata ID/day/bucket/status/clock, không
  chữ/ảnh/key. Mở lại không sửa reserved/unknown. App phải dùng store này khi
  ghép; không có store RAM mặc định trong sản phẩm. Migration chưa biết thì lỗi,
  không xoá DB. `AndroidBrainClock` lấy elapsedRealtime và wall clock.
- `Reconciliation.compare` so cùng ngày ledger/key/tỷ giá, cộng cả unknown và
  reserved, tách within10 với drain_clean. ready_for_review chỉ nói cohort hết
  pending/reserved, không phải nghiệm thu. `beforeAndroidGo` luôn grants_go=false;
  lead vẫn kiểm shop usage cả key gồm PC ≤20000 trước GO. Rate thiếu/đổi bị chặn.
- `ProfileCatalog(shared, specs, readText)` nhận tài nguyên app đã ghim: bốn hồ sơ,
  system=shared.trim + hai newline + private.trim; UTF-8≤2400. initialPrompt
  riêng cho STT (≤300 byte), không đưa vào `PromptBuilder.build`.
- `PromptBuilder.build` trả cây Map/list sẵn serialize Anthropic: một ảnh RAM,
  history chữ + câu hỏi; stream=true; mặc định240 token, giới hạn512; Haiku5.5
  (cả hậu tố ngày) thinking disabled. Cache mặc định tắt; khi bật chỉ marker trên
  profile ổn định, suffix/history/ảnh nằm ngoài. Chưa có sender HTTP. Caller phải
  kiểm ảnh mới/xác nhận/tạm dừng nhìn trước khi truyền image; builder không được
  tự lấy lại ảnh cũ. JPEG kiểm kích thước ở `Pricing.reserveRequest`.
- `Pricing` tính usage/cache và reserve bằng giá input/cache cao nhất. Thiếu giá
  cho token thực dùng trả null; không coi cache không có giá là0. Đây là giữ chỗ,
  không phải hoá đơn cuối. Giá/tỷ giá truyền vào, không đọc key hay bảng giá online.

## Bằng chứng JVM

**46 test PASS: 36 vector v1 +10 invariant**, test report XML không lỗi.
Gradle BUILD SUCCESSFUL10s (lần đầu compile16s). Lệnh:

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 \
GRADLE_USER_HOME=/home/duckcy/.gradle ./android/gradlew -p android \
  --offline --no-daemon --max-workers=2 :app:testDebugUnitTest \
  --tests 'vn.live.assistant.brain.*'
```

Gson2.10.1 và sourceSets resources chỉ thêm cho **test**, dùng cache Gradle có
sẵn theo lead23:26; không dependency runtime. Warning SDK XML v4/tool hiểu v3
không làm build/test lỗi; chưa nâng tool/SDK.

Vector pin `bce37132a73057f6920bb2e0baaf5751fbcc11e6`, oracle
`3b0495e402aef58fb6a06fd6c17f08a45eb67798`. Manifest/vectors v1 chép nguyên byte
vào test resources; SHA hard-pin trong PythonVectorsTest. Profile input chuyển
manifest TOML thành JSON và giữ nguyên Markdown từ cùng revision, SHA ở
`test/resources/brain/PROVENANCE.json`. Test đối chiếu toàn cây expected, không
so vài field rồi coi là khớp. 36 ca gồm ledger9/price6/prompt8/reconcile9/quỹGO4.
V2 đã được QA chấp nhận CPU tại c7c831f; bổ sung 38 ca từ artifact8e7fd64,
oracle18580d2. Giữ nguyên36 ca v1. Không dùng sai tỷ giá trong v1 làm hành vi
sản phẩm: invariant chặn rate thiếu/đổi/0/NaN trước GO.

10 invariant thêm: admission hai ledger đồng thời; rollback khi store lỗi;
bucket sau promote; duplicate settle/unknown; usage vượt reserve; rate scope;
within10 không thay drain; cache breakpoint/STT riêng; giá thiếu/cache cận trên;
JPEG marker/kích thước. 0đ/24h/3600s/clock lùi/reboot còn vector riêng.

## Giới hạn và bước tiếp

JVM dùng TestLedgerStore giao dịch RAM có rollback và reopen từ bản chép rows;
đó là kiểm luật và trạng thái, **không chứng minh Android SQLite/durability/crash**.
Adapter SQLite được compile qua AGP, chưa instrumentation hay máy thật. Ở mốc a56a659 chưa
network/SSE/drain scheduler/cancel-before-send (phần tiếp xem STREAM.md), chưa Keystore hoặc Internet,
chưa coordinator session/STT/TTS/UI/hồ sơ assets của APK. Profile chỉ có nguồn
fixture ghim, app phải cung cấp bundle thật lúc ghép. Chưa là A3 hoàn chỉnh hoặc
A4 runtime PASS. Không thay default của PC. Lead/frontend review trước gộp.

Mốc v2 2026-10-23T23:42:37+07:00: **84 JVM test PASS** (36v1 +38v2 +10invariant),
Gradle offline BUILD SUCCESSFUL8s. SHA manifest/vectors hard-pin từng release,
PROVENANCE.json ghi QA/revision. Không đổi code sản phẩm ở mốc này.
