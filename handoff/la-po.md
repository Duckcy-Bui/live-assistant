# Bàn giao la-po

Cập nhật: 2026-10-22 19:27:27 +0700.

## Đang làm và tiến độ

- Đang làm T4.5: g2-quickstart.md một trang và đồng bộ kịch bản theo L-11..L-14. Đã merge main lần đầu tới 5a1daaa, commit tài liệu cc44d73, merge main lần hai aa4beee (main parent 2435831), không xung đột. Thiết kế và Q1/Q3 chưa duyệt; giữ cấu hình và tiêu chí chờ quyết định, không tự chốt.

- T1.5 (`ee827a5`), T2.4 (`dbfe4fa`), T2.4b (`a7a4e61`) đã được la-lead review đạt và gộp theo thông báo.
- T3.1 xong phần soạn, trạng thái `review`: commit `985add6`.
- Chỉnh gợi ý Whisper theo chỉ đạo mới của la-lead, ghi T2.4c, trạng thái `review`: `34f250d838d378c96737ca9d4f57276fb75b4edf`.
- Nhánh `la-po`, worktree `/home/duckcy/work/live-assistant/.worktrees/la-po`; sạch sau commit. Không gộp main, không push. HEAD bao gồm cả hai commit trên.
- Đã đọc L-10 tại decisions.md và báo cáo WER trong status/la-voice.md cây chính. Không sửa contract hoặc code thuộc người khác.

## T3.1: đặc tả lệnh nói và đồng bộ L-10

Commit `985add6` sửa bốn tệp:

- `docs/spec/voice-commands.md`: 14 mục VC-01..14. Bốn hồ sơ; tạm dừng/tiếp tục nghe, nhìn; nghĩ kỹ; nói lại; hủy câu trả lời; dừng phiên; nhớ buổi trước; tóm tắt buổi. Mỗi mục có biến thể tự nhiên, hành vi, câu đáp mẫu và ví dụ dễ nhầm. Có câu phủ định, lời trích, câu ghép, thiếu quyền, thiếu ghi chú và hết tiền.
- `docs/spec/ui-copy.md`: nút Dừng phiên khác Hủy câu trả lời/Esc; trạng thái rõ; không đọc thêm xác nhận sau yêu cầu im/dừng; không gọi TTS mới sau dừng phiên.
- `docs/spec/acceptance.md`: giữ 17 mã tiêu chí; sửa nhãn G2-05, bổ sung kiểm tra hai mức dừng L-10, xóa định nghĩa cũ “Dừng” một mình là kết thúc phiên.
- `docs/spec/g2-owner-session.md`: dùng đúng hai nhãn mới trong buổi nghiệm thu, không lấy kiểm tra nút/Esc thay bằng chứng nhận lệnh nói chen GĐ3.

Điểm cần la-lead/la-brain lưu ý:

- “Thôi/dừng/dừng lại/im đi” khi trợ lý đang nói chỉ hủy lượt (`interrupt`), giữ phiên. Chụp trạng thái phát lời ngay trước nói chen để tránh loa đã ngừng khi chốt ASR rồi hiểu sai ngữ cảnh.
- “Dừng phiên/kết thúc phiên” dùng `session_stop`, dừng nghe/nhìn/phát và chặn gọi mới; chỉ bật lại bằng nút/phím tắt. Không còn nghe thì không nhận câu bật nghe.
- Không dùng bản chữ nhận dạng tạm hoặc một từ khóa để thực hiện lệnh; xét cả câu để tránh “dừng phiên là gì”, “đừng dừng lại” hoặc lời trích.
- Các phần có nhãn đề xuất cần review: nghĩ kỹ áp dụng một câu hỏi, nói lại chỉ phần đã nghe và không gọi model để sinh đáp án khác, tóm tắt đúng phạm vi không tự cấp quyền lưu, thứ tự câu ghép. Không tự thêm ngưỡng nghiệm thu.

## T2.4c: gợi ý Whisper NestWidget tạm thời

Commit `34f250d838d378c96737ca9d4f57276fb75b4edf` sửa hai tệp:

- `profiles/manifest.toml`: `initial_prompt` NestWidget hiện là **NestWidget, Brand Context, Outfy, Shot.** (39 byte UTF-8). Các trường còn lại và ba hồ sơ khác giữ nguyên. Không sửa bộ lời chuẩn WER (vẫn 30 câu/379 từ).
- `docs/spec/profile-format.md`: ghi rõ cấu hình tạm theo chỉ đạo la-lead, chờ chốt sau giọng thật GĐ2.
- Căn cứ là báo cáo la-voice trong status/la-voice.md lúc 19:17: WER TTS coral 18,6% với danh sách dài, 14,7% không gợi ý, 37,3% khi bọc trong câu tiếng Việt. Đây là số do la-voice báo cáo, không phải lần đo tôi chạy, không phải giọng chủ dự án, cũng không phải kết quả của danh sách bốn tên mới.

## Đã kiểm tra gì

- T3.1: đủ 14 mã, bốn ID khớp manifest L-08, mỗi mục đủ bốn nội dung; UTF-8/khoảng trắng/bảng Markdown hợp lệ. Đối chiếu ngữ nghĩa L-10 và rà ba tài liệu liên quan; giữ 17 tiêu chí nghiệm thu cũ.
- T2.4c: parse TOML; chỉ giá trị initial_prompt NestWidget thay đổi so với bản trước; đúng bốn tên và 39 byte; các trường khác giữ nguyên. Xác nhận bộ lời chuẩn không đổi.
- Cả hai commit: `git diff --cached --check` trước commit, `git show --check` sau commit đều đạt; worktree sạch.
- Chưa chạy bộ nhận diện ý định, tích hợp điều khiển, Whisper với danh sách mới hoặc giọng thật. T3.1 là tài liệu chuẩn bị GĐ3.
- Không đổi mức micro, không đọc key, không chạy server, không gọi API thật. Chi phí API của phần việc này: 0đ.

## Lệnh kiểm tra lại

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check 985add6
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check 34f250d838d378c96737ca9d4f57276fb75b4edf
git -C /home/duckcy/work/live-assistant/.worktrees/la-po diff --stat a7a4e61..34f250d838d378c96737ca9d4f57276fb75b4edf
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
```

## Bước tiếp theo

- Đã báo la-lead cả hai commit qua Herdr; đọc lại pane thấy báo cáo được nhận và ô nhập trống. Chờ review/gộp; nhờ la-lead chuyển brain đặc tả ý định, frontend hai mức dừng và QA các ca chống nhận nhầm.
- Chuyển la-voice/la-brain dùng gợi ý bốn tên tạm; giữ lời chuẩn để so sánh được; đo giọng thật ở GĐ2 rồi mới chốt.
- Các đề xuất L-04 vẫn chờ chủ dự án duyệt cùng architecture.md qua la-lead. Không hỏi chủ dự án trực tiếp.
