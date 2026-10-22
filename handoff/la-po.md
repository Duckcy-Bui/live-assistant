# Bàn giao la-po

Cập nhật: 2026-10-22 20:48:31 +0700.

## Đang làm

- T4.15 đã review đạt/gộp main1adceb5; la-qa chạy lại16lượt bằng prompt mới.
- Bắt đầu T5.3, TASKS đang doing. Chỉ viết docs/spec/observe-mode.md, không code/API/server.
- Merge main trước khi làm; đang đọc PLAN GĐ3, decisions/contracts/frame/cost và fixtures.
- Đặc tả gồm điều kiện xin reason=observe, việc đáng/không đáng nói, prompt Haiku bốn hồ sơ, trần lần/tiền/giờ và ngân sách tổng≤7000đ, nút tắt/quyền nhìn, nghiệm thu và ca mẫu.
- Ngưỡng/chọn mặc định cần chủ dự án duyệt sẽ ghi riêng để la-lead gom, không tự hỏi chủ dự án.

## Bước tiếp theo

- Đối chiếu contract hiện có, chọn ngưỡng đề xuất rõ điều kiện/thời gian và ca âm tính.
- Viết spec, rà tính nhất quán/Markdown/link/phạm vi, commit và gửi hash la-lead.

## Lệnh kiểm tra

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po diff --check
git -C /home/duckcy/work/live-assistant/.worktrees/la-po diff -- docs/spec/observe-mode.md
```
