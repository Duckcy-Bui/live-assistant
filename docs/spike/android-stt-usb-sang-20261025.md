# Sáng 25/10: đọc lại 30 câu cáp — kịch bản chuẩn bị, chưa chạy

1. Lead cấp lượt A06 + GPU/8770–8771 cho voice; bài A2 này 0đ API, chỉ STT, không mở A3.
2. APK cần build/cài: debug từ main mới nhất lead ghim sáng đó; hiện main `c8f6bf2`, Android chứa `3d886009` (= `6f08bc8`, có `ly_do`), chưa chứa Q6.
3. Q6 chưa đồng ý hoặc code chưa review/gộp: giữ ghi âm TẮT; nếu owner đồng ý, phải có server Q6 qua brain + app `6033e62b` trên main mới rồi build/cài lại.
4. Lead build từ main đã ghim: `ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 ./android/gradlew -p android --offline --no-daemon --max-workers=2 :app:assembleDebug :app:testDebugUnitTest :app:lintDebug`.
5. Lead ghi HEAD + SHA256 `android/app/build/outputs/apk/debug/app-debug.apk`, kiểm QA rồi `adb install -r` đúng file đó; giữ key, không nhập/in key.
6. Voice chép cấu hình tạm `/tmp/la-cap-sang.toml`, bật `[app.usb_stt] enabled=true`; giữ `stt_hint/shared_lock` và prompt như main, không sửa cấu hình gốc.
7. Chỉ khi Q6 được phép: lead đặt hai cờ server + thư mục700/N≤7 ngày và cờ app theo `server/voice/CAP-AUDIO.md`/`android/tools/cap-ghi-am.md`; chưa phép thì không tạo cờ.
8. Voice kiểm không có tiến trình GPU khác, 8770/8771 trống; chạy `.venv/bin/python -m server.app --config /tmp/la-cap-sang.toml --brain fake --tts fake` trên main đã ghim.
9. Voice xác nhận `/ready` ready=true, `/health` usb_stt=on ở `127.0.0.1:8770`; lưu log PC chỉ mã/chỉ số, không bật log_text/vad_trace.
10. Lead chạy `android/tools/cap-noi.sh` rồi `android/tools/cap-thu.sh day`; phải báo nối cáp/đẩy30câu, chỉ reverse8771, không in token.
11. Owner mở biểu tượng **A2 giọng**, bấm **5. Đọc 30 câu qua cáp**; nếu xin Q6 mà app báo chưa được phép ghi thì lead kiểm ACK, không tự coi đã lưu âm.
12. Owner chờ1,5s sau khi câu Wxx hiện, đọc đúng câu, giọng bình thường, máy cách miệng20–30cm; không mở app A3 hoặc bật nhìn/model.
13. Chọn một cách chốt cả bài: đọc xong im đến câu kế tiếp (5s), hoặc luôn bấm **Gửi câu này**; lead ghi cách đã chọn.
14. Owner đọc vấp vẫn tiếp tục, không bỏ/đọc lại câu; cuối bài lead ghi đúng tên `cap-30-YYYYMMDD-HHMMSS.jsonl` từ dòng nhật ký “Qua cáp: n/30… → tên file” của lượt này.
15. Trước `cap-thu.sh keo` (tự lấy mới nhất và tự chấm), lead kiểm file mới nhất `files/a2/out` đúng tên bước14; chưa khớp thì chờ/dừng. Sau kéo phải đối chiếu tên file local khớp mới dùng bản chấm/báo; giữ JSONL/CHAM700/600, không commit chữ/âm.
16. Voice báo WER tổng/toàn379từ (mục tiêu≤10%), theo hồ sơ, mã câu rejected+ly_do, luật/chỉ số log PC và trễ theo cách chốt; thiếu số giữ chưa đo.
17. Lead `android/tools/cap-noi.sh go`, bỏ cờ Q6 nếu có; voice Ctrl-C server của lượt, kiểm hết reverse8771/compute/cổng8770–8771, ghi giờ `date`, trả A06/GPU; owner tắt USB debugging/bật Auto Blocker dù Q6 bật hay tắt.
18. Riêng khi đã lưu Q6: sau khi dừng server, lead cấp slot phân tích offline; replay xoá âm từng câu thành công, dọn phần còn lại theo hạn≤7ngày; không dùng kết quả cũ hoặc coi ACKarmed là file đã lưu.
