# Bàn giao la-qa

Cập nhật: 2026-10-22T19:09:25+07:00

- T0.2b review: commit dd82422, 76 test pass. Đã báo lead đúng hash sau khi đính chính một tin placeholder. Hỗ trợ quota Claude 5-hour/weekly/opus/session + Asia/Saigon, giờ tương đối Codex, lịch ở dòng kế; neo lần thấy đầu. Code timer cây chính do lead gộp.
- T1.6/T0.2 đã được lead nghiệm thu, gộp và bật timer; QA không đổi runtime/unit cây chính.
- Đang T2.5: kế hoạch tests/G2-TEST-PLAN.md dựa acceptance.md và g2-owner-session.md main + voice/websocket branch. Chuẩn bị tests/fixtures/g2/: 20 ca hướng dẫn chia đều 4 hồ sơ + 10 ca giới hạn; bộ 30 lượt A–J ×3 cho owner riêng. Ảnh vẽ bằng code, không ảnh cá nhân/API. Kết quả model chưa chạy, bảng chấm để chưa đo.
- Đã đọc L-01, L-02/L-03, L-04, L-08/L-09. Dùng profile code/nestwidget/viet-tai-lieu/chung theo L-08; phát hiện ví dụ wire contract còn docs/general, cần lead xác nhận cập nhật.
- Tiếp theo: tạo dữ liệu/PNG, QA render bằng contact sheet, kiểm manifest + template, ghi plan, commit và báo lead.
- Test: `.venv/bin/python -m pytest -c tests/pytest.ini`. Fixture generator cần Pillow cài riêng .venv, không cài hệ thống.
- Phạm vi: tests/, bench/, ops/watchdog* trên nhánh la-qa; status/handoff/TASKS ở cây chính. Không đọc key, API thêm 0đ, không đụng pane w1:pN hay w2.
