# Lô 3 — review chéo frontend

Candidate **e5a38810227fa069eaccf567f1585f54e0045ba5**, nền **e0d76c9942ad1e8c1f25e2fe49ff82fb2fc604bd**. Pick sạch lên main tại lúc review **2d360e3134bf0d5a1e7352e71cfb09eaa6f84fed**, integration **8e7106cf0846fff3b63c6622ff5c43cda4acc5bd**. Năm file test khớp byte candidate. Không sửa source peer. Main tại lúc ghép chưa có lô2 frontend; kết quả dưới đây thuộc pin integration này.

## Đối chiếu độc lập

Own checker AST chỉ chuẩn hóa đúng import FIXTURE_TIMEOUT_S và13tham số watchdog, rồi so TOÀN module: mọi logic còn lại và108assertion giữ. Có một guard ở trong assertTrue(to_thread(eof.wait,guard)); assertion này được so sau chuẩn hóa tham số fixture, không gọi rawAST của nó là không đổi. Giá trị fixture10 được đối chiếu tại test_session.py. Diff candidate chỉ5testfiles và reviews/evidence.

| File / dòng sau sửa | Guard | Lý do chỉ là watchdog fixture |
|---|---:|---|
| test_finish_reason.py:65/70/71/84 | 4 | Chờ consumed/EOF/drain; engine và provider timeout_factory vẫn ManualTimers |
| test_t4100_review.py:45/53/66 | 3 | Chờ TTS entered/watchdog task/session_stop; mốc4/15,9/16,01 và final12s giữ |
| test_observe_cursor.py:38 | 1 | Chờ provider entered trước thay frame; ManualTimers/FakeClock giữ |
| test_tts_request_metadata.py:54 | 1 | Chờ deferred Event; còn kiểm chưa có row trước promote, bucket/tiền sau |
| test_t570_stop.py:44/77/101/103 | 4 | Watcher/started/EOF/finish của pipe+process giả; chặn admission ngay sau EOF và chưa cleanup trước finish giữ |

Không đổi Policy, clock/advance, dữ liệu, nhịp fake, thứ tự barrier, ledger hoặc code sản phẩm. Các deadline nghiệp vụ giữ nguyên qua phép so toànAST.

## Kiểm

- Own AST:108assert/13guard,5file byte khớp candidate. Script chỉ AST/file/git source, không tạo engine/store/session.
- Chạy lại checker candidate: hai probe cursor (entered trước đổi frame; thiếu entered vẫn timeout), PASS/audit[].
- Focused5file:26PASS+31subtest/1,82s/0fail-error-skip,audit[].

**ĐẠT source/CPU**, không có góp ý cần sửa trong phạm vi lô3.

| Lượt reviewer | Kết quả | Thời gian pytest | Audit |
|---|---|---|---|
| Brain thường | 787 PASS +3194 subtest, 4 SKIP, 0 fail/error | 105,77s | [] |
| Brain cùng core0 với một worker CPU | 787 PASS +3194 subtest, 4 SKIP, 0 fail/error | 188,29s | [] |

Worker PID2374471 READY trước pytest, user121.92s/system0.04s, terminate/wait exit-15 sau suite. Bốn skip đều là lịch tích hợp opt-in sẵn có tại main2d; không thêm skip. JUnit3985 gồm3194subtest; không gọi là3985test độc lập. Máy dùng chung, lượt thường không thêm tải chủ động của reviewer.

Lệnh suite chuẩn: `CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m server.brain.reviews.check_t584c_offline <output-moi>`. PYTHONPATH không đặt. Controller tải kèm bằng chứng, đổi ROOT/OUT khi chạy checkout khác. Own AST: chạy artifact source-check.py.txt bằng Python, tham số checkoutROOT và outputJSON mới.

Bằng chứng/SHA trong `server/brain/reviews/waits-lot3-frontend/`: source-check+JSON, pin, checker peer rerun, focused/full stdout+JUnit nén, audit và controller. Audit pytest/probe thuộc tiến trình hiện tại, không bao mọi subprocess hoặc thay sandbox hệ điều hành. Source-check riêng chỉ đọc source; không gắn audit runtime vào nó.

Đây là source/CPU fixture; chưa runtime/thiết bị/API/GO, không kết luận hết toàn bộ flake. Không API thật/key/GPU/adb/tự merge/push. Lead chỉ lấy commit review riêng này; candidate e5 cần gộp riêng, không pick candidate qua reviewbranch.
