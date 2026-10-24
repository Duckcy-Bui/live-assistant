# A4 sáng — lead thao tác PC, owner thao tác điện thoại

Đối chiếu main `bd07637d`; đây là hướng dẫn, chưa cấp GO/slot A06. Chỉ chạy khi lead chốt bản, quỹ/headroom, cùng key/ngày và các cổng chuẩn bị; không dùng dữ liệu cá nhân.

1. Lead làm từ cây main sạch của lượt: `cd /home/duckcy/work/live-assistant`; ghim `git rev-parse HEAD`, cấu hình/giá/bộ ảnh/rubric và APK cuối, không đổi bản giữa buổi.
2. Lead đặt `A4_SERIAL` đúng máy được giao, `A4_RUN_ID` mới và `A4_DIR` tuyệt đối trong repo cho buổi mới; tạo thư mục 0700/tệp 0600, không tái dùng file cũ; `umask 077` cho toàn bộ lệnh sau.
3. Chuẩn bị shell: `export ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21`; `ADB="$ANDROID_HOME/platform-tools/adb"`.
4. Build/kiểm bản main: `./android/gradlew -p android --offline --no-daemon --max-workers=2 :app:assembleDebug :app:testDebugUnitTest :app:lintDebug`.
5. Owner mở khóa, bật USB debugging và cho phép đúng PC; lead ghi HEAD/SHA/giờ và QA vào hồ sơ: `sha256sum android/app/build/outputs/apk/debug/app-debug.apk`; sau khi lead giao lượt cài, `"$ADB" -s "$A4_SERIAL" install -r android/app/build/outputs/apk/debug/app-debug.apk`; không gỡ app/key.
6. Team nối cáp/Whisper theo [hướng dẫn cáp](android-cap-guide.md), giữ stt_hint tắt, không mở máy chủ thứ hai; chỉ dùng giọng Google offline trên điện thoại.
7. Trước GO: hoàn tất bài WER owner đủ 30 câu ở A2 riêng (không model), QA lưu `wer.json` đúng schema [tool A4](../../bench/ANDROID-A4-TOOL.md); dừng bài A2 trước phiên A4.
8. Trên đúng APK cuối, tắt khung nổi, xác nhận hiệu chỉnh 0đ đủ 15 ảnh theo [android-a4-cases.md](android-a4-cases.md); thiếu bằng chứng setup thì chưa mở lượt model.
9. Lead HOLD mọi việc trả tiền khác trên key, kiểm quỹ team/ngày/giờ và baseline; ngay trước buổi: `.venv/bin/python -m server.voice.spike.shop_usage --no-ledger --out "$A4_DIR/usage-before.json"`; lỗi thì dừng, không tự retry.
10. Lead cấp GO riêng A4: `android/tools/a3-doi-soat.sh go --run-id "$A4_RUN_ID" --cap-vnd 1000 --out "$A4_DIR/go-applied.json" --apply --serial "$A4_SERIAL"`; chỉ tiếp khi readback khớp cap1000/run; lỗi hoặc GO cũ tồn tại thì báo lead, không ghi đè.
11. Chỉ sau GO, owner mở Live Assistant, bấm **Tắt khung nổi** nếu đang bật và giữ tắt suốt A4; hồ sơ **Chung**, Haiku 5.5; bấm **Bắt đầu**, cho phép micro/thông báo khi được hỏi; chưa đọc câu hỏi.
12. Khi phiên đã bật mới có **Chọn ứng dụng**: chọn **Một ứng dụng → Ảnh mẫu A4**, mở màn **Ảnh mẫu A4** ngang một ảnh/lần; kiểm nhãn **Qua máy tính (cần cắm cáp)** và nguồn ảnh sẵn sàng; không nói câu thử ngoài bộ.
13. QA đánh dấu ca/attempt trước mỗi câu, ghi SID/turn/request thật; owner đọc đúng 10G01–G10 rồi 5L01–L05 theo bộ, không đọc mã/đáp án; G01→G02 cùng phiên, đổi A→B; chạm cạnh phải/trái để đổi ảnh.
14. Mỗi request ảnh phải cùng snapshot/seq: sau vẽ≥0ms, nearest đúng/hoa0, gap≥0,00010, khop_anh≥0,99990; L04 đúng limit-black. Thiếu giữ UNASSESSED, không tự hạ ngưỡng hoặc bỏ ca.
15. Chờ nói xong một nhịp rồi hỏi tiếp; tối đa 15 request/cap1000, không hỏi lại/chạy bù/làm nóng. Mất cáp, lỗi/quỹ thiếu hoặc owner yêu cầu: **Dừng phiên**, ghi phần chưa chạy UNRUN.
16. Hết bộ bấm **Dừng phiên**; giữ app/PC để đọc nốt tiền, không force-stop. Người giữ máy xác nhận mọi transport/settlement đã xong; reserved=0 riêng lẻ chưa chứng minh drain.
17. Chỉ sau xác nhận drain: `android/tools/a3-doi-soat.sh collect --run-id "$A4_RUN_ID" --out "$A4_DIR/ledger.json" --apply --serial "$A4_SERIAL" --drain-clean`.
18. Lead chụp sau drain/thu sổ, cùng key/ngày/tỷ giá: `.venv/bin/python -m server.voice.spike.shop_usage --no-ledger --out "$A4_DIR/usage-after.json"`; xác nhận shop cập nhật, thiếu thì chưa kết luận.
19. QA chép câu hỏi/đáp thật vào `conversation.json`, giữ nguyên WER/kể cả rejected; hoàn tất `rubric.json` cap1000/cost_max_requests15 và `export-plan.json` theo [schema exporter](../../android/tools/a4-xuat-log.md): SHA bytes cuối hội thoại/rubric, request/attempt thật, hai xác nhận thủ công, không chữ hội thoại trong plan.
20. Xuất chỉ log tag LA-A3/PID app, không log thô/chữ: `android/tools/a4-xuat-log.sh --collect --serial "$A4_SERIAL" --plan "$A4_DIR/export-plan.json" --ledger "$A4_DIR/ledger.json" --out-dir "$A4_DIR/normalized"`; PID đổi/mơ hồ thì BLOCKED, không ghép đoán.
21. Đối soát offline: `android/tools/a3-doi-soat.sh compare --go "$A4_DIR/go-applied.json" --ledger "$A4_DIR/ledger.json" --usage-before "$A4_DIR/usage-before.json" --usage-after "$A4_DIR/usage-after.json" --expected-cap-vnd 1000 --max-requests 15 --out "$A4_DIR/comparison.json"`.
22. QA lập `review.json` theo binding/SHA mapping cuối và bằng chứng nghĩa thật; không auto PASS. `normalized/timing.json` chưa hiệu chỉnh/xác nhận thì latency UNASSESSED; chỉ thêm `--calibration` khi có hiệu chỉnh riêng đã duyệt và đủ binding, không lấy callback làm âm loa.
23. Chấm bằng `bench/android_a4.py` qua module: `.venv/bin/python -m bench.android_a4 --rubric "$A4_DIR/rubric.json" --conversation "$A4_DIR/conversation.json" --mapping "$A4_DIR/normalized/mapping.json" --review "$A4_DIR/review.json" --wer "$A4_DIR/wer.json" --timing "$A4_DIR/normalized/timing.json" --ledger "$A4_DIR/ledger.json" --before "$A4_DIR/usage-before.json" --after "$A4_DIR/usage-after.json" --go "$A4_DIR/go-applied.json" --out "$A4_DIR/a4-result.json"`.
24. Sau drain, kể cả BLOCKED/chưa đủ: lead gỡ GO của đúng buổi bằng `"$ADB" -s "$A4_SERIAL" shell run-as vn.live.assistant rm -f files/go/a3-run.json`; không xóa ledger/bằng chứng hoặc tái kích hoạt run.
25. Team gỡ cáp theo hướng dẫn; owner tắt **USB debugging**, bật lại **Auto Blocker**. Lead kết thúc HOLD sau đối soát; MATCH tiền/source PASS không tự là nghiệm thu A4, phần thiếu giữ UNASSESSED/UNRUN.
