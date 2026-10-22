# Bàn giao la-frontend

Cập nhật: 2026-10-22 18:47:26 +0700

## Đang làm
T1.4 (prototype trang Firefox). Phần agent đã xong, trạng thái `review`. Chờ la-lead review và chủ dự án mở thử theo mục 3 của `docs/spike/frontend.md`.

## Xong đến đâu
- Nhánh `la-frontend`, commit `032c8f6` (worktree `.worktrees/la-frontend`).
- `web/`: trang tĩnh, `serve.py` (chỉ 127.0.0.1:8770), luật gửi khung trong `frame-diff.js`, micro → PCM 16 kHz Int16 gói 20 ms trong `pcm-worklet.js` + `resampler.js`, nhịp lấy mẫu trong Worker.
- Chưa nối WebSocket/máy chủ. Khung và âm thanh chỉ đo trong trang.
- Số đo nguồn giả: JPEG 1280×800 ≈ 36 KB; màn hình đổi mỗi 10 s → mỗi cảnh 1 khung, con trỏ không làm gửi thêm; đổi liên tục → trần ≈15 khung/phút; micro 50 gói/giây ở 48 kHz.

## Bước tiếp theo
1. Nhận kết quả mở thử của chủ dự án (con trỏ có hiện trên Wayland không, tab nền, file JSON số đo 5 phút). Cập nhật mục 5–6 của `docs/spike/frontend.md`, chỉnh ngưỡng nếu cần.
2. T2.3: giao thức WebSocket (khung JPEG, PCM 20 ms, lệnh ép gửi khung khi người dùng nói xong, tạm dừng nhìn/nghe).

## Lệnh test
```bash
cd /home/duckcy/work/live-assistant/.worktrees/la-frontend
node --test web/tests/*.test.mjs                               # unit, 12 test
node web/tests/smoke-firefox.mjs                               # Firefox headless, nguồn giả, ~40 s
SMOKE_DOI_MOI=500 SMOKE_GIAY=40 node web/tests/smoke-firefox.mjs  # màn hình đổi liên tục
python3 web/serve.py                                           # mở http://127.0.0.1:8770/ (thêm ?nguon=gia để thử không cần màn hình thật)
```
Smoke test không gọi API, không dùng màn hình hay micro thật.
