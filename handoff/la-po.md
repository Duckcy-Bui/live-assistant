# Bàn giao la-po

Cập nhật: 2026-10-22 20:38:43 +0700.

## Đang làm và tiến độ

- T4.9 (`7d0f792`) đã review đạt và gộp main (`5068ac0`).
- T4.14 xong tài liệu, chờ la-lead review/gộp: `38f6805852f15c770539aa5fe7b4ffdad19d9429`.
- Đã fast-forward main tới `fe36c3a` trước khi sửa. Chỉ sửa hai tệp docs/spec được giao, nhánh la-po; không gộp vào main/push, không sửa code/config của người khác.

## Nội dung bàn giao

1. `docs/spec/g2-quickstart.md`: lệnh bin/live-assistant từ cây chính; config/config.toml, tự chờ /ready, kiểm CSP, mở Firefox; Ctrl+C đúng terminal giữ máy chủ, lưu ý launcher gặp máy chủ sẵn chỉ mở trang, đóng tab không tắt server. Chờ5s, nói tiếp đếm lại, gửi ngay xong/hết cuối câu hoặc Enter/Space ngoài ô nhập/nút/hộp chọn. Hai cách viết nghĩ kỹ/nghĩ kĩ → Sonnet, mục tiêu≤10s cần đo, ghi model thắng dự phòng. L-21, TTS đổi giọng dự phòng, WER giọng tổng hợp chưa đại diện. Không chép số tự thử thành cam kết. 45dòng/805từ cách trắng.
2. `docs/spec/g2-owner-session.md`: lịch20phút, giữ10phút/30lượt thường, thêm2lượt nghĩ kỹ riêng phút15–17, dừng/xem kết quả phút17–20. Chuẩn bị launcher thật và kiểm lại sửa lỗi T4.10–13 trước mời. Mỗi lượt ghi model yêu cầu/thắng, giọng dự phòng/mất câu. L-21 hướng dẫn click đúng thiết bị/điều kiện, ping WS, measured/estimated/null, không cộng output lần hai; byte TTS chưa chứng minh tiếng ra loa. Đồng bộ L-25 deadline, L-26 tuổi ảnh từ xác nhận, L-27 cap40đ/TTS hoãn không bỏ câu, L-28 hai chính tả. 115dòng.

## Đã kiểm tra gì

- Đọc PROJECT-RULES/PLAN/TEAM-PLAN/TASKS/handoff, docs/decisions.md tới L-28, báo cáo tự thử T4.6, launcher (chỉ đọc), hướng dẫn timing/calibration.
- Kiểm tĩnh Python: UTF-8/newline/khoảng trắng, bảng/code fence, liên kết tương đối tồn tại, đủ lệnh và mục nội dung yêu cầu; hai tệp không còn20đ; bộ WER30câu giữ nguyên; tách lượt nghĩ kỹ khỏi30lượt thường. Đạt.
- `git diff --check`, `git diff --cached --check`, `git show --check`: đạt. Chỉ2tệp được giao thay đổi; worktree sạch sau commit.
- Không chạy app/launcher/browser/loa/micro; không chạy lại benchmark, không tạo số đo buổi nghiệm thu.
- Không đọc key, không API, không cài gói hoặc đổi service/thiết bị; tiền API phần việc0đ.
- Đã chuyển TASKS T4.14 sang review, ghi status hoàn thành ở cây chính.

## Lệnh kiểm tra lại

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check 38f6805852f15c770539aa5fe7b4ffdad19d9429
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --stat 38f6805852f15c770539aa5fe7b4ffdad19d9429
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
```

## Bước tiếp theo

- Đã gửi hash la-lead qua Herdr để review/gộp; đọc lại đúng pane w1:pH thấy thông điệp đã gửi, ô nhập trống và lead có hoạt động mới. Không tự coi đã nghiệm thu vì kiểm tài liệu đạt.
- La-lead/QA xác nhận bản tích hợp và sửa T4.10–13, chuẩn bị bộ đo thật rồi mới mời chủ dự án. Kết quả chưa đo vẫn để chưa đo.
