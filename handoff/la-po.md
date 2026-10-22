# Bàn giao la-po

Cập nhật: 2026-10-22 22:08:11 +0700.

## Đã xong

- T4.24: commit **5ca62445ebd1633b20f00b26c11105bbf14a5257**, file `docs/spec/t4.24-prompt-v3-review.md`. Đã chuyển TASKS sang review; đã gửi la-lead qua Herdr, đọc lại thấy thông điệp trong hàng đợi và ô nhập trống.
- T5.9 `38c1eb8` đã có trong main đã merge vào nhánh; HEAD trước T4.24 là `b4b7506`.
- Nguồn QA đã commit `e606f3e`: `bench/results/t4.12-final-20261022-32.json`, SHA-256 `a9111744c049a1ee9710bc9385b228cd412e7b7d04f36026bf35e74a8cac73a8`. Chờ commit rồi mới chấm, không dùng file tạm.
- Tổng 19/32 lượt qua hai cột must_include/critical_errors, 42/62 ý. Nhóm 8 ca trùng v2: 9/16 và 21/28 ý, so v2 12/24 và 29/42 ý. Bộ 20 ca thường đầu chọn trước: 10/20 và 25/40 ý, chưa đạt 18/20. Không kết luận nhân quả do prompt hoặc nghiệm thu sản phẩm.
- Hai lượt think F08/C04 và F25/N04: STT thành “Mỹ thủy” và “Nhi tĩ”, winner Haiku; nhận lệnh nặng 0/2, nội dung 2/2. Không tính đây là Sonnet đã đạt.
- F07 đủ ý nhưng suy không có người trả lời rồi tự mâu thuẫn: critical. F13 đổi đơn vị 30/2: lỗi nội dung rõ, nhãn critical để QA review như v2. Các điểm hẹp và chi tiết sai thêm được ghi riêng.
- Cả 32 câu không rỗng; 73/73 đoạn ACK phát giả lập, không failed/interrupted: không có bằng chứng mất câu trong metadata này, chưa chứng minh loa thật. 19/32 câu đầu quá 12 từ. So ảnh C05/G05 cần kiểm input/history trước quy hết lỗi model.
- Giữ nguyên profiles. Chỉ tài liệu, không API/key/token/server/thiết bị; chi phí thao tác PO 0đ, giữ L-31.

## Bằng chứng và bước tiếp theo

- Đã kiểm 32 ID/mode/thứ tự, điểm từng hàng/tập con, SHA ba nguồn và blob Git QA, link/bảng/UTF-8/khoảng trắng, git show --check. Worktree sạch sau commit.
- Chờ la-lead/QA review bảng chấm và nhãn critical F13; không tự chạy lại API hoặc sửa prompt thêm.
- Lệnh xem lại (offline):

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check --stat 5ca6244
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show 5ca6244:docs/spec/t4.24-prompt-v3-review.md
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
```
