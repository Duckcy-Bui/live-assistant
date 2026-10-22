# Bàn giao la-po

Cập nhật: 2026-10-22 18:57:31 +0700.

## Đang làm và tiến độ

- T1.5 đã soạn xong, trạng thái `review`; chờ la-lead review và gộp theo quy định.
- Nhánh `la-po`, worktree `/home/duckcy/work/live-assistant/.worktrees/la-po`; commit `ee827a59f540eae269cd9db601f5210a20ecf6d8`. Worktree sạch sau commit.
- Không gộp main, không push; file điều phối chỉ cập nhật ở cây chính.

## Nội dung bàn giao

- `docs/spec/acceptance.md`: 17 mã tiêu chí GĐ2–4, cách đo độ trễ từ âm cuối người nói tới âm đầu câu trả lời có ích, chi phí gồm model/giọng đọc/thử lại/dự phòng; đối chiếu shop; cách chấm độ đúng bằng đáp án có trước; an toàn và mẫu báo cáo.
- `docs/spec/ui-copy.md`: nút, trạng thái, cảnh báo chi phí, thông báo lỗi, mô tả dữ liệu gửi ra ngoài và cách tiếp tục nghe khi micro đã dừng.
- `profiles/code.md`, `profiles/nghien-cuu-nestwidget.md`, `profiles/viet-tai-lieu.md`, `profiles/chung.md`: mục đích, chỉ dẫn, ghi chú buổi sau và tình huống thử bằng dữ liệu mẫu. Chưa quy định định dạng nạp hồ sơ hoặc tích hợp chạy thật.

## Điểm la-lead cần review

- Các ngưỡng đã chốt được giữ nguyên: GĐ2 ≤6 giây, chi phí lệch ±10%; GĐ3 ≤3,5/≤5 giây, nói chen ≤0,5 giây, ≤7.000đ/giờ; GĐ4 dùng thật 3 ngày làm việc liền.
- Đề xuất mới có nhãn riêng để đưa vào thiết kế duyệt GĐ1: cỡ mẫu; nghe sai ≤10%; hướng dẫn đúng ≥18/20 và không bịa chi tiết quan trọng; thiếu ảnh 10/10; hồ sơ 20/20; ghi nhớ ≥9/10; phục hồi mạng ≤30 giây; tạm dừng ≤0,5 giây; mỗi ngày thử ≥60 phút/30 lượt.
- Ngưỡng độ trễ kế hoạch được diễn giải áp dụng cho từng lượt; báo thêm trung vị, mốc 95% và giá trị lớn nhất, không dùng trung bình thay tiêu chí.
- Ngân sách API phát triển 20.000đ/ngày là của cả team; cảnh báo 16.000đ; không dùng ước tính 3.500đ/giờ làm kết quả đã đo.
- Nhà cung cấp dự phòng chỉ nhận dữ liệu sau khi được phép; không hứa nói chen hoặc đổi hồ sơ trước khi tính năng tương ứng sẵn sàng.

## Đã kiểm tra gì

- Đọc lại nội dung, rà khớp PLAN.md và PROJECT-RULES.md ở cây chính.
- Kiểm tra một lần bằng Python: đủ 6 tệp/4 hồ sơ/17 mã tiêu chí duy nhất; UTF-8, bảng Markdown cùng số cột, tiêu đề và khoảng trắng hợp lệ; đủ ngưỡng độ trễ/chi phí/độ đúng. Kết quả đạt.
- `git diff --cached --check`: đạt trước commit. Không thay code, nên không chạy kiểm thử sản phẩm.
- Chưa đo độ trễ API, độ đúng model, tiền usage hoặc chạy thử 3 ngày. Mọi kết quả đó giữ là chưa đo.
- Không đọc key, không gọi API thật, không chạy máy chủ, không dùng màn hình cá nhân. Chi phí API của T1.5: 0đ.

## Lệnh để kiểm tra lại

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check ee827a59f540eae269cd9db601f5210a20ecf6d8
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --stat ee827a59f540eae269cd9db601f5210a20ecf6d8
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
```

Đọc sáu tài liệu trên trong worktree `la-po`; hiện chưa có ở main trước khi la-lead gộp.

## Bước tiếp theo

- Đã báo la-lead qua `herdr agent prompt la-lead`; đã đọc lại pane, thấy nội dung báo cáo được nhận và ô nhập không còn chứa báo cáo này. Chưa có kết quả review của la-lead.
- la-lead review T1.5; la-qa dùng tài liệu để chuẩn bị mẫu thử và đáp án, la-frontend tham khảo câu chữ.
- T2.4 vẫn chưa làm: sau khi được giao ở GĐ1, chốt định dạng hồ sơ cùng giao diện brain rồi hoàn thiện prompt v1. Không tự sửa phần thuộc agent khác.
