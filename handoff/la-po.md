# Bàn giao la-po

Cập nhật: 2026-10-22 19:44:42 +0700.

## Đang làm và tiến độ

- T4.5 đã hoàn thành phần soạn theo thiết kế GĐ1 được chủ dự án duyệt, chuyển `review`; HEAD `e4be9280e615c544ff0a207b08d62dab8a031428`, nhánh `la-po`.
- Worktree `/home/duckcy/work/live-assistant/.worktrees/la-po` sạch sau commit. Không gộp vào main, không push, không sửa code thuộc người khác.
- Đã đọc trực tiếp quyết định L-17..L-22 ở cây chính và nhận chỉ đạo la-lead. Q1/Q3 đã chốt, không còn để cờ chờ duyệt trong tài liệu hiện hành.

## Đồng bộ main và chuỗi commit bàn giao

- Gộp main lần đầu bằng fast-forward tới `5a1daaa`.
- `cc44d73`: đồng bộ acceptance/ui-copy/voice-commands theo L-11..L-14 trước khi có thay đổi duyệt mới.
- `aa4beee`: merge main tới parent `2435831`, không xung đột.
- `af82851`: tạo g2-quickstart.md và cập nhật kịch bản T4.5 ban đầu.
- `1f86604`: merge main tới parent `a314421`, không xung đột.
- `e4be9280e615c544ff0a207b08d62dab8a031428`: bản cập nhật cuối cùng theo L-17..L-22, sửa L-14b và thay mọi trạng thái duyệt cũ.
- Nhờ la-lead **review/gộp nhánh la-po**. Nếu cherry-pick, cần chuỗi cc44d73, af82851 rồi e4be928; chỉ lấy e4be928 sẽ thiếu commit tạo quickstart. Bản cuối trên HEAD thay phần công thức/chờ duyệt của các commit trước.

## Năm tài liệu ở trạng thái cuối

1. `docs/spec/g2-quickstart.md`: 32 dòng/571 từ theo khoảng trắng, khoảng một trang; Firefox/127.0.0.1:8770, hồ sơ Chung, cửa sổ mẫu/con trỏ thật, chờ 5 giây và gửi ngay, hai mức dừng, lịch 18–20 phút, chữ tạm gửi đi/tiền soạn nền hủy vẫn tính, ngưỡng GĐ2 và giọng thật đã duyệt.
2. `docs/spec/g2-owner-session.md`: chốt theo L-17..L-22; giữ 30 thẻ R1-A..R3-J và WER 30 câu/379 từ; thêm thao tác ở R1-A (ngừng/nói tiếp/chờ 5 s), R1-B/R1-D (xong/hết), R2-A/R2-B (Enter/Space); kiểm tra giới hạn bằng fake trước, không đốt tiền thật để chạm trần trong buổi owner. Cấu hình, model thực tế, hai số độ trễ và tiền mọi bản hủy đều phải ghi.
3. `docs/spec/acceptance.md`: giữ 17 mã tiêu chí; L-18 đã duyệt toàn bộ ngưỡng từng đề xuất; L-19 GĐ3 thường ≤3,5 s/nghĩ kỹ ≤10 s. Theo L-21, chính thức tính `playback_start_ms - turn_final_ms + device_roundtrip_ms`; vẫn báo thêm số từ speech_end_ms. Theo L-14b, giữ output riêng với roundtrip, measured/estimated/null, không dùng số thiếu thành 0 hoặc tính đạt. Có ma trận chờ/gửi ngay/soạn/hủy.
4. `docs/spec/ui-copy.md`: đếm ngược chờ nói tiếp, đặt lại khi nói tiếp, trạng thái chuẩn bị chưa phát, Gửi ngay/Enter/Space/xong/hết, giới hạn soạn không đồng nghĩa micro đã tắt, tiền soạn bị hủy; không đọc đếm ngược qua TTS. Giữ L-10 rõ Hủy câu trả lời khác Dừng phiên.
5. `docs/spec/voice-commands.md`: từ 14 lên **15 ý định**, thêm VC-15 gửi ngay. Không cắt từ trong “công việc chưa xong”, “dung lượng đã hết” hoặc lời trích; chỉ bỏ marker cuối câu có chủ ý. Enter/Space không chặn ô nhập/bộ gõ/hộp thoại và không gửi lặp. Cập nhật model/ngưỡng/soạn nền, giữ đúng ID L-08.

