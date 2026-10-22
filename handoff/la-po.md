# Bàn giao la-po

Cập nhật: 2026-10-22 21:14:26 +0700.

## Đang làm và tiến độ

- T5.3 (`c341a16`) review đạt, đã gộp; các đề xuất Q1–Q4 chờ chủ dự án qua la-lead.
- T5.5 xong đặc tả, chuyển review: `4f8459f6a2936c79f1dab5f89a01535047c1bf79`.
- Nhánh la-po, merge main fast-forward tới `1aaf083` trước làm. Chỉ thêm `docs/spec/memory.md` (140 dòng), worktree sạch; không gộp main/push.

## Nội dung bàn giao

- Mọi chính sách mới ghi đề xuất cần duyệt: mặc định tắt riêng từng hồ sơ, VC-14 tạo nháp khi yêu cầu và lưu sau xem/sửa/xác nhận; không tự tóm tắt khi thoát/đổi hồ sơ/mất mạng.
- Dừng phiên chặn LLM/TTS mới; câu ghép tóm tắt rồi dừng đúng VC-14/L-10. Sau stop chỉ quản lý cục bộ bản đã có, không gọi để hoàn thiện. Bản chưa lưu ở RAM có nhãn rõ.
- Nội dung nhớ: tiêu đề/mục tiêu, kết quả kèm nhãn nguồn, việc dở, bước tiếp theo, điều chưa chắc, phạm vi và metadata. Chỉ final + phần lời trợ lý ACK; không nhận đề xuất là việc đã làm, không thêm đoạn TTS mất/chưa nghe. Nguồn đề xuất tối đa40 message/12.000 ký tự cùng buổi/hồ sơ; mất đoạn đầu phải ghi chỉ đoạn cuối, không dựng lại từ log/repo.
- Không lưu ảnh/âm thanh/byte TTS/raw transcript/key/mật khẩu ở bất kỳ trường nào, kể cả sửa/ghi tay. Nội dung≤1.500 ký tự, file≤8KiB.
- Đường dẫn đề xuất cây chính data/memory/v1/<profile_id>/<summary_id>.json, ID nội bộ; dirs0700/files0600, data đã gitignore. Giữ30ngày/tối đa20bản mỗi hồ sơ, đọc không gia hạn. Xem/sửa/xóa bằng UI đề xuất, không gọi LLM. Xóa chỉ file app quản lý đúng hồ sơ, không xóa ledger/file lạ; hủy/version chống kết quả muộn hồi sinh.
- VC-13 cơ bản tra/ghép chữ cục bộ, không LLM; chỉ bản đã lưu, còn hạn, đúng hồ sơ và khác buổi đang mở. Chọn theo mốc nội dung, không theo giờ vừa sửa file. Không có bản thì nói rõ; không đọc ảnh/hồ sơ khác để đoán.
- Dữ liệu gửi: VC-14 chỉ chữ final/ACK đã chọn; không ảnh/audio/bí mật. Nhánh text-only là đề xuất cần chốt ngoại lệ L-13/L-26. Hỏi tiếp phân tích chỉ một bản đã chọn+câu hỏi, không cả kho; TTS chỉ lời ngắn. Lưu/xóa/xem không LLM; ghi chú là dữ liệu không phải system prompt.
- Quỹ đề xuất200đ/60phút là phần con trong7000đ/giờ, ngày20000đ giữ nguyên. Tối đa3generation/h (Haiku chính+hedge≤40đ/generation),3nhóm đọc có API/h (cả TTS đua/đoạn theoL-29≤25đ/nhóm), phân bổ195đ. Tính reserved/unknown/hủy, dùng chung phiên/tab, không reset để lách. Giá thiếu hoặc hết trần chỉ thao tác/ghép chữ cục bộ.
- MEM-A giữ ngưỡng đã duyệt≥9/10 cặp buổi, không bịa hoàn thành; phân bổ3/3/2/2 bốn hồ sơ. MEM-B lưu/xóa; MEM-C đề xuất chữVC-13≤0.5s, âm theoL-19/L-21≤3.5s, nhápVC-14≤12s, xác nhận lưu/xóa≤1s; MEM-D tiền/quyền. 14 nhóm ca M01–M14 là kế hoạch QA chưa chạy.
- Mục8 có Q1 bật/lưu, Q2 giữ/xóa, Q3 phạm vi gửi chữ và text-only, Q4 tiền/ngưỡng mới. Lead cần chốt schema/UI/phiên bản xóa/quỹ giờ với brain/frontend trước code.

## Đã kiểm tra gì

- Đọc PLAN, VC-13/14/câu ghép, brain ACK/history/budget, WS reconnect và decisions tớiL-29, acceptance và data gitignore.
- Python kiểm UTF-8/newline/khoảng trắng/bảng/link, đủ14ca/MEM-A..D/Q1..4, đúng phân bổ10cặp và số học195≤200; đúng1tệp mới. Một assertion ban đầu dùng sai cụm từ khi kiểm tắt không xóa, đã sửa checker cho khớp văn bản và chạy lại đạt; không phải lỗi chức năng.
- git diff --cached --check và git show --check đạt. Worktree sạch.
- Không tạo tệp nhớ trong data/, không code/config/contract, không API/key/server/thu âm/đổi service. Chưa chạy bộ nhớ, fixture model hoặc phép đo âm thật; chi phí0đ.
- Kiểm tài liệu không chứng minh runtime đã hỗ trợ chính sách hoặc nhớ đúng.

## Lệnh kiểm tra lại

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check 4f8459f6a2936c79f1dab5f89a01535047c1bf79
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --stat 4f8459f6a2936c79f1dab5f89a01535047c1bf79
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
```

## Bước tiếp theo

- Đã gửi hash và Q1–Q4 qua Herdr cho la-lead. Đọc lại đúng pane w1:pH thấy toàn bộ thông điệp đã gửi, ô nhập trống và lead bắt đầu review. Chưa tự coi review đạt; không tạo dữ liệu hoặc bật lưu trước duyệt.
- Sau chốt, brain/frontend thống nhất schema/control/quỹ giờ; QA tạo fixture/đáp án và kiểm từng lớp, giữ mục chưa đo.
