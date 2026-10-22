# Bàn giao la-po

Cập nhật: 2026-10-22 21:58:51 +0700.

## Đang làm

- T5.9 (`38c1eb8`) review đạt, lead sẽ gộp sau lượt QA cuối; chưa tự đánh dấu đã gộp.
- Bắt đầu T4.24: chuẩn bị docs/spec/t4.24-prompt-v3-review.md theo bench/plans/t4.12-final-32.json, chờ QA commit bench/results/t4.12-final-*.json.
- Plan32lượt:15key/15silence/2think; hai lượt think là8/C04 và25/N04. Lead báo trượt lệnh do STT, ghi riêng kết quả nội dung và model thực khi có JSON, không tự điền số đo trước.
- Đã có JSON cuối commit e606f3e; đọc blob đã commit, SHA a9111744c049a1ee9710bc9385b228cd412e7b7d04f36026bf35e74a8cac73a8. Đang hoàn thiện chấm đủ32hàng. Kết quả sơ bộ19/32 qua hai cột,42/62ý; nhóm8ca trùng9/16,21/28ý; bộ20ca đầu10/20,25/40ý. Đây chưa phải báo cáo chốt/commit của PO.
- Chỉ docs, không API/key/server; giữ L-31 cho phần việc này. Merge main vào nhánh hiện có commitT5.9 đã review, không gộp main/push.

## Bước tiếp theo

- Đọc20ca fixture và chuẩn bị32hàng chưa chấm, điều kiện cùng rubricv2, xác định8ca trùng để so mẫu.
- Khi QA commit/gộp nguồn, xác minh hash/32hàng rồi chấm must/critical/STT/mấtphát/model, đối chiếu v2 12/24; không dùng dữ liệu tạm như kết quả đã commit.
- Kiểm bảng/tổng/SHA/link, commit và gửi hash lead khi đủ dữ liệu.

## Lệnh kiểm tra

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po diff --check
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
```
