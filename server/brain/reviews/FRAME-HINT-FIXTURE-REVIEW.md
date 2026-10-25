# FrameHint: chờ kết quả fixture, không chấm deadline bằng giờ máy

Theo lead 10:19 và đề xuất QA `f2119f0142481c7b20736673c8f562a07585ed1f`.
Chỉ sửa `test_frame_hint.py`: fake provider được release ngay trong setup;
`final` riêng giữ task draft sau khi gửi event rồi chờ task và TTS của đúng lượt.
Engine vẫn dùng ManualTimers; outer 10 s là chốt chống test treo.
Không sửa helper SessionTests dùng chung, assertion 8 ca, production hay ledger.

QA đã tái hiện nguồn cũ 39 PASS/1 FAIL dưới tải (wall 3 s ở SessionTests.final).
Đó là bằng chứng QA; lần kiểm của owner ở đây chỉ chạy nguồn đã sửa.

Owner chạy 8 ca gốc × 5 = **40 PASS, 8,17 s**, đồng thời một pytest property
ngân sách trên cùng CPU 10: **1 PASS + 2560 subtest, 11,82 s**.
Hai audit đều `blocked_attempts=[]`; cấm key/data thật, socket và worker.
Probe gọi trực tiếp lớp FrameHintTests đã sửa, không override fixture bằng lớp QA.
Không chạy lại full suite hoặc lịch 69/4/72. Không API/GPU/adb.

Log nén, probe và SHA: [frame-hint-fixture/evidence.json](frame-hint-fixture/evidence.json).
Để phát lại: chép hai file `.py.txt` ra scratch thành `cpu_guard.py` và
`test_frame_load.py`; dùng venv chính, `CUDA_VISIBLE_DEVICES=` và
`PYTHONDONTWRITEBYTECODE=1`, `taskset -c 10`. Gọi guard với ROOT worktree,
`-q -p no:cacheprovider <scratch>/test_frame_load.py`; đồng thời gọi guard với
`server/brain/test_usage_corrections.py::UsageCorrectionsTests::test_random_event_orders_never_reduce_exposure_or_admit_over_cap`.

Giới hạn: đây là bằng chứng fixture CPU; chưa xác định gốc SQLite hoặc lần
lead chờ 180/500 s, không đổi timeout hay kết luận độ trễ production.
