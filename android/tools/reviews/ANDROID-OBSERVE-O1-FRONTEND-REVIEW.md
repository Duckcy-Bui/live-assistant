# O1 df53f60f — ĐẠT nguồn/offline

Candidate `df53f60fb00d0eb1fbb329d93ba458a0630f7532`, nền `f9ecff9a11df78a2a5da491f0c5b8f6ca3e454a1`; nhánh reviewer `la-review-android-observe-o1`. Không sửa mã sản phẩm peer. Đây là cổng nguồn thuần theo lát O1 lead giao; không phải tích hợp nguồn O3 trong bảng plan cũ.

## Kết luận source

- Mặc định master/session tắt, consent null, allowlist/pins rỗng. Consent khớp toàn bộ selection (SID/projection/epoch/package/window). Không tự bật từ quyền MediaProjection hoặc từ thành công cũ.
- Chỉ FIXTURE_HARNESS + SINGLE_APP + đúng một window với inventory hoàn chỉnh, đúng ID/package. FULL_DISPLAY/UNKNOWN, thiếu inventory và hai window cùng package đều chặn. Denylist và BANKING/SENSITIVE thắng allowlist; UNKNOWN chặn.
- Binding toàn frame(seq/epoch/SHA/capturedMonoMs) và selection. SHA phải đúng định dạng và trong fixture pins. Age<=2000ms, inspection trong capture..now; null/âm/tương lai/quá hạn chặn. Hiệu hai số không âm trong miền Long không overflow; probe biên Long.MAX_VALUE đạt.
- Đủ16 hazard tường minh CLEAR mới cho fixture. Từng hazard missing/UNKNOWN/BLOCKED đều bị chặn. Không mặc định CLEAR từ thiếu FLAG_SECURE hay ảnh đen.
- Rules/proof copy collection và bọc unmodifiable; mutation đầu vào và cast-write trên cả5 collection không đổi quyết định. Output là enum reason, không chứa ảnh/chữ/package/SHA.
- Candidate chỉ thêm1 file production thuần; không caller sản phẩm mới tới gate, không adapter/capture/POST/key/ledger mới. Manifest/build/config không đổi. Phải gọi lại gate với snapshot hiện hành trước reserve/key/body/phát ở lát tích hợp; ALLOWED_FIXTURE không là grant dùng lại.

**Chưa có blocker nguồn trong phạm vi được giao.** Proof vẫn là metadata do fixture cung cấp, không tự chứng minh API Android nhận diện app/window hoặc phát hiện16 nguy cơ. Không được nối nguồn thật bằng cách tự điền CLEAR. Không suy 0POST/runtime/privacy đã đạt từ gate enum hoặc spy fixture.

## Kiểm reviewer từ archive sạch

Git archive android+profiles chính candidate tại `android/build/validation-o1-df53f60f-20261025/archive` trong worktree reviewer (lưu bền, không /tmp).7 file candidate khớp byte nguồn; build/manifest giữ nền. Full `clean :app:testDebugUnitTest :app:assembleDebug` offline/maxworkers2: **546 PASS/63 suite,0fail/error/skip; Gradle24s**. Không lint thêm trong review này. Python vector --check quan sát **90 SOURCE_CONTRACT_MATCH**, SHA4de5fbb5…91b8d; đây là fixture contract, không oracle Android/PC detector.

Sau khi lưu full JUnit, overlay riêng `o1-frontend/FrontendO1Probe.kt` vào archive và chạy chỉ class đó: **8 PASS/0fail/error/skip; Gradle7s, JUnit0,037s**. Probe dựng metadata độc lập với generator/SourceVectors:16 hazard/48 negative; freshness0/2000/2001/Long.MAX; window thiếu/khác/2 cùng app; binding toàn bộ nguồn/frame; allow/deny/unclassified/unpinned/defaultoff/unverified; metadata sai; copy/cast-write5 collection; recheck sau age/epoch/revoke. Đây là nguồn gate được thực thi trong JVM, không instrumentation hay HTTP spy thật.

| Lượt | Load1 phút đầu → cuối | Guard |
|---|---|---|
| Rà đầu17:17 | 5,07 | Chưa chạy Gradle/JVM |
| Full17:19 | 3,0542 → 4,1260 | Kiểm <4 ngay trước start; end tăng được ghi rõ |
| Probe17:21 | 1,9551 → 2,3564 | Kiểm <4 ngay trước start |

Mỗi lượt có command/start/end/load/exitcode trong JSON; không CPUhog. Tất cả test đã kết thúc trước thông báo freeze Q11 mới6d2d78b9; sau đó chỉ soạn report/nhánh riêng. Không dùng API/key/adb/GPU/ảnh thật/cài/mở quyền/service/merge main.

APK **23.966.651 byte**, SHA `58349457f04aeaa91c6409e2eb169e75df43c0676d8b994631faff7c1954f17e` khớp brain. ZIP có gate DEX, không chứa vector test. Path bền/source/tar SHA trong source-apk-check.json. APK build trước overlay probe, chưa cài.

[Evidence + SHA](o1-frontend/evidence/SHA256SUMS). Full546 và riêng8 không tính lại95 O1 như một suite độc lập mới. Android capture/window authority/detector/permission/TOCTOU/reserve/POST/TTS/FS/runtime vẫn **UNRUN**. Lead chỉ pick commit reviewer chứa report/probe/evidence; không pick lại candidate qua nhánh review, không gộp main trong freeze.
