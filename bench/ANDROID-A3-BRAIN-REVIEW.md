# Rà lõi brain Kotlin A3 — a56a659

**Kết luận: ĐẠT trong phạm vi lõi Kotlin và JVM offline.** Chưa thấy điểm chặn
gộp ở phạm vi được giao. Đây chưa phải A3 hoàn chỉnh hoặc nghiệm thu Android.

QA kiểm ngày 23/10/2026, sau khi đóng hai P2 của vector v2. Bản được kiểm là
`a56a659a251b4bd62c036fd4452805c029c8d225`, nhánh `la-brain-android-a3`, nền
`a9f30f1`. Checkout detached riêng trong worktree QA, không gộp nhánh của brain
vào nhánh QA. Toàn bộ đường dẫn mã dưới đây tính từ checkout này.

## Kết quả thực chạy

Chạy tại thư mục `android/`:

```sh
JAVA_HOME=/home/duckcy/Android/jdk-21 \
ANDROID_HOME=/home/duckcy/Android/Sdk \
GRADLE_USER_HOME=/home/duckcy/.gradle \
./gradlew --offline --no-daemon --max-workers=2 testDebugUnitTest
```

`BUILD SUCCESSFUL in 10s`, 22 task thực thi. Đọc cả ba JUnit XML:

| Nhóm | Pass | Fail / error / skip |
|---|---:|---:|
| `PythonVectorsTest` | 36 | 0 / 0 / 0 |
| `BrainInvariantsTest` | 10 | 0 / 0 / 0 |
| `DoKhungTest` có sẵn | 4 | 0 / 0 / 0 |
| Tổng lệnh Gradle | **50** | **0 / 0 / 0** |

Riêng phần brain là **46/46**, đúng phạm vi bàn giao. Không lấy số test của
brain làm kết quả QA: đây là lần chạy lại trên checkout QA. Có cảnh báo công cụ
SDK chỉ hiểu XML v3 trong khi SDK dùng XML v4; không có task lỗi. Không nâng SDK
hay cài dependency mới. Chỉ dùng bộ công cụ/cache đã có, không adb, GPU, model,
key thật hoặc API.

## Các điều đã kiểm

- `Money.kt`, `BudgetLedger.kt`: tiền vào bằng chuỗi và cộng bằng `BigDecimal`;
  trần cục bộ 5.000đ/ngày, 7.000đ/giờ trượt luôn bật. Kiểm ngày theo
  `Asia/Bangkok`; giờ lùi/reboot giữ khoản cũ một cách bảo thủ. Admission nằm
  trong transaction của store, ID lặp bị từ chối cả với 0đ. Hai ledger dùng chung
  store không cùng giữ chỗ vượt trần trong ca cạnh tranh JVM.
- `markUnknown` giữ nguyên tiền. Settle thay amount của cùng ID, không cộng lần
  hai; final không bị hạ xuống estimated, settle xung đột bị từ chối. Usage vượt
  reserve vẫn được ghi đủ, rồi chặn khoản trả tiền tiếp theo. Giao dịch lỗi không
  để lại khoản giữ chỗ trong RAM store.
- `TurnBudgetGate`: giữ bucket sau promote, khoản sau promote không ăn trần nền
  40đ; vẫn chịu trần ngày/giờ. Kiểm ca 39đ nền + 50đ sau promote + 1đ nền = 90đ,
  và phần nền kế tiếp bị chặn. `reserveHedge` chỉ trả admission để caller hoãn;
  chưa có scheduler hay gửi HTTP trong lõi này.
- `Pricing.kt`: reserve lấy giá input/cache cao nhất, gồm cận UTF-8 và output;
  thiếu giá cho token đã dùng không bị tính 0. JPEG chỉ được đọc marker và giới
  hạn kích thước khi tính reserve, không decode hoặc chứng minh ảnh xem được.
