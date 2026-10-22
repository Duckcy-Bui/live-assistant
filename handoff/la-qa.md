# Bàn giao la-qa

Cập nhật: 2026-10-22T19:27:19+07:00

- T0.2b dd82422 và T2.5 32fab7a đã gộp main. Giữ nguyên 26 ảnh/20+10 ca/30 lượt owner và template chưa đo.
- Nhận T4.4 sau chỉ đạo mới: merge main tới 9bf9ab4 (fast-forward), worktree la-qa sạch. Bộ server/app/tests chạy thật localhost với voice/brain giả: 39 pass/10,60 s; không API.
- Đang chuẩn bị bench/timing, click fixture/tool, cập nhật G2-TEST-PLAN theo L-11/L-13/L-14. L-14 mốc tts_first_byte_ms là lúc server gửi byte xuống, khác vendor-first-byte; end-to-end=playback_start_ms+output_latency_ms-speech_end_ms. Thiếu calibration giữ null.
- Đã nhắn frontend về ping/timing/unchanged và voice về click. Click-mic gồm output+âm truyền+input; không gán roundtrip thành output nếu chưa có correction. Chờ voice chốt capture interface, không đổi thiết bị hệ thống.
- Tiếp: code/test công cụ đo offline, update plan, rồi test trên commit tích hợp mới khi owner báo. Chưa có vòng module thật/main T4.1–T4.3, chưa đo loa thật hay API; thiết kế chờ chủ duyệt.
- Lệnh: `.venv/bin/python -m pytest -c tests/pytest.ini`; `.venv/bin/python -m pytest server/app/tests -q`. .venv đã cài deps server/app/requirements.txt bằng pip cache ~/.cache.
- Ownership QA tests/ bench/ + watchdog; không sửa module owner, không w1:pN/w2, không key, không hệ thống.
