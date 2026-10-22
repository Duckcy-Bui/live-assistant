# Bàn giao la-qa

Cập nhật: 2026-10-22T19:21:22+07:00

## Đã xong / đang chờ
- T1.6/T0.2 đã được lead nghiệm thu, gộp, systemd observe pass và bật timer. QA không sửa runtime cây chính.
- T0.2b commit `dd82422`: 76 test pass; quota Claude usage/5-hour/weekly/opus/session, Asia/Saigon, reset dòng kế, giờ không timezone theo máy, relative Codex neo lần thấy đầu. Commit đã là ancestor của main lúc kiểm tra; lead sở hữu việc review/gộp code timer.
- T2.5 commit `32fab7a`, chờ review: tests/G2-TEST-PLAN.md và tests/fixtures/g2/. Worktree la-qa sạch sau commit.
- Bộ GĐ2: 26 PNG 1280×720 tự vẽ bằng Pillow, 20 ca hướng dẫn chia 5 ca mỗi profile L-08, 10 ca giới hạn, 30 lượt owner A–J ×3 vòng. cases.json/owner-turns.csv có câu hỏi, expected, setup; grading-template.csv tất cả chưa đo. Có SHA256SUMS, viewer chỉ ảnh, contact-sheet.
- 82 test pass (76 nền/watchdog + 6 kiểm cấu trúc fixture), git diff --check pass. Đã xem contact-sheet và ảnh general-03 đủ cỡ, không thấy cắt chữ. Chưa mở viewer trong browser, chưa gọi model/chạy tích hợp/owner; không coi test cấu trúc là chất lượng model.

## Căn cứ / điểm cần lead chốt
- Plan đọc acceptance.md/g2-owner-session main, voice/websocket trên nhánh owner, có 7 Git blob truy xuất được. Dùng manifest mới và WER 30 câu/379 từ sau a7a4e61 (W09–W16 mới).
- L-10: interrupt chỉ hủy lượt; session_stop Dừng phiên chặn nghe/nhìn/API; startup cần thao tác mới. Có bổ sung test dự phòng TTS L-12 (coral→Gemini→Piper) dưới dạng kế hoạch, chưa thực thi.
- Đề nghị lead chốt ngoại lệ B6: WS reason5 vẫn gửi frame khi speech_start dù ảnh đứng yên. Chốt mapping L-01 speech_end_ms là âm cuối, turn_final_ms riêng; wire ví dụ chưa đủ mapping. Chốt playback/calibration loa thật trước owner.
- Mũi tên vàng trong ảnh là vẽ sẵn, không phải proof cursor capture. 3 thẻ owner C yêu cầu con trỏ thật di chuyển tới nút KHÁC mũi tên vẽ, setup ghi trước; nếu stream không có cursor thật không ghi đạt G2-05. L01 không gửi placeholder; L02 pause rồi chỉ đổi hình cục bộ; L03 ngắt/xóa frame.

## Bước tiếp theo
- Lead review/gộp `32fab7a`, xử lý các điểm contract khi thiết kế. Sau đó QA nhận việc test tích hợp bản gộp khi module/app sẵn sàng và giao diện được duyệt.
- Không gọi API thật trước khi lead xác nhận ngân sách toàn team + dữ liệu/nơi nhận. Không tự đọc/gửi w1:pN (NestWidget held), các pane riêng hay w2. Không thay thiết bị âm thanh hệ thống.
- API thêm trong T0.2b/T2.5: 0đ. Chỉ ghi code/asset trong project, pip cache ~/.cache; không cài hệ thống.

## Lệnh test / xem nguồn
Trong /home/duckcy/work/live-assistant/.worktrees/la-qa:
```bash
.venv/bin/python -m pytest -c tests/pytest.ini
.venv/bin/python tests/fixtures/g2/build_fixtures.py
```
Generator cần Pillow (tests/fixtures/g2/requirements.txt); chỉ dựng lại source/template, không ghi kết quả thật vào fixture. Mở tests/fixtures/g2/viewer.html trong Firefox chỉ để chia sẻ ảnh; đáp án để cửa sổ khác không chia sẻ.
