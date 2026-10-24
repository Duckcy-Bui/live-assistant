# Brain suite — lần trượt không còn traceback

Lead báo candidate 0757634 + b75796c + 80fa0b9: một lần 1 failed/641 passed,
582 subtest, 72,93 s; hai lần sau 642/642. Không còn tên test/traceback.

Kiểm trên main đã ghép da852044 bằng worktree mới la-brain-t570-ready,
CPU với CUDA_VISIBLE_DEVICES= và PYTHONDONTWRITEBYTECODE=1,
pytest -q -p no:cacheprovider server/brain, lưu JUnit từng lần.
**5/5 lần đạt 657 test +3156 subtest**; 61,09 /66,97 /67,44 /57,77 /72,77 s.
Số ca tăng do main đã thêm kiểm exposure và helper peer; không coi số mới
là bằng chứng đã tái hiện đúng candidate cũ.

Helper audit đoán MAIN theo .worktrees là script check_t570_price_paths_offline.py,
không nằm trong collection mặc định test_*.py. QA qa_review.py cũng không được
thu trong lệnh server/brain. Vì vậy chưa có bằng chứng lỗi do helper đó.

Rà thấy test_runtime fast_primary dùng hedge40ms thật. Probe làm chậm admission
60ms, chạy nguyên test 3 lần và ManualTimers 3 lần: cả6 đạt. Không coi giả thuyết
thời gian này là nguyên nhân; không sửa test hoặc production thiếu bằng chứng.
Probe nhỏ chạy lúc cuối lần5; không tạo tải nhân tạo hoặc worker/model/network.

Kết luận: **CHƯA TÁI HIỆN, chưa biết tên hoặc gốc lỗi 00:47**. Không báo đã sửa.
Log/JUnit và probe ở brain-flake-20261025/. Nếu xảy ra lại, giữ JUnit và toàn bộ
traceback trước khi rerun; tiếp tục từ đúng tên test/order đó. Không API/key/GPU.
