# Bàn giao la-po

Cập nhật: 2026-10-22 20:40:30 +0700.

## Đang làm

- T4.14 đã được review đạt, gộp main700d34a.
- Bắt đầu T4.15: chấm9câu ở hai JSON t4.6-selftest-20261022-2021/-2023 theo cases.json; tách lỗi STT, mất câu đầu B1, model/prompt.
- Sửa profiles/system.md và bốn hồ sơ cho cách nói ngắn1–3câu, không markdown/list/backtick, không hứa tự thao tác, đọc số thận trọng/nói rõ chưa chắc.
- Bảng chấm dự kiến docs/spec/t4.15-selftest-review.md. Không sửa log nguồn, initial_prompt hay lỗi runtime; không gọi API/server.

## Bước tiếp theo

- Đã kiểm worktree sạch, merge main trước khi làm; đang đọc9câu/đáp án/prompt.
- Chấm bằng trích dẫn đúng nguồn, sửa prompt, kiểm nội dung/format/loader offline nếu phù hợp; commit và gửi hash/bảng cho la-lead.

## Lệnh kiểm tra

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po diff --check
git -C /home/duckcy/work/live-assistant/.worktrees/la-po diff -- profiles/ docs/spec/t4.15-selftest-review.md
```
