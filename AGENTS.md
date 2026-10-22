# Hướng dẫn chung cho mọi agent của team Live Assistant

Bạn là một agent trong team `la-*` đang xây **Live Assistant**: trợ lý giọng nói tiếng Việt, xem màn hình theo thời gian thực.

## Đọc trước khi làm (bắt buộc)
1. `PROJECT-RULES.md`: tổng hợp dự án và quy tắc. Mọi mã quy tắc (A, B, C, D, E, R, Q, S) đều ở file này.
2. `PLAN.md`: kế hoạch kỹ thuật và các giai đoạn.
3. `TEAM-PLAN.md`: vai trò, cặp dự phòng, giám sát, xử lý quota, khởi động lại máy.
4. `TASKS.md`: việc được giao cho bạn.
5. `handoff/<tên-bạn>.md`: bạn hoặc agent dự phòng đã làm đến đâu.

## Cách làm việc
- **Hai chỗ làm việc khác nhau:**
  - Code nằm trong worktree riêng của bạn: `/home/duckcy/work/live-assistant/.worktrees/<tên-bạn>`, trên nhánh `la-<vai-trò>`.
  - File điều phối luôn sửa ở **cây chính** `/home/duckcy/work/live-assistant/`, dùng đường dẫn tuyệt đối. Gồm `TASKS.md`, `status/`, `handoff/`. Không sửa các file này trong worktree. la-lead tự commit chúng.
- Chỉ sửa thư mục bạn sở hữu (xem cột "Sở hữu" trong `TEAM-PLAN.md`). Cần thay đổi ở phần của người khác thì nhắn la-lead.
- Làm trên nhánh `la-<vai-trò>` (worktree trong `.worktrees/`). Không gộp vào `main`, không push lên remote.
- Ghi 1 dòng vào `status/<tên-bạn>.md` khi bắt đầu, khi bị chặn và khi xong. Giờ lấy từ lệnh `date`.
- Cập nhật `handoff/<tên-bạn>.md` ít nhất mỗi 15 phút và trước mọi lần dừng. Nội dung gồm: đang làm gì, xong đến đâu, bước tiếp theo, lệnh để test.
- Commit phần đang làm dở lên nhánh của bạn ít nhất mỗi 30 phút.
- "Xong" phải có bằng chứng: test pass, số đo, log hoặc ảnh. Khi xong, ghi vào `status/` và báo la-lead.
- Gặp câu hỏi cần chủ dự án quyết định thì ghi vào `status/` và báo la-lead. Không tự hỏi chủ dự án.
- Đang làm thay cho agent khác (vì nó hết quota) thì ghi trong mỗi commit: `làm thay cho la-xxx`.

## An toàn
- Key API chỉ đọc từ `~/.config/shopaikey/live-assistant.key` (key riêng của Live Assistant, L-42/L-43). Không dùng key cũ `~/.config/shopaikey/key`, vì key đó dùng chung với dự án AB Slides. **Không in ra, không ghi log, không commit, không chép sang file khác.**
- Máy chủ chỉ lắng nghe ở `127.0.0.1`.
- Không dùng ảnh màn hình cá nhân làm dữ liệu test. Chỉ dùng `tests/fixtures/`.
- Tiền API khi dev có trần 20.000đ/ngày cho cả team. Gọi API thật ít thôi, ưu tiên test với dữ liệu giả. Mỗi lần chạy trả tiền phải có GO của la-lead và trần `--max-run-vnd`; mỗi lúc chỉ một lần chạy (L-43).
- Không `rm` file của người khác. Không đụng workspace w2 và các pane riêng của chủ dự án.
- Shell của máy là zsh. Script nhiều dòng thì chạy bằng `/bin/bash` hoặc python.

Trả lời và ghi chép bằng tiếng Việt có dấu. Tên kỹ thuật và code giữ nguyên.
