# Kiểm lại FrameHint fixture 97313c9

**ĐẠT source/CPU, không có blocker mới** trên `97313c985d81f66254e6355eb69164a79ca18b54`, cha `762d531d41530192f2b9f619a91d2c20a925de17`. Áp đúng phương án QA `f2119f0142481c7b20736673c8f562a07585ed1f`.

- Diff chỉ fixture `test_frame_hint.py` và review/evidence. AST cả **8 body test gốc giống nguyên**, không mất assert. `SessionTests.final`, engine, ledger và production không đổi.
- Setup giữ ManualTimers, provider giả được release ngay. `final` riêng chụp draft sau event, await đúng task rồi TTS của đúng turn; outer10s bao cả gửi event/chờ completion chỉ để báo test treo. Không dùng wall3s làm hạn hoàn thành kiểm metadata; không advance clock giả để ép deadline.
- SHA source `d6261ddb0a22cedc9c3d0e223e920308484d0d3ab1ffca4621c41553e130d7db` và bốn artifact owner khớp. Probe owner gọi fixture mới trực tiếp, không thay bằng lớp override QA. Kết quả owner40PASS dưới tải được ghi riêng, không tính thành số QA.
- QA chạy độc lập tám FrameHint + late_headers/hồi quy timer/drain_summary: **30 PASS +6 subtest /1,99s**, audit `blocked_attempts=[]`. Không lặp full suite hoặc tải mới. Đợt QA trước đã tái hiện main cũ39PASS/1FAIL và kiểm phương án40PASS dưới tải; hai đợt không cộng thành một suite xanh.

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/l63-runner-review/cpu_guard.py /tmp/laqa-frame-fix-97313c9 -q -p no:cacheprovider server/brain/test_frame_hint.py server/brain/test_late_headers.py server/brain/test_late_header_fixture.py server/brain/test_drain_summary.py
```

[Source check](results/frame-hint-fix-review/source.json), [CPU QA](results/frame-hint-fix-review/cpu.json). Không sửa peer, không API/key/GPU/ADB/listener/GET. SQLite và lần treo180/500s vẫn **OPEN**, không suy fix fixture là tìm được gốc các lỗi đó. Không lập plan, lấy snapshot, giữ slot hoặc mở GO Q7; lead quyết ghép/freeze và GO riêng.
