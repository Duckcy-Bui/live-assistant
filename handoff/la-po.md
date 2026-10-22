# Bàn giao la-po

Cập nhật: 2026-10-22 20:34:38 +0700.

## Đang làm

- T4.9 (`7d0f792`) đã được la-lead review đạt/gộp main (`5068ac0`).
- Bắt đầu T4.14: chỉ sửa `docs/spec/g2-quickstart.md` và `docs/spec/g2-owner-session.md` trên nhánh la-po, merge main trước khi viết.
- Nội dung: launcher bin/live-assistant, chờ /ready/CSP/Firefox/Ctrl+C; cửa sổ 5 s/gửi ngay; hai cách viết nghĩ kỹ/nghĩ kĩ; L-21; TTS dự phòng và giới hạn STT giọng tổng hợp.
- Đang đọc nguồn hiện hành, chưa sửa tài liệu, chưa chạy app/API hoặc thao tác hệ thống.

## Bước tiếp theo

- Đối chiếu docs/decisions.md và docs/spike/t4.6-lead-selftest-20261022.md cùng launcher.
- Sửa hai tài liệu, rà cấu trúc/link/nội dung và git diff --check; commit, chuyển review, gửi hash la-lead.

## Lệnh kiểm tra

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po diff --check
git -C /home/duckcy/work/live-assistant/.worktrees/la-po diff -- docs/spec/g2-quickstart.md docs/spec/g2-owner-session.md
```
