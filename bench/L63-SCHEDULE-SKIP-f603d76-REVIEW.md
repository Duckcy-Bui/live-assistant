# Review tách lịch L63 dài sang opt-in

**ĐẠT source và CPU tập trung** trên `f603d768ab1660cc5f319a9312c3ff6ac87a0cf4`, cha `5889e1dfead8de0e71d71643eb4af4b2c70998b8`. Không thấy mất test tiền/guard; không chạy lại lịch dài.

- Collect toàn `server/brain` ở cha, bản mới mặc định và bản mới có `--run-l63-schedules`: **cùng 732 node ID**, SHA danh sách `b2abc9bfb373d9a224fb03c928d4a8b7c2c04229a993d4cc78bc1111da33b2f3`. Không xoá, deselect hay đổi tên test.
- Cha không skip; bản mới mặc định đúng **3 skip**: `FullScheduleTests` lịch69, Q7 và Q8. Chỉ class này có marker `l63_schedule`; lý do skip in rõ cờ cần bật. Bật cờ khôi phục cả ba, collect không còn skip. Cả **729 node còn lại không bị skip**, gồm iterator, tiền, quỹ và guard.
- Source chỉ thêm marker vào class lịch dài, hook đăng ký option/marker và skip khi thiếu option. Body/assert/test tiền không đổi. `runtime_memory_in_test_directory` vẫn nguyên; không đổi timeout, ledger, admission, runtime hay cấu hình sản phẩm.
- Helper `server/brain/reviews/check_l63_runner_offline.py` luôn truyền cờ opt-in cho `pytest.main`, nên lệnh audit đầy đủ chủ đích vẫn chạy cả ba lịch. QA chỉ đọc helper, không gọi nó trong lượt review nhanh này.
- Tập mặc định study, metadata, provider-policy, full-schedule-file và CLI-enabled: **52 passed + 7 subtests, 3 skipped / 13,84 s**, audit `blocked_attempts=[]`. Hai iterator unit vẫn chạy. Các kiểm quỹ/cap, ACK/connection/unknown, provider-error và CLI/GO trong tập này không bị ẩn cùng lịch dài.

[Evidence](results/l63-skip-review/check.json), [collector chỉ đọc](../tests/fixtures/l63-skip-review/collect.py). Lệnh kiểm tập trung:

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/l63-runner-review/cpu_guard.py /tmp/laqa-l63-skip-f603d76 -q -rs -p no:cacheprovider server/brain/test_t570_study.py server/brain/test_stt_metadata.py server/brain/test_t570_provider_policy.py server/brain/test_t570_full_schedule.py server/brain/test_t570_cli_enabled.py
```

Collector chạy ba lần bằng process riêng, `--collect-only`, cấu hình đúng peer; không thực thi test dài. Inventory đầy đủ nằm trong `.scratch/l63-skip-f603d76/`, evidence ghim số lượng/SHA/ba tên skip. Không GPU/API/key/ADB/listener/worker thật; không chạy full brain lần nữa để tìm kết quả xanh. Con số full729PASS/3163sub và lịch trước123,76s trong commit là bằng chứng owner, không nhận thành số QA.

**Giới hạn giữ mở:** tách lịch dài không giải thích treo >500 s, lỗi observe fixture 2 s hay `database is locked`. Failure gốc còn nguyên trong evidence owner; QA không tăng timeout, sửa ledger hoặc coi ba skip là đã chữa các lỗi đó. Kết luận này chỉ về phạm vi collection/test selection, không phải GO hay nghiệm thu runtime.
