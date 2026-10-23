# Xuất vector Android v1

Giờ kiểm từ date: 2026-10-23T23:05:24+07:00. **Chỉ CPU/offline**, chưa Kotlin hay thiết bị thật.

- Oracle: `3b0495e402aef58fb6a06fd6c17f08a45eb67798`; pin102 tệp code/profile/config/input.
- 36 vector: ledger9, price6, prompt8, reconcile9, before_go4.
- vectors.json SHA256: `6feb7cd45340d39f20d6dc80921acc7915468cbfee42a6aa88945713ab1ffe95`.
- manifest.json SHA256: `cea942732403174eb17b68ad4aca09103935a0c2a456886a3484f62406ef8679`.
- Unit oracle + metadata ledger: **13 passed +2 subtests, 3,92 s**.
- Export `OFFLINE_EXPORTED`, kiểm lại `OFFLINE_MATCH` toàn36 ca và SHA/blob
  của oracle commit. Hai lần evaluate trong test cho JSON byte giống nhau.
- Ca âm kiểm code oracle đổi / artifact đổi bị từ chối; luật tiền kiểm biên
  trần/ngày/giờ, số 0, unknown, duplicate, promote, reboot/clock lùi.

Lệnh: `python -m server.brain.export_android_vectors --check
server/brain/android_vectors/v1` trên nhánh này, venv chung, CUDA_VISIBLE_DEVICES=.
Không mở key, API, GET usage, app, listener, model, GPU, Firefox hay adb. Không
đụng data/ thật. DB tạm ở thư mục vector, dọn sau mỗi case.

Chỉ AndroidOracleLedger áp hour7000 luôn bật và day5000; không đổi runtime PC.
Bộ này dùng ledger4fa46d0 đã được QA review, ghép vào nhánh ứng viên thành968bf78,
chưa tự gộp main. Before_go kiểm số học, luôn grants_go=false; lead phải kiểm
shop usage cả key + cấp GO riêng. Không đồng bộ hai máy.

Giới hạn: chưa export SSE/drain/session/frame lifecycle/Keystore/concurrency
Android, chưa chạy Kotlin. Prompt image chỉ byte giả cho serialize body, không
là ảnh decode hợp lệ. Các điểm này được nêu trong README, không gọi runtimePASS.
