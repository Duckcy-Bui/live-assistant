# Spike GĐ0: tai và miệng (T1.1, T1.2)

Người làm: la-voice. Đo ngày 22/10/2026, 18:40–19:00. Máy: RTX 3050 Laptop 6 GB, driver 595.91, Python 3.12.

## Tóm tắt
| Hạng mục | Mục tiêu | Kết quả | Đạt? |
|---|---|---|---|
| Whisper nhận dạng câu ~5 s | ≤1 s | 0,48–0,55 s trung bình (fp16, beam 5) | Đạt |
| Whisper độ đúng (từ kỹ thuật xen kẽ) | sai ≤1/10 từ | WER ≈ 0–0,6% với giọng TTS đọc chuẩn (Gemini, tts-1-hd); cao hơn khi TTS đọc lơ lớ | Đạt với mẫu TTS. **Còn cần mẫu giọng thật của chủ dự án** |
| VRAM Whisper | ≤ khoảng 2 GB | 2,04 GB sau khi nạp, đỉnh 2,19 GB (fp16). Bản int8_float16: 1,08 GB | Đạt |
| VAD Silero | phát hiện đầu/cuối câu | Báo bắt đầu sau ~0,2 s, báo hết câu sau ~0,7 s (ngưỡng im lặng 700 ms). CPU ~0,08 ms mỗi khối 32 ms | Đạt |
| TTS: câu đầu ra tiếng | ≤1,5 s | Nhanh nhất `gpt-4o-mini-tts` dạng pcm: 1,25–1,52 s. Gemini flash: 1,5–2,1 s | Gần đạt; cần đọc từng câu ngắn |
| Tiếng vọng loa / tai nghe BT | không tự nghe chính mình | Loa (đường thô): **không đạt**. Micro bão hoà vì mức thu +40 dB; Whisper nghe lại được giọng trợ lý. Tai nghe BT: chưa đo (chưa kết nối) | Không đạt / chờ; đề xuất `half_duplex` khi dùng loa (mục 4) |
| Chi phí thử TTS | ≤2.000đ | ≈460đ (theo billing của key) | Đạt |

## 1. Whisper (faster-whisper large-v3-turbo trên GPU)
Cài đặt: `.venv` trong worktree, `faster-whisper 1.2.1`, `ctranslate2 4.8.3`, `nvidia-cublas-cu12`, `nvidia-cudnn-cu12 9`. **Không cần torch.** Model tải về `~/work/live-assistant/models/` (dùng chung, đã gitignore).

Dữ liệu: 33 file TTS trong `tests/fixtures/tts/` (câu s0 đọc bởi 18 giọng, câu s1–s5 đọc bởi 3 giọng), mỗi file 2,7–7,4 s. "prompt" là có `initial_prompt` chứa danh sách từ kỹ thuật.

| Cấu hình | Nạp model | VRAM nạp / đỉnh | Thời gian TB / max (prompt) | WER TB plain → prompt | Số file WER ≤0,1 (prompt) |
|---|---|---|---|---|---|
| float16, beam 1 | 1,8 s | 2042 / 2188 MiB | 0,53 / 2,61 s | 0,150 → 0,137 | 23/33 |
| **float16, beam 5** | 1,7 s | 2042 / 2188 MiB | 0,55 / 2,41 s | 0,149 → **0,111** | **25/33** |
| int8_float16, beam 1 | 2,6 s | 1082 / 1164 MiB | 0,47 / 1,77 s | 0,160 → 0,185 | 23/33 |

WER (beam 5, có prompt) theo **giọng TTS đã đọc**. Con số này phản ánh cả độ rõ của giọng TTS:
| TTS | WER TB |
|---|---|
| gemini-2.5-flash-preview-tts (9 file) | 0,006 |
| gemini-2.5-pro-preview-tts | 0,0 |
| tts-1-hd | 0,0 |
| gemini-3.1-flash-tts-preview | 0,10 (Kore đánh vần "README") |
| gpt-4o-mini-tts | 0,15 |
| tts-1 | 0,23 |
| speech-2.8-turbo (MiniMax) | 0,10 |

