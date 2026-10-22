# Bàn giao la-po

Cập nhật: 2026-10-22 22:37:58 +0700.

## Đang làm T4.36

- Chấm nguồn QA f28a94e (đã ở main45257d0), ghi docs/spec/t4.36-g2-04-review.md:20thường+2think, không chấm2prelude. Cùng rubricT4.24, tách STT/model, so bộ20ca cũ10/20. Đang đọc từng câu, chưa chốt điểm. Sau đó cập nhật g2-readiness T4.32 với nguồn mới.
- L-36 HOLD mọi API, không cả1request. Nguồn tiền cho thấy lệch93,33%; không suy nguyên nhân Sonnet đã được xác nhận.

## Đã xong

- **T5.19: 3796b5cc6a4286014a3242c0d86dfc5a76423ef6 + 5f172598ed58d197a0bef5ea5c97094a44794dd7 (bổ sung STT)**, chỉ docs/spec/ui-copy.md và docs/spec/user-guide.md. TASKS đã review. Cả hai hash đã gửi frontend/lead qua Herdr; đọc lại thấy ô nhập trống và thông điệp trong hàng đợi.
- ui-copy mục 10: L-35 bảng tiền từng lượt sau assistant_done + cost.last thật, model/token/LLM/TTS theo engine/Piper 0đ/phần hủy/tổng credit và đồng; estimated/unknown/đang cập nhật khác đối soát shop, cộng dồn phiên/ngày/hour_rate, tải CSV trong máy. **Tiền hủy là phần trong LLM/TTS, không cộng lần hai**; cần brain/frontend giữ cách hiểu này trong contract T5.15/16.
- ui-copy mục 11 và guide: L-34 chỉ Dừng phiên/VC-12 mới kết thúc, tạm dừng nghe/nhìn/Esc giữ phiên. Mất mạng/server restart/thức dậy tự nối lại theo lựa chọn trước; phiên cũ mất thì báo Phiên mới, không tự nhận lịch sử còn. Nguồn bị thu hồi cần người chọn. Chạm trần tiền vẫn giữ phiên nhưng ngừng trả lời/call trả tiền. Giữ máy thức chỉ báo đã làm khi có xác nhận, Dừng phiên bỏ chặn; không đặt mã sự kiện mới.
- Mục 12 mới theo d317755: notice stt_recovering/warn, stt_recovered/info, stt_unavailable/error; stt_error là reason phía voice, user_text dropped hiện thiếu reason nên không tự gán tiếng ồn thành lỗi STT. Chờ hồi phục rồi nói lại; không tự gửi lại lượt cũ hoặc hứa lượt lỗi miễn phí. AST tĩnh xác nhận đúng ba notice/level và envelope dropped.
- Các phần mới T5.15–18 **đang triển khai/kiểm**, chưa coi đã chạy dài/đạt nghiệm thu. VC-12 còn tắt mặc định, hướng dẫn dùng nút. Kèm cập nhật mốc Piper 1,8 giây L-32 ở guide, bỏ câu cũ nói phím tắt bật được phiên đã dừng.
- Kiểm offline hai docs: nội dung L-34/L-35, hệ số config3250, bảng/link/anchor/fence/UTF-8/khoảng trắng, git show --check đạt; worktree sạch. Không API/key/token/server/GPU/thiết bị, 0đ.
- T5.14 **e90122d** đã review/gộp main1c68446, đã báo frontend/lead. Điểm thiếu tín hiệu đã được brain/frontend chốt và gộp: rate_limit/retry_at_ms. Bổ sung docs **d6b464771108fb499c016026251b8d8b0fcc6988**: đúng enum, ưu tiên trạng thái, giờ địa phương theo ping, thiếu mốc không hẹn, không hẹn cứng60phút/tự bật. Đang báo lead/frontend.

## T4.32 sẽ chốt sau T4.36

- Bản đầu **6ceb9e8** đã review/gộp main324e9e1. Task vẫn doing để cập nhật sau T4.29 đã commit; không tự đánh dấu hoàn tất.
- T4.29 đã được lead GO API+GPU, SERVER_REV0b89d05, 22 ca coral/phiên riêng/ảnh A theo L-33. Status QA22:30:56 báo chạy xong nhưng SHOPDELTA bất thường vượt caprun, API HOLD; chưa có artifact đã commit. Không dùng status thay kết quả đã commit hoặc kết luận nguyên nhân phí.
- Khi có commit: đọc blob nguồn, cập nhật số lượt/mode, byte TTS so L-21 loa thật, engine, tiền đo mới và nội dung. Nhiều phiên ngắn không thay tiêu chí một phiên liên tục≥10phút/≥30lượt. Không gọi API bù, không tự sửa prompt.

## Lệnh kiểm offline

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check --stat 3796b5c
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show 3796b5c:docs/spec/ui-copy.md
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
```
