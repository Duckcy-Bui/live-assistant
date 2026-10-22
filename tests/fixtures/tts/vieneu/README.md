# Mẫu nghe VieNeu-TTS v3 Turbo (T4.37)

- Model: `pnnbao-ump/VieNeu-TTS-v3-Turbo`, license Apache-2.0 (https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo), repo https://github.com/pnnbao97/VieNeu-TTS. Gói `vieneu` 3.8.3.
- Tạo trong máy trên RTX 3050, ngày 22/10/2026. Gói tự gắn watermark không nghe thấy (mặc định của `vieneu`).
- Giọng có sẵn: "Ngọc Huyền" (nữ, miền Bắc) và "Minh Quân" (nam, miền Bắc, mặc định). Câu: W01 (code), W09 (NestWidget), W26 (chung) trong `docs/spec/g2-wer-script.tsv`.
- Đổi sang mp3 64 kbit/s cho nhẹ; bản gốc 48 kHz.
