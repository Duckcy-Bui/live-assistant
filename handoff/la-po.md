# Bàn giao la-po

Cập nhật: 2026-10-22 21:27:10 +0700.

## Đang làm và tiến độ

- T5.5 (`4f8459f`) review đạt/gộp main7971082; Q1–Q4 memory và observe chờ chủ dự án qua la-lead.
- T4.18 xong chấm/sửa prompt offline, chuyển review: `30bac5d1e1d217c0c54a476fb152f6f1d525705f`.
- Đã merge main fast-forward tới `f740487` trước làm. Chỉ5tệp: bảng chấm mới và4prompt; worktree sạch, không gộp main/push.
- Đã đọc và tuân L-31: dừng mọi API thật đến khi lead cho phép lại. Phần việc này không API từ đầu, chỉ đọc JSON/nạp prompt/kiểm tài liệu.

## Nội dung bàn giao

- Bảng `docs/spec/t4.18-prompt-v2-review.md` đủ B01–B16 và V01–V08 theo nguồn và must_include/critical_errors. Nêu các nhãn cần review/đạt hẹp, không gọi là đạt toàn bộ G2.
- Baseline8/16,19/28ý; L-29 bốn/8,10/14ý; tổng12/24,29/42ý. Cũ3/9; cùng tám ca không có C03 thì cũ3/8. Tập mới không kiểm Sonnet/C03. Không quy tăng tỷ lệ cho prompt vì STT/history/voice khác.
- B07 suy chưa dữ liệu→chưa có người là1lỗi nghiêm trọng đã xác nhận. V06 đổi30lượt thành30lựa chọn: thiếu ý và sai đơn vị, nhãn critical Đổi số liệu để QA review, không tự tăng số lỗi chắc chắn.
- B11/B12 đủ hai số nhưng thêm ý cần sửa báo cáo; B14 có đúng Sổ tay120.000 nên qua cột bắt buộc hẹp, vẫn nói chưa thấy Song sổ tay và thêm nhãn Búi sai. Ghi rõ không phải câu hoàn toàn đúng.
- (a) Ba N01 Import→Mo/Bo/Bot. (b) B05 trả lời rỗng/interrupted/0phát, failed_segs[]: khác B1, không suy mất3câu từ total-played. Cả24failed_segs[],23lượt khác played=total chỉ ACK giả lập.
- D02/G02 không còn nửa câu như cũ; G02đạt3/3, không gán công sửa B1 cho prompt.
- (c) G01 sai20.000/tựcộng140.000; C01hai lượt cài ngay trước kiểm; N02 vẫn suy0; D01/D02 lệch ý/đảo trước sau/đổi đối tượng. Cần QA pin ảnh D01, with_frame không chứng minh đúng snapshot.
- Cách nói:23/23 không backtick/list/hứa tự mở/chạy hộ rõ như cũ;9/23câu đầu vẫn quá12từ. Không dùng số đoạnvoice60ký tự làm số câu.
- Chỉ sửa4prompt khi có bằng chứng lặp: system kết luận tách câu/không tự cộng khi hỏi một dòng; code kiểmPython/venv/dependency trước cài; NestWidget tránh chưa ai/suy0; tài liệu giữtrước-sau/đơn vị/đối tượng và không thêmýngoàinguồn.
- Giữchung.md,manifest/initial_prompt/bộWER/JSON/đápán nguyên trạng. Prompt mới này chưa sinh ra24câu vừa chấm và chưa đo lại.
- Không phân tích latency/giá. B12–B16 GPU tranh chấp vẫn chấm nội dung. L-30 timinggói20ms và L-31 phíGemini làm số cũ không phải cam kết hiện tại.

## Đã kiểm tra gì

- Đọc đủ24answer/STT/metadata, đápán8ca và bảng T4.15. Python đối chiếu marker/ID/mode/must, tổng19/28+10/14=29/42, điểm8+4=12, đếm câu đầu14đúnggiớihạn/9quádài trong23khôngrỗng.
- Xác minh SHA256 và file nguồn không đổi; bảng/link/Markdown/UTF-8 đúng, đúng5tệp phạm vi.
- Loader nạp4hồsơ: code2197/NestWidget2142/tài liệu2188/chung1991byte, đều≤2400. Chỉ đọc/nạp dữ liệu, không LLM.
- git diff --cached --check và git show --check đạt, worktree sạch.
- Không API/key/server/thiết bị/service/benchmark mới. Chưa có bằng chứng hiệu quả sau sửaT4.18; chi phí phần việc0đ.

## Lệnh kiểm tra lại

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check 30bac5d1e1d217c0c54a476fb152f6f1d525705f
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --stat 30bac5d1e1d217c0c54a476fb152f6f1d525705f
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
```

## Bước tiếp theo

- Đã gửi hash/bảng cho la-lead qua Herdr, kèm V06 cần QA review và các trường hợp đạt hẹp. Đọc lại đúng pane w1:pH thấy toàn bộ thông điệp đã vào hàng đợi, ô nhập trống; chưa coi lead đã xử lý, không gửi lặp.
- Theo L-31 tiếp tục chỉ offline/fake; không chạy lại trả tiền trừ khi lead cho phép lại. QA pin snapshot/history/prompt hash trước lần đo hợp lệ sau đó.