Nhận xét:
- Với giọng đọc chuẩn, Whisper nghe đúng gần hết: "README", "npm install", "VS Code", "handleSubmit", "pull request", "GitHub", "Docker container", "memory limit", "JSON", "parse response".
- `initial_prompt` có ích: sửa "Pass Response" → "parse response", "Handle Submit" → "handleSubmit", "Path" → "PATH". Nên cho mỗi hồ sơ việc một danh sách từ riêng.
- Lỗi còn lại chủ yếu do TTS đọc sai, ví dụ "node_modules" bị đọc thành "node underscore modules", hoặc giọng sage đọc lơ lớ.
- **Rủi ro ảo giác:** file `tts-1__nova__s5.mp3` khiến Whisper bịa ra câu khác hẳn ("Các bạn có thể nhận thêm những bộ phim này..."), mất 2,4–2,9 s. Bản chính thức cần chặn bằng `no_speech_prob`, `avg_logprob`, `compression_ratio`, và chỉ đưa vào Whisper đoạn có tiếng theo VAD.
- PyAV 19 không hợp với `faster_whisper.decode_audio` (lỗi `metadata_errors`). Spike tự giải mã bằng ffmpeg. Bản chính thức nhận PCM 16 kHz trực tiếp từ trình duyệt nên không bị ảnh hưởng.
- **Đề xuất:** float16, beam 5, `language='vi'`, `condition_on_previous_text=False`, `initial_prompt` lấy theo hồ sơ việc. Nếu cần nhường VRAM thì dùng int8_float16 (1,1 GB, độ đúng kém hơn một chút).

## 2. VAD (Silero v6 ONNX, có sẵn trong faster-whisper)
Chạy streaming theo khối 512 mẫu (32 ms) và giữ state h/c giữa các khối. Ngưỡng 0,5 để bắt đầu và 0,35 để kết thúc; phải có ≥200 ms tiếng thì mới tính là bắt đầu. Luồng thử gồm 4 câu TTS xen giữa các khoảng im lặng 1–2,5 s.

| Ngưỡng im lặng | Nhiễu | Số câu phát hiện / thật | Trễ báo bắt đầu | Trễ báo hết câu |
|---|---|---|---|---|
| 300 ms | không | 5 / 4 (cắt đôi 1 câu) | 190–240 ms | 320–360 ms |
| 500 ms | không | 5 / 4 (cắt đôi 1 câu) | 190–240 ms | 510–550 ms |
| 500 ms | SNR 20 dB | 5 / 4 | 200–240 ms | 530–610 ms |
| 500 ms | SNR 10 dB | 5 / 4 | 200–430 ms | 610–720 ms |
| **700 ms** | không | **4 / 4** | 190–240 ms | 700–740 ms |
| 800 ms | không | 4 / 4 | 190–240 ms | 830–870 ms |

- Câu "Bạn commit rồi push lên branch feature, sau đó..." (giọng coral) có khoảng ngừng ~0,6 s ở dấu phẩy. Với ngưỡng ≤500 ms, VAD cắt câu này làm đôi. Người thật cũng hay ngừng giữa câu.
- **Đề xuất cho thiết kế (T2.1):** chốt hết lượt ở 700 ms. Có thể chạy Whisper sớm khi im lặng được 400–500 ms. Nếu người dùng nói tiếp trong vòng 700 ms thì bỏ kết quả đó và ghép đoạn mới vào.
- Chi phí CPU không đáng kể: trung bình 0,08 ms mỗi khối, p99 0,2 ms.
- Ước tính trễ phần "tai" sau khi người dùng nói xong: 0,7 s (VAD) + 0,5 s (Whisper) ≈ **1,2 s**.

## 3. TTS tiếng Việt qua ShopAIKey (T1.2)
`GET /v1/models` trả 182 model, trong đó có các model TTS sau:
- OpenAI: `tts-1`, `tts-1-hd` (và bản `-1106`), `gpt-4o-mini-tts`.
- Gemini: `gemini-2.5-flash-preview-tts`, `gemini-3.1-flash-tts-preview`, `gemini-2.5-pro-preview-tts`.
- MiniMax: `speech-01/02/2.6/2.8` -turbo/-hd.

Cách gọi:
- OpenAI và MiniMax: `POST /v1/audio/speech`.
- Gemini: gọi kiểu gốc `POST /v1beta/models/<model>:streamGenerateContent?alt=sse` với header `x-goog-api-key`. Gemini trả về PCM 24 kHz theo từng đoạn.

