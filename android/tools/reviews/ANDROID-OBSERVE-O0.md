# A5 O0 — lõi quota tự quan sát, chưa nối ứng dụng

Nền `fe76486e443fbd4a3daaf41e0f88304d2a0bcd88`, tiếp WIP `f8cc0934598437636d6994a466f28380579369d0`. Thực hiện lát O0 theo `docs/spec/android-a5-observe-plan.md` v2 và giao việc lead. Cờ mặc định tắt; không sửa cấu hình, MediaProjection, UI, prompt, ledger, mạng, model hoặc GO.

## API và giới hạn

- `ObserveQuotaState`: giá trị bất biến trong RAM chứa mốc nhóm/lần xin khung; không chứa ảnh, nhãn hay số tiền. Sao chép danh sách đầu vào, từ chối ID nhóm trùng và khung mồ côi.
- `ObservePolicy`: 12 xem / 6 bắt đầu nói / 24 xin khung trong cửa sổ trượt 3.600.000 ms, tối đa 2 khung/nhóm; nghỉ xem 60.000 ms và nói 180.000 ms. `admission/begin` cần cả master và phiên bật; các bước frame/request/speech mặc định disabled. `finish` vẫn cho phép khi đã tắt.
- Một lần xin khung đã tính thì lỗi/timeout không hoàn quota; bắt đầu TTS dù 0đ vẫn tính lượt nói. Hủy/lỗi kết thúc nhóm, không xóa dấu quota. Lượt xem được giữ trong cửa sổ từ begin hoặc mốc request mới hơn; cooldown nói từ kết thúc nếu có, giống PC.
- `holdReason` dùng BigDecimal, chỉ kiểm 0≤reserve≤20đ. **ALLOWED không phải ngân sách hoặc quyền POST.** Chưa có transaction/atomic admission đa caller, không chặn tiền ngày/giờ/run bằng O0; lát O2 phải kết hợp ledger thật, cap 5.000đ/ngày, 7.000đ/giờ, quỹ observe và GO. Không gọi BudgetLedger trong O0.
- Tuổi mốc `max(0,min(delta wall,delta mono))` giống PC; lùi giờ/restart mono không giải phóng quota sớm. Mốc ms do caller cấp. Lát này không đọc clock/đĩa; serialize/reopen state chỉ kiểm bằng fixture, chưa có persistence Android.
- `ObserveFingerprint`: HMAC-SHA256, key riêng ≥32 byte được caller cấp/copy, length framing big-endian cho domain/version, loại IMAGE/LABEL, hồ sơ, phạm vi nguồn, byte nội dung. Không normalize, không lấy key API/Keystore. Đổi key/profile/source/type/byte làm tag khác.
- `ObserveDedup`: chỉ tag+mốc, TTL 60 phút; prune chỉ thay kho dấu, không liên quan quota/ledger/reservation/unknown. Với clock lùi, giữ dấu bảo thủ như PC. HMAC là bổ sung Android theo plan; PC snapshot quota được đối chiếu, **không tuyên bố hash PC (SHA) bằng HMAC Android**.

Chưa có nguồn ảnh/kiểm riêng tư/JSON model/chọn câu, chưa timer/service/capture/POST/TTS, chưa cấp quyền tự quan sát. Không có thay đổi APK runtime đang chạy.

## Vector và kiểm

`android/tools/observe_policy_vectors.py` gọi **ObserveAccounting._observe_snapshot** thật với SQLite `:memory:` chỉ bảng quota và bảng requests rỗng, không tạo BudgetLedger/file DB. Ghim SHA observe_budget.py, observe_policy.py và exporter. Artifact `src/test/resources/brain/observe-policy-v1.json`: 174 snapshot (biên + 128 state seed6500), 10 HMAC Python stdlib. Có flags `runtime_proof=false`, `money_admission_proof=false`.

`ObserveOracleTest` chạy mỗi snapshot qua Kotlin. `ObserveCoreTest` kiểm 14 nhóm hành vi: default off, BigDecimal, 12/6/24, cooldown, hủy, request một lần, clock lùi, copy/reject state, constants, 10 HMAC, tách key/TTL/quota. Python kiểm rebuild/pins, biên không rỗng và chặn mọi sqlite path ngoài :memory:/socket trong oracle.

```sh
PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python android/tools/observe_policy_vectors.py --check
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m server.brain.reviews.check_t584c_offline .scratch/o0-recheck android/tools/test_observe_policy_vectors.py
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 ./android/gradlew -p android --offline testDebugUnitTest assembleDebug
```

Chạy trong checkout pin oracle này. Khi đổi source PC cần xem diff/re-export với pin mới, không bỏ kiểm SHA. Không sửa build.gradle/dependency/manifest/quyền. Không adb/API/GPU/ảnh thật; JVM và build không phải nghiệm thu Android runtime. Kết quả/SHA xem `ANDROID-OBSERVE-O0-EVIDENCE.json`.

Kết quả: focused **188 JVM PASS**, toàn bộ **632 JVM PASS/0 fail/error/skip + assembleDebug (13 s)**; **3 Python PASS (0,13 s), audit blocked_attempts=[]**; exporter --check khớp174snapshot/10HMAC. Vector không có trong APK debug (kiểm ZIP). Không chạy hog hay dùng GPU.
