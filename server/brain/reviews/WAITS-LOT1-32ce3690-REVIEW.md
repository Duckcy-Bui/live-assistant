# Lô 1 chờ fixture brain — ĐẠT source/CPU

Pin source `32ce3690f1e64a011a16fa930ba745f5b90edf43`, probe `b056a16243828eb5fd58848d0917c15acece2e8d`, nền `1a9356cd`. Không có lỗi chặn trong phạm vi hai file test.

- `test_observe.py:113–120`: finish chờ task observer rồi từng TTS bằng shield; watchdog fixture 10 giây bao cả hai. Lỗi task vẫn truyền ra, watchdog vẫn bắt treo, không hủy task sở hữu qua shield; teardown hiện hành đóng brain và drain.
- `test_observe.py:204,305`: chỉ hai ca cửa busy/draft và tuổi tương tác trang thay engine timers bằng ManualTimers. Các ca này kiểm quyền/cửa/tuổi FakeClock, không kiểm hạn LLM; không tự hết hạn do máy bận. Mọi bước kiểm cũ giữ nguyên.
- `test_probe_t540.py:265–278`: chờ Event reading, giữ hai lần cancel và kiểm slot/task/stream/usage trước khi cho EOF. Sau EOF vẫn kiểm một POST, stream đóng, slot nhả, state không complete. Watchdog ngoài 10 giây là giới hạn fixture; không sửa drain nghiệp vụ. Finally mở EOF rồi chờ task ngay cả khi assertion lỗi.
- Diff source chỉ hai file test; engine/ledger/timeout/policy sản phẩm không đổi. AST đối chiếu giữ 22 test/112 assertion observe và 18 test/86 assertion probe; tổng 198 assertion.

## Kiểm độc lập

| Lượt | Kết quả | Thời gian |
|---|---|---|
| Brain thường, không thêm tải chủ động | 787 PASS, 4 SKIP, 3194 subtest PASS | 150,40 s |
| Brain + một vòng tính toán riêng ghim cùng CPU 0 | 787 PASS, 4 SKIP, 3194 subtest PASS | 185,85 s |

Cả hai dùng `check_t584c_offline.py`: audit key/data thật và socket trong tiến trình pytest, blocked=[]; subprocess không nằm trong audit này. Bốn skip là lịch dài opt-in hiện hành, không bỏ thêm test. Máy dùng chung vẫn có tải khác trong lượt thường. Tiến trình tạo tải đã terminate/wait, không để lại.

Probe frontend chạy lại: bốn ca Future/Event (chờ observer rồi TTS, truyền lỗi, watchdog cả hai), đạt. Probe reviewer thêm: tiêm lỗi assertion lúc đang chờ EOF, vẫn trả đúng lỗi, task sở hữu hoàn tất và slot nhả. Probe này dùng runner/ledger thật trong temp cùng HTTP/key giả; audit=[]; không API/GPU/adb.

Bằng chứng: [manifest/SHA](waits-lot1-32ce3690/manifest.json), log/JUnit nén, audit, script và kết quả trong cùng thư mục. Lệnh suite từ worktree tại pin probe:

```bash
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python server/brain/reviews/check_t584c_offline.py /tmp/thu-muc-moi server/brain
```

Giới hạn: hai lượt này không chứng minh mọi flake đã hết; không suy runtime/acceptance hoặc sửa deadline nghiệp vụ. M1 rò FD là review riêng, không thuộc lô này.
