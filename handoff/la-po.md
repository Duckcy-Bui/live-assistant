# Bàn giao la-po

Cập nhật: 2026-10-22 20:46:23 +0700.

## Đang làm và tiến độ

- T4.14 (`38f6805`) review đạt/gộp main700d34a.
- T4.15 xong phần chấm và sửa prompt, chuyển review: `374e484615b3d329cf62820e472ccaf9531d989e`.
- Nhánh la-po, merge main fast-forward tới `2e8889b` trước làm; worktree sạch sau commit. Không gộp main/push hoặc sửa code của agent khác.

## Bàn giao

- `docs/spec/t4.15-selftest-review.md`: bảng9câu từ hai JSON tự thử20:21/20:23, đối chiếu must_include/critical_errors theo ID, giữ trích dẫn và SHA nguồn.
- Tổng9/17ý bắt buộc;4/9lượt đủ ý nhưng N02 vi phạm ý không suy0 từ chưa dữ liệu, còn3/9đạt nội dung fixture (C01/C02/D01). Ba lượt đó vẫn có điểm cần sửa về cách nói/suy luận; không tuyên bố đạt trải nghiệm hoặc G2.
- (a) N01 Import→Bob; C03 Nghĩ kỹ→Vĩ kĩ, Haiku vẫn thắng; không sửa initial_prompt/đoán tên bằng prompt.
- (b) D02/G02 tts_failed chỉ còn nửa câu trong assistant_done/answer; chấm phần phát không đạt, không tự suy model từng sinh đủ/thiếu gì ở câu mất.
- (c) G01 sai20.000 thay120.000; N01 list dài và mô tả nguồn thiếu căn cứ; C01/C03 nghe như hứa tự xem, có backtick; C02 khẳng định nguyên nhân thiếu xác thực khi ảnh chỉ cho403; N02 chưa dữ liệu→chưa ai; C02/D01 câu đầu14/23từ.
- `profiles/system.md` + bốn hồ sơ:1–3câu ngắn, câu đầu≤12từ có ích, không list/Markdown/backtick; chỉ hướng dẫn tự làm, không hứa thao tác hộ; số đúng dòng/nhãn/đơn vị/đủchữsố, chưa rõ thì nói rõ; không khẳng định nguyên nhân thiếu chứng cứ/suy0. Giữ chỉ dẫn bí mật/ảnhcũ/injection/phạmvi hồ sơ.
- Giữ nguyên manifest/ID/initial_prompt/bộWER và log/đáp án nguồn.
- Việc kèm theo user20:45: `docs/spec/voice-commands.md` VC-09 đổi20→40đ theoL-27, đồng bộ ca kiểm VC-15 cuối tệp. Không đổi lệnh khác.

## Đã kiểm tra gì

- Đọc nguồn9lượt và các ca đúng ID; Python kiểm đủ9ID, tổng9/17,4lượtđủý/3đạtnộidung, đếm câu đầu14/23, trích dẫn/SHA, Markdown/table/link và chỉ7tệp đúng scope.
- Nạp tệp thật qua server.brain.profiles.load_profiles bằng Python stdlib;4hồsơ thành công. Promptghép code1887/NestWidget1928/viếttàiliệu1862/chung1835byte≤2400. Byte không phải token/tiền.
- Xác minh nguồn JSON/cases/manifest không đổi soHEAD; initial_prompt giữ nguyên.
- git diff --cached --check và git show --check đạt; worktree sạch.
- Không gọi API/đọc key/bật server/chạy lại benchmark/thu âm/đổi service; chi phí phầnviệc0đ.
- Kiểm tĩnh+nạp dữ liệu không chứng minh model làm theo; bảng chấm là bảncũ, chưa có kết quả sau sửa prompt.

## Lệnh kiểm tra lại

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check 374e484615b3d329cf62820e472ccaf9531d989e
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --stat 374e484615b3d329cf62820e472ccaf9531d989e
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
```

## Bước tiếp theo

- Đã gửi bảng/hash la-lead qua Herdr để review/gộp; đọc lại đúng pane w1:pH thấy toàn bộ thông điệp đã vào hàng đợi, ô nhập không giữ bản nháp. Chưa coi lead đã xử lý/review, không gửi lặp. La-qa chạy lại trongT4.12 sau bản tích hợp sẵn sàng.
- Chạy lại phải ghi STT/modelthắng/giọngdựphòng/mấtcâu; chấm nội dung vàA4/format/độdài riêng, giữ cả lỗi cũ. STT vàB1 cần bằng chứng sửa ở đúng khâu, không lấy promptngắn làm chứng minh đãhếtlỗi.