## Giới hạn và trạng thái đã chốt

- L-17: end_of_turn_silence_ms=5000, speculative_stt=true, chữ/byte TTS chỉ đệm RAM, không phát trước turn_final_ms; nói tiếp dưới 5 s vẫn cùng lượt và hủy bản cũ.
- L-22: STT tạm 450 ms; soạn khi ngừng ≥700 ms và chữ đổi; mỗi revision ≤2 attempt, mỗi phiên ≤2 request LLM đồng thời, mỗi lượt ≤4 bản soạn nền/20đ, vượt thì ngừng soạn nền và chỉ soạn một bản lúc chốt. Tiền mọi bản hủy vẫn tính.
- L-18 duyệt cỡ mẫu/độ đúng/phục hồi/tạm dừng; L-19 nghĩ kỹ 10 s; L-20 micro đã do la-lead hạ 50%, tôi không đổi; L-21 đổi điểm bắt đầu đo.
- Giữ gợi ý Whisper NestWidget bốn tên ở manifest; bộ WER không đổi, chờ đo giọng thật để chốt chất lượng gợi ý.

## Đã kiểm tra gì

- Đối chiếu quyết định mới ở cây chính, đọc lại thay đổi và rà không còn nhãn Q1/Q3 chờ duyệt hoặc speculative=false trong năm tài liệu hiện hành.
- Kiểm tra Python: năm tệp UTF-8, dấu xuống dòng/khoảng trắng/bảng Markdown; 17 mã tiêu chí duy nhất, 15 mã VC đủ cách nói/hành vi/câu đáp/dễ nhầm; bốn ID khớp manifest.
- Kiểm tra đủ 5 s/STT450/soạn700/chữ đổi, giới hạn 2/2/4/20đ, hai công thức đo, marker/phím/chống nhận nhầm. Quickstart ≤600 từ theo khoảng trắng.
- Đối chiếu bộ QA đã gộp: 30 lượt hồ sơ Chung, 3 lượt con trỏ thật, các mã được dùng còn tồn tại. WER vẫn 30 câu/379 từ; manifest NestWidget vẫn đúng bốn tên. Không sửa fixture/đáp án.
- `git diff --cached --check` và `git show --check`: đạt. Worktree sạch.
- Chưa chạy app thật, kiểm thử ý định/runtime, gửi ngay, đo click, giọng thật hoặc buổi nghiệm thu. Không thay số chưa đo bằng kết quả tài liệu.
- Không đọc key, không gọi API ShopAIKey, không cài gói, không đổi thiết bị/micro. Chi phí API phần việc này: 0đ.

## Lệnh kiểm tra lại

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check e4be9280e615c544ff0a207b08d62dab8a031428
git -C /home/duckcy/work/live-assistant/.worktrees/la-po diff --stat a314421..e4be9280e615c544ff0a207b08d62dab8a031428 -- docs/spec
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
wc -w -l /home/duckcy/work/live-assistant/.worktrees/la-po/docs/spec/g2-quickstart.md
```

## Bước tiếp theo

- Đã gửi la-lead HEAD và chuỗi commit qua Herdr; đọc lại thấy báo cáo trong hàng đợi của la-lead, ô nhập không còn chứa báo cáo. Chờ review/gộp và chuyển brain/voice/frontend/QA phần L-17..L-22 cùng thao tác buổi nghiệm thu.
- la-qa/la-voice thực hiện kiểm thử và phép đo thiết bị; la-lead chuẩn bị bản tích hợp chạy 10 phút trước khi mời chủ dự án. T4.5 không tự tuyên bố runtime đã sẵn sàng.
- Tôi tiếp tục phần việc được la-lead giao; mọi quyết định cần chủ dự án vẫn đi qua la-lead.
