# Bàn giao la-qa

Cập nhật: 2026-10-22T20:10:52+07:00

## Đang làm
T4.4 hoàn thiện trên bản gộp. Đã merge main 296a8c6 rồi 40efb13 (L-26), HEAD QA b756b59. L-23 đã thỏa; không merge thêm nhánh WIP.

## Bằng chứng mới
- 7 ca tích hợp QA mới PASS: AppSession + BrainSession + Engine + AsyncProvider + Ledger thật, HTTP MockTransport, cổng voice/page giả.
- Kiểm ảnh tĩnh xác nhận lại qua tuổi 5s, promote không gọi LLM lần hai, không upload JPEG lần hai, không phát trước final; thiếu ACK/wrong seq/timeout không gửi cache và có notice; resume hủy chờ ảnh trước HTTP/tiền; pause không xin ảnh; phí discard giữ lại và final chỉ tính một lần.
- Sửa ca truncated-stream QA: tắt hedge riêng để assert reserve 1 attempt. Default mới bật hedge đúng L-11.
- Bộ owner L-25 đã thay assert thời gian hẹp; lỗi trước là 44ms >40ms, đã báo brain.
- Runner đang mở rộng session/config và --qa-root để chạy test QA chưa gộp với runtime main. Assert đường dẫn module server thuộc root được kiểm, không lẫn runtime worktree QA.

## Còn lại
Chạy đủ report mới trực tiếp main40efb13, cập nhật plan/README, commit và báo lead. Không gọi API thật, không đọc key, không thay thiết bị. Browser iab unavailable; click DSP pass không chứng minh trang hoặc đo loa/micro. G2-01..05 vẫn UNRUN cho buổi nghiệm thu T4.6.

## Lệnh
```bash
.venv/bin/python -m pytest -c tests/pytest.ini tests -q
.venv/bin/python -m bench.run_g2_checks --root /home/duckcy/work/live-assistant --qa-root /home/duckcy/work/live-assistant/.worktrees/la-qa --output bench/results/t4.4-main-40efb13.json
node --test bench/calibration/dsp.test.mjs
```

## Việc đã bàn giao
Watchdog 81b4800 được lead cherry-pick ec3367e; 76 test watchdog trên main, timer chạy bản đó. Các phần cũ T1.6/T0.2/T0.2b/T2.5 đã gộp. QA6a4b9dc/a6fd709 chứa bộ đo L-21/click, runtime budget tests và runner; chưa đủ nghiệm thu live.