- `Reconciliation.kt`: cộng cả reserved/unknown, không trộn `within10` với cổng
  drain sạch. Trước GO kiểm cùng ngày/key/tỷ giá dương, thiếu hoặc đổi tỷ giá bị
  chặn. `grants_go` luôn false; hai ledger PC/Android chưa đồng bộ, lead vẫn phải
  kiểm trần team 20.000đ trước GO.
- `PromptBuilder.kt`: bốn hồ sơ, STT initial prompt tách riêng khỏi body model;
  tối đa một ảnh RAM, `stream=true`, mặc định 240 token. Haiku 5.5 tắt thinking;
  cache mặc định tắt và breakpoint chỉ bọc phần system ổn định. Caller còn phải
  kiểm tuổi/xác nhận ảnh và trạng thái tạm dừng nhìn khi ghép app.
- `SqliteLedgerStore.kt`: đọc mã transaction/WAL, tiền lưu TEXT, ID và bucket
  được giữ; không có lệnh xoá DB khi chưa có migration. Adapter được compile
  trong build này. **Các ca JVM dùng RAM store, không dùng SQLite Android.**
- Diff Gradle chỉ thêm Gson cho test và thư mục tài nguyên test; không đổi
  manifest, quyền mạng, plugin, SDK, UI/capture hoặc dependency runtime.

## Dấu ghim và tính độc lập của fixture

Đã đối chiếu bằng byte với artifact
`bce37132a73057f6920bb2e0baaf5751fbcc11e6`: manifest và vectors v1 trong Android
giống nguyên bản, không sửa expected. Test Kotlin so toàn bộ cây expected.
Phân bố 36 ca: ledger 9, giá 6, prompt 8, đối soát 9, quỹ trước GO 4.

Đã kiểm sáu SHA nguồn profiles trong `PROVENANCE.json`, bốn Markdown riêng và
Markdown system nguyên văn. Chuyển bảng TOML thành danh sách `{id, ...fields}`
cho kết quả JSON đúng như nguồn, bao gồm hồ sơ mặc định. Việc so sánh trực tiếp
dict TOML với list JSON ban đầu khác kiểu; sau khi chuyển đúng cấu trúc thì khớp,
không phải sai fixture.

| Tệp tài nguyên | SHA-256 |
|---|---|
| v1/vectors.json | `6feb7cd45340d39f20d6dc80921acc7915468cbfee42a6aa88945713ab1ffe95` |
| v1/manifest.json | `cea942732403174eb17b68ad4aca09103935a0c2a456886a3484f62406ef8679` |
| profiles-v1.json | `dbadee51d85de744edd41915245c4d2f2a07b29f3f5d0aca21e59f5066c6c148` |

Vector v2 đã đạt review Python ở commit QA
`c7c831f9fd58710513f02c4ae80d3c795cf2b10d` (source `18580d2`, artifact
`8e7fd64`). **a56a659 vẫn chỉ chạy 36 vector v1**, chưa phải 38 vector v2 trên
Kotlin. Invariant của a56a659 đã chặn tỷ giá thiếu/đổi trước GO. Brain cần bàn
giao hash mới khi thêm v2; QA không sửa fixture hoặc test của nhánh brain.

## Phần chưa được chứng minh

- SQLite thật, khôi phục sau crash/kill trên thiết bị, độ bền dữ liệu và cạnh
  tranh giữa nhiều kết nối Android: **chưa chạy**.
- Sender HTTP/SSE, drain/cancel, KeyStore, coordinator phiên, STT/TTS, assets hồ
  sơ của APK và kiểm ảnh mới/quyền riêng tư khi ghép: **chưa có bằng chứng ở mốc này**.
- Không cài/chạy A06 và không cấp GO API từ kết quả JVM. Giữ HOLD qua đêm theo
  lead 23:32.

Bằng chứng máy đọc được: [ANDROID-A3-BRAIN-REVIEW-evidence.json](results/ANDROID-A3-BRAIN-REVIEW-evidence.json).
