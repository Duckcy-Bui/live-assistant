# test_runtime — thời gian nghiệp vụ giả

Nền 4370f9c9 (đã có lô 5 ở 17a7ea40). Chỉ sửa test_runtime.py + report/evidence. Không runtime, policy sản phẩm, ledger hay config.

- :23–40 FakeProvider thêm timers tùy chọn, mặc định giữ asyncio.wait_for cũ; chỉ hai ca được giao dùng ManualTimers.
- :78 hedge thắng: giữ delay .3/.001, policy hedge .04/chữ đầu .2/tổng .4; chờ alarm đăng ký rồi advance .041 để mở hedge, chờ alarm provider hedge .042 rồi advance .002 để nhận chữ. Primary còn sống cho tới release/drain, assertion tiền/đóng/unknown giữ nguyên.
- :136 không hedge: chờ provider và timer .02/.4/10 đăng ký, advance .021; vẫn phải báo first_text_timeout và chỉ đóng transport sau release/drain.
- Guard wall 10 s chỉ chống fixture treo; không tự làm deadline nghiệp vụ tiến. finally cancel/gather task nếu chưa xong. Không đổi các ca lô 5; giữ đủ 44 assertion-call AST (so đa tập, vì vị trí lồng try thay đổi), Policy/replace AST giống nền.

Owner chạy toàn server/brain lượt **thường** qua check_t584c_offline.py: **787 PASS + 3194 subtest, 4 SKIP**, 158,11 s, audit[]. Không CPU hog/tạo tải; không gọi lượt này là load test. Không API/key/GPU/adb. Không suy toàn bộ fixture thời gian đã hết flake. Log/JUnit/audit/SHA ở runtime-policy-timers/.

Lệnh: CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python server/brain/reviews/check_t584c_offline.py /tmp/output-moi server/brain
