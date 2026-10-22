# Bàn giao la-po

Cập nhật: 2026-10-22 22:23:47 +0700.

## Đang làm, đã xong và đang chờ

- Ưu tiên T5.19 theo L-34/L-35: ui-copy/user-guide bảng tiền credit/VND, ước tính/cộng dồn/CSV, tự nối lại/chặn ngủ, hết tiền giữ phiên. T5.15–18 đang triển khai nên không nhận đã chạy thật. Chỉ docs, không API.
- T5.14: **e90122df649f372e52ef92c2336bd80bee6e3a9c**, chỉ docs/spec/ui-copy.md. Đã review/gộp main1c68446; đã gửi la-lead và la-frontend qua Herdr. Đọc lại thấy lead có thông điệp trong hàng đợi/ô nhập trống; frontend đang làm, nguồn visible có ô nhập trống (không đọc lịch sử bằng cuộn khi agent đang chạy).
- Mục 8: nút/trạng thái tự quan sát, đúng observe_config và paused_reason null/budget, trạng thái nguồn/phiên/nghe/nhìn dựa vào trang. Không tự đặt enum mới. Mục 9: 9 op/9 code memory_request/memory_result theo nháp v2 9774b5f, xác nhận lưu/xóa, bỏ nháp khác xóa bản lưu, 30 ngày chưa duyệt, quản lý cục bộ sau Dừng phiên, chỉ summarize gọi model trong phiên hoạt động.
- Điểm cần chốt với brain/frontend: mục 4.14 chưa có tín hiệu riêng cho trần số lần xem/nói/khung theo giờ. Đã chuẩn bị câu chữ, chưa được dùng budget thay trần số lần hoặc tự thêm paused_reason. Không chặn hoàn thành phần câu chữ này.
- Dọn hai mâu thuẫn cũ ngay trong file: trần soạn nền 40đ L-27; chuỗi OpenAI → Piper, không Gemini L-31/32.
- Kiểm offline: 9 op/9 code, câu chữ bắt buộc v2, enum paused_reason, bảng/link/anchor/UTF-8/khoảng trắng, git show --check đạt; nhánh sạch. Không API/key/token/server/thiết bị, 0đ.
- T4.32 bản đầu **6ceb9e8** đã review/gộp main324e9e1. Chờ cập nhật sau T4.29 đã commit; TASKS vẫn doing, chưa tự nhận task hoàn tất. Chưa có kết quả T4.29; đang chờ runner T4.30/audio coral T4.31/GO của lead.

## Bước tiếp theo

- La-lead/frontend review T5.14, brain/frontend chốt tín hiệu trần số lần và contract nhớ chính thức.
- Khi T4.29 commit, đọc nguồn đã commit, cập nhật g2-readiness.md về số lượt/mode, latency byte so L-21 thật, engine, tiền/đối soát và nội dung; không tự chạy API bù.

## Lệnh kiểm offline

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check --stat e90122d
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show e90122d:docs/spec/ui-copy.md
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
```
