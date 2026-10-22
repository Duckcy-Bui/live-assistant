# Bộ 30 câu WER GĐ2 đọc bằng VieNeu (không phải giọng thật)

- Giọng: VieNeu-TTS v3 Turbo, **Ngọc Huyền** (giọng chính theo L-37), chạy trong máy, 0đ.
- Nguồn: lượt đo T4.40 lúc 23:37 ngày 22/10/2026 (`server/voice/spike/vieneu_path_bench.py`, commit edcffee). Audio đi đúng đường thật: worker → Unix socket → SpeechStream, PCM 24 kHz. Mỗi file là cả câu; câu nào bị tách làm 2 câu nhỏ thì được nối liền như lúc phát.
- Đã đổi sang mp3 64 kbit/s, mono 24 kHz. Kiểm tính toàn vẹn bằng `sha256sum -c SHA256SUMS`.
- Văn bản trong `texts.tsv`, khớp `docs/spec/g2-wer-script.tsv`.
- Dùng cho bài đo nói chen GĐ3 với chuỗi L-37 (T5.27, `docs/spike/duplex-l37.md`): engine `fixture` phát lần lượt các file này qua loa, đặt bằng `--voice-set 'tts_fixture_dir="tests/fixtures/tts/g2-vieneu"'`.
- Không dùng làm giọng của người nói khi chấm WER.