Câu mẫu s0: "Bạn mở file README rồi chạy lệnh npm install nhé." Độ trễ đo từ lúc gửi yêu cầu đến khi nhận byte audio đầu tiên (TTFB), qua shop, mỗi giọng đo 1 lần.

| Model | Giọng đã thử | TTFB TB (min–max) | Nhận hết | đ / phút audio | Whisper nghe ra (WER s0) |
|---|---|---|---|---|---|
| gpt-4o-mini-tts (mp3) | coral, nova, sage, ash | 1,63 s (1,27–2,07) | 1,80 s | ~58đ | ash 0,1 · coral 0,1 · nova 0,2 · sage 0,5 |
| gpt-4o-mini-tts (**pcm**) | coral | **1,25–1,52 s** | ≈ TTFB + 0,1 s | ~58đ | (thử thêm, không lưu file) |
| tts-1 | nova, alloy, onyx | 2,77 s (2,40–3,27) | 2,89 s | ~57đ | alloy 0 · onyx 0,2 · nova 0,7 |
| tts-1-hd | nova, shimmer | 2,92 s | 2,97 s | ~109đ | 0 · 0 |
| gemini-2.5-flash-preview-tts | Kore, Aoede, Puck, Charon | 1,76 s (1,52–2,13) | 3,43 s | ~253đ | 0 cả 4 |
| gemini-3.1-flash-tts-preview | Kore, Puck, Leda | 1,55 s (1,53–1,59) | 3,74 s | ~405đ | Kore 0,3 · Puck 0 · Leda 0 |
| gemini-2.5-pro-preview-tts | Kore | 2,36 s | 5,06 s | ~471đ | 0 |
| speech-2.8-turbo (MiniMax) | Vietnamese_kindhearted_girl | 3,89 s | 4,11 s | ~370đ (theo billing) | 0,1 |

- Bảng giá lấy từ `GET https://api.shopaikey.com/pricing`. Tỷ giá shop: 3.250đ = $1 credit. Tổng billing của đợt thử khớp ước tính (229đ so với 239đ ở đợt chính).
- Nếu trợ lý nói khoảng 20 phút mỗi giờ: `gpt-4o-mini-tts` hoặc `tts-1` tốn ~1.150đ/giờ; Gemini 2.5 flash ~5.000đ/giờ; Gemini 3.1 flash ~8.100đ/giờ. Trần GĐ3 là ≤7.000đ/giờ cho **toàn bộ** hệ thống, nên Gemini TTS sẽ chiếm phần lớn ngân sách.
- Shop trả audio OpenAI gần như cùng một lúc (nhận hết ≈ TTFB + 0,1–0,2 s), nên độ trễ phụ thuộc độ dài câu. Muốn nhanh thì cắt câu đầu thật ngắn và đọc từng câu. Gemini thì stream dần từng đoạn.

### File để chủ dự án nghe (cùng câu s0)
Thư mục: `tests/fixtures/tts/`. Tên file theo mẫu `<model>__<giọng>__s0.mp3`. Danh sách đầy đủ, kèm độ trễ và chi phí, nằm trong `manifest.json`.

Đề xuất danh sách nghe trước:
1. `gemini-2.5-flash-preview-tts__Kore__s0.mp3`, `__Puck__s0.mp3`: Whisper nghe đúng 100%, có vẻ là giọng Việt bản xứ nhất. Đắt gấp ~4 lần OpenAI.
2. `gemini-3.1-flash-tts-preview__Leda__s0.mp3`, `__Puck__s0.mp3`: TTFB ổn định 1,5 s, đắt nhất trong nhóm flash.
3. `gpt-4o-mini-tts__ash__s0.mp3`, `__coral__s0.mp3`: rẻ, TTFB nhanh nhất, nhưng có thể nghe giọng hơi "Tây".
4. `tts-1-hd__shimmer__s0.mp3`, `tts-1__alloy__s0.mp3`: Whisper nghe đúng, nhưng TTFB ~2,4–3 s.

Phát thử: `pw-play tests/fixtures/tts/gemini-2.5-flash-preview-tts__Kore__s0.mp3`

