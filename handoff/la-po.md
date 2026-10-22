# Bàn giao la-po

Cập nhật: 2026-10-22 19:11:08 +0700.

## Đang làm và tiến độ

- T1.5 (`ee827a5`) và T2.4 (`dbfe4fa`) đã được la-lead review đạt và gộp vào main theo thông báo của la-lead.
- T2.4b (`a7a4e61`) đã được la-lead review đạt và gộp. Đang làm T3.1: docs/spec/voice-commands.md, cách nói tự nhiên/hành vi/câu đáp/trường hợp dễ nhầm; chỉ chuẩn bị tài liệu GĐ3.
- Nhánh `la-po`, worktree `/home/duckcy/work/live-assistant/.worktrees/la-po`. Worktree sạch sau commit; không gộp main, không push.
- Đã đọc lại `docs/decisions.md` cây chính, đủ L-01..L-09; các ngưỡng L-04 vẫn cần chủ dự án duyệt.

## Ba tệp bàn giao lần này

1. `profiles/manifest.toml`: chỉ đổi `initial_prompt` của nestwidget sang đúng 17 từ/cụm từ sản phẩm được la-lead đưa: NestWidget, AI Generation, Shopify, Instagram, shoppable, UGC, widget, Brief, Shot, Canvas, Clip versions, Merge, Enhance, Brand Context, Assistant, Video workflow, Outfy. Chuỗi 171 byte UTF-8, dưới giới hạn nội bộ 300 byte. Bỏ checkpoint/manifest/runtime/source/acceptance/handoff; ba hồ sơ khác giữ nguyên.
2. `docs/spec/g2-wer-script.tsv`: đồng bộ W09–W16 sang từ vựng sản phẩm để tránh bộ đo vẫn dùng ngôn ngữ quy trình cũ. Vẫn 30 câu, nay 379 từ theo khoảng trắng; 22 câu khác giữ nguyên, bốn ID và mã câu giữ nguyên. Chưa có kết quả WER, không thay kết quả đo đã tồn tại.
3. `docs/spec/gd1-owner-brief.md`: bản trình GĐ1 ngắn (33 dòng/632 từ theo khoảng trắng), mô tả cách dùng, dữ liệu/tiền, ngưỡng kế hoạch, đề xuất cần duyệt theo L-04, đúng 9 dòng tóm tắt L-01..L-09 và ba câu hỏi qua la-lead (thiết kế/dữ liệu, ngưỡng đề xuất, mức micro khoảng 50% lâu dài). Có hạn chế GĐ2 dùng loa chưa nhận lời khi đang nói; không coi duyệt thiết kế là nghiệm thu.

## Các tệp đã bàn giao từ T2.4 vẫn có hiệu lực

- `docs/spec/acceptance.md`: mốc `speech_end_ms`/`turn_final_ms` theo L-01, 17 mã tiêu chí.
- `profiles/system.md` + bốn prompt riêng, ghép theo `docs/spec/profile-format.md` và L-08; `initial_prompt` chỉ cho Whisper.
- `docs/spec/g2-owner-session.md`: buổi GĐ2 18 phút + 2 phút dự phòng theo L-06, nguồn hình mẫu trong tests/fixtures/, đo giọng thật trong máy, 10 phút hỏi đáp, kiểm tra nghe/nhìn/dừng và đối soát tiền.

## Đã kiểm tra gì

- Parse TOML, đúng nguyên danh sách 17 mục, 171 byte; các hồ sơ khác khớp bản trước.
- Parse TSV: 30 mã duy nhất, ID đúng, Unicode NFC, 379 từ; chỉ 8 câu NestWidget đổi, không còn nhóm từ quy trình cũ trong 8 câu đó.
- Đọc và đối chiếu bản trình với decisions.md; kiểm tra đủ đúng một dòng cho mỗi L-01..L-09; có ngưỡng đã chốt và đề xuất riêng, câu hỏi 50% lâu dài, thời lượng GĐ2 và tuyên bố chưa nghiệm thu.
- `git diff --cached --check` trước commit và `git show --check` sau commit: đạt.
- Chưa đo hiệu quả gợi ý Whisper mới, WER giọng thật, chia sẻ GNOME hoặc độ trễ/chi phí sản phẩm. Tài liệu một trang là Markdown ngắn, chưa xuất bản PDF.
- Không đổi mức micro hoặc thiết lập hệ thống. Không đọc key, không gọi API thật; chi phí API lần này 0đ.

## Lệnh kiểm tra lại

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check a7a4e616e5843cb1b2cde271846a69aa8330dc11
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --stat a7a4e616e5843cb1b2cde271846a69aa8330dc11
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
wc -w -l /home/duckcy/work/live-assistant/.worktrees/la-po/docs/spec/gd1-owner-brief.md
```

## Bước tiếp theo

- Đã báo la-lead qua Herdr commit và số từ WER đổi từ 382 thành 379; đã đọc lại pane thấy báo cáo được nhận, ô nhập trống. Chờ la-lead review/gộp với architecture.md.
- la-lead chuyển la-brain/la-voice dùng danh sách từ sản phẩm mới và la-qa dùng TSV mới; chưa mời chủ dự án hoặc hỏi quyết định trực tiếp.
- la-lead trình bản thiết kế đầy đủ để chủ dự án duyệt dữ liệu/nơi nhận, các ngưỡng đề xuất L-04 và mức micro dùng lâu dài theo L-09. Không coi mức 50% là đã duyệt lâu dài.
