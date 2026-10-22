# Kiểm công cụ đo WER cho buổi G2 (T4.70)

la-voice, 23/10/2026. Đối chiếu `server/voice/wer_session.py` với `docs/spec/g2-owner-session.md` (mục 1–3, 6) và `docs/spec/g2-wer-script.tsv`. Đợt này chạy khô, không nạp Whisper vì GPU đang dùng cho Soak 4. Lần chạy thật bằng audio fixture làm sau khi soak xong.

## Đã đúng
- TSV đủ 3 cột (mã câu, hồ sơ, câu chuẩn), 30 câu, 4 hồ sơ, không câu nào có chữ số. Cả 4 hồ sơ đều có trong `profiles/manifest.toml`.
- Mỗi câu dùng `initial_prompt` của hồ sơ ghi trong TSV. Câu chuẩn không lọt vào prompt nào (đã kiểm cả 30 câu).
- Chấm điểm: NFC, viết thường, bỏ dấu câu, gộp khoảng trắng, giữ dấu tiếng Việt. WER tổng = tổng lỗi / tổng từ, không lấy trung bình các câu. Có WER theo hồ sơ và danh sách từ kỹ thuật nghe sai.
- Ghi `speaker` (owner/tts/agent/other) để tách giọng thật với TTS. Lưu `tsv_sha256`, `manifest_sha256`, commit và cấu hình Whisper. Cấu hình Whisper trùng `[voice.stt]` của `config/config.toml`.
- Không lưu âm thanh, trừ khi bật rõ `--save-audio`. Kết quả nằm ở `data/wer/<giờ>-<speaker>.json` của cây chính (`data/` đã gitignore).

## Lệch đã sửa trong công cụ (commit này)
| # | Lệch | Quy định | Đã sửa |
|---|---|---|---|
| 1 | Bấm `r` **sau khi đã thấy** chữ nghe được và WER thì lượt cũ bị bỏ, không lưu | Mục 2: "giữ kết quả cũ của mọi lần thử lại và lý do". Mục 3: "đọc khác thì đánh dấu ngay và đọc lại trước khi chấm", "không loại câu chỉ vì Whisper nhận sai" | Với `--speaker owner`, mặc định **không hiện** chữ nghe được/WER từng câu, chỉ hiện "Đã ghi"; tổng kết hiện ở cuối. Bấm `r` phải chọn lý do (1 đọc vấp, 2 đọc khác câu, 3 ồn/bị ngắt). Lượt cũ được giữ trong `attempts` của câu, `summary.redo_total` đếm số lần đọc lại. WER chỉ tính lượt cuối |
| 2 | Không kiểm GPU trước khi nạp Whisper | Máy 6 GB: máy chủ đang chạy đã giữ Whisper 2,2 GB + VieNeu 1,5 GB; nạp thêm một Whisper thì hết VRAM | GPU còn dưới 2.600 MiB thì dừng, báo "Dừng máy chủ Live Assistant trước khi đo WER" (mã 3) |
| 3 | `--files-dir` (âm thanh tạo sẵn) vẫn ghi nhãn `owner` được | Mục 3: kết quả TTS/âm thanh tạo sẵn phải ghi riêng | Từ chối `--files-dir` đi cùng `--speaker owner` |
| 4 | File kết quả quyền 0644 | Bản chép lời chủ dự án giữ cục bộ | Ghi với quyền 0600 |
| 5 | Không ghi mức thu micro | Mục 6: "Capture 50% đã kiểm lại" | Ghi `config.capture_volume` (đọc bằng `wpctl get-volume`, không đổi gì) |

## Câu đề xuất cho la-po (g2-owner-session.md)
1. **Mục 1, dòng "Có chế độ chỉ nhận dạng giọng nói trong máy…".** Thay bằng: "Đo WER bằng `.venv/bin/python -m server.voice.wer_session --speaker owner` (thêm `--mic-target <node>` nếu không dùng micro mặc định; xem `wpctl status`). Công cụ chỉ chạy Whisper trong máy, không gọi model trả lời hay TTS, không lưu âm thanh."
2. **Mục 3, thêm câu đầu.** "Trước khi đo WER, dừng máy chủ Live Assistant (Ctrl+C ở launcher) và chờ GPU trống: máy không đủ bộ nhớ cho hai Whisper cùng VieNeu. Công cụ sẽ tự dừng nếu GPU còn dưới 2.600 MiB."
3. **Mục 3, đoạn "Người đọc dùng đúng câu được hiển thị…".** Thêm: "Trong lúc đọc, công cụ không hiện chữ Whisper nghe được, để việc đọc lại chỉ dựa vào chuyện người đọc vấp hoặc đọc khác câu. Muốn đọc lại thì bấm `r` ngay sau câu rồi chọn lý do (1 đọc vấp, 2 đọc khác câu, 3 ồn hoặc bị ngắt). Lượt cũ và lý do được giữ trong file kết quả; `s` bỏ qua câu (vẫn ghi là bỏ qua), `q` dừng."
4. **Mục 3, câu "Không lưu giọng nói gốc mặc định…".** Thêm: "Kết quả ghi ở `data/wer/<giờ>-owner.json` (chỉ người dùng máy đọc được, không commit), gồm câu chuẩn, chữ nghe được, lỗi từng câu, số lần đọc lại và mức thu micro lúc đo."
5. **Mục 6, dòng "Giọng thật".** Thêm "số lần đọc lại và lý do, mức thu micro (`capture_volume`), đường dẫn file `data/wer/…-owner.json`". Nếu đo nói chen GĐ3 M3 sau này thì dùng file này làm WER đọc trong im lặng (`docs/spike/duplex-l37.md`).

## Còn chờ
- Chạy thật một lần bằng audio fixture (`--speaker tts --files-dir tests/fixtures/tts/g2-vieneu` và `tests/fixtures/tts/g2`) sau khi la-lead báo Soak 4 xong. Kết quả sẽ thêm vào cuối file này.