## 4. Tiếng vọng (đo 22/10 19:00–19:05 theo L-06, chỉ phát file mẫu TTS)
Cấu hình đo:
- Loa và micro tích hợp: card `HDA Intel PCH`, node `alsa_input.pci-0000_00_1f.3.analog-stereo`.
- Phát `gemini-2.5-flash-preview-tts__Kore__s3.mp3` (5,6 s) bằng `pw-play --volume 0.6`.
- Thu bằng `pw-record` 16 kHz, đường thô, **không có** khử vọng của Firefox.
- Đã phát 2 lần. Lần 1 lỗi khi in kết quả nên chỉ dùng số của lần 2.

| Chỉ số | Kết quả |
|---|---|
| Mức nền của micro, chưa phát gì | **−3,9 dBFS, 19% mẫu chạm trần** (bản thu s16 2 s, khoảng 10 ms ở trung vị −5,6 dBFS) |
| Mức trong lúc phát | −0,5 dBFS, chỉ cao hơn nền 2,1 dB |
| Whisper nghe bản thu | "Bạn có nghĩ, rồi push lên branch feature, sau đó tạo thêm request trên GitHub." (WER 0,21): **trợ lý nghe ra được câu của chính mình** |
| StreamingVad trên bản thu | Báo `speech_start` ở 1,09 s, tức **trước** lúc bắt đầu phát (1,5 s). Ngưỡng 300 ms dùng khi trợ lý đang nói cũng báo ở 1,18 s |
| Tiếng đang phát ra loa lúc đo (Firefox của chủ dự án) | −28,6 dBFS ở monitor của loa |

**Nguyên nhân:**
- Mức thu của ALSA đang ở tối đa: `Capture` 63/63 (+30 dB) cộng `Internal Mic Boost` 1/3 (+10 dB), tổng **+40 dB**.
- Với mức khuếch đại đó, tiếng phòng và tiếng Firefox đang phát đã làm micro bão hoà. VAD coi đó là tiếng nói, dù không ai nói.
- Tín hiệu bị cắt ngọn (chạm trần) còn làm hỏng khử vọng, vì thuật toán AEC giả định đường truyền tuyến tính.

**Chưa đo:**
- Tai nghe BT: chưa kết nối (`wpctl` không có node bluez đang chạy).
- Đường có khử vọng của Firefox: cần trang của la-frontend. Bài này hợp với E2E của la-verify ở GĐ2.

**Đề xuất:**
1. Hạ mức thu micro về khoảng 40–50%, ví dụ `amixer -c 1 sset Capture 50%`, rồi đo lại. Việc này đổi cấu hình âm thanh của máy chủ dự án, nên **cần chủ dự án cho phép**. Muốn trả lại như cũ thì chạy `amixer -c 1 sset Capture 100%`. Tôi chưa đổi gì.
2. **`half_duplex = true` khi dùng loa** làm mặc định ở GĐ2, tức là không nhận nói chen khi trợ lý đang nói. Lý do: ở đường thô, Whisper nghe lại được giọng trợ lý, và VAD đang báo nhầm ngay cả khi phòng im lặng.
3. **`half_duplex = false` khi dùng tai nghe.** Ở GĐ3 đo lại với khử vọng của Firefox và mức thu đã hạ. Nếu khi phát TTS mà VAD không báo `speech_start` nhầm, thì cũng tắt `half_duplex` cho loa.
4. Thêm vào thiết kế: khi mới kết nối, máy chủ kiểm tra mức nền micro. Nếu mức nền > −20 dBFS thì gửi `notice` "micro đang quá nhạy" để người dùng biết.

## 5. Tái lập
```
cd ~/work/live-assistant/.worktrees/la-voice
python3 server/voice/spike/tts_probe.py --plan main            # chỉ in kế hoạch + ước tính, KHÔNG gọi API
python3 server/voice/spike/tts_probe.py --plan main --run      # gọi thật, bỏ qua file đã có
.venv/bin/python server/voice/spike/stt_bench.py --compute float16 --beam 5 --json /tmp/stt.json
.venv/bin/python server/voice/spike/vad_bench.py --silence-ms 700
.venv/bin/python server/voice/spike/echo_probe.py --yes-play --label loa    # chỉ khi chủ dự án có mặt
```
Kết quả thô: `docs/spike/voice-bench/*.json`.
