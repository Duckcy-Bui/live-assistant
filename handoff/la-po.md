# Bàn giao la-po

Cập nhật: 2026-10-22 21:16:34 +0700.

## Đang làm

- T5.5 (`4f8459f`) review đạt/gộp main7971082. Q1–Q4 memory và observe chờ chủ dự án qua lead.
- Bắt đầu T4.18, TASKS đang doing; merge main trước làm, chỉ docs/prompt, không API/server.
- Đang đọc24lượt: `bench/results/t4.12-selftest-20261022-16.json` và `bench/results/t4.16-l29-selftest-20261022-2108.json`, đối chiếu cases.json và cách T4.15.
- Lượt12–16 của baseline có GPU tranh chấp chỉ ảnh hưởng timing, không bỏ khỏi chấm nội dung.

## Bước tiếp theo

- Chấm must_include/critical_errors, giữ lỗi STT/Piper, mất câu và model/prompt riêng; so với3/9 bản cũ theo ca trùng và từng tập.
- Chỉ sửa profiles khi có lỗi lặp có bằng chứng; nếu không thì đề xuất/test tiếp, giữ prompt.
- Viết `docs/spec/t4.18-prompt-v2-review.md`, kiểm nguồn/trích dẫn/tổng/Markdown/link, commit và gửi hash.

## Lệnh kiểm tra

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po diff --check
git -C /home/duckcy/work/live-assistant/.worktrees/la-po diff -- profiles/ docs/spec/t4.18-prompt-v2-review.md
```
