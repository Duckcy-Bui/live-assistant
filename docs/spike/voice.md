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

**Đo lại ở Capture 50%** (L-09, 19:02):
- Tạm đặt `amixer -c 1 sset Capture 50%`, tức giá trị thô 32, +6,75 dB.
- Script có `trap` để luôn trả về `amixer -c 1 sset Capture 63`. Đã kiểm tra sau khi trả: 63 [100%] [30.00dB], hai kênh.

| Chỉ số | Capture 100% (+30 dB) | Capture 50% (+6,75 dB) |
|---|---|---|
| Nền, chưa phát gì | −3,9 dBFS, 19% mẫu chạm trần | −27,6 dBFS, **0%** chạm trần. Khoảng 10 ms: p10/p50/p90 = −35,8 / −29,9 / −25,1 dBFS |
| VAD trên nền | Báo `speech_start` | Vẫn báo `speech_start` ở 0,6 s, vì nền có tiếng Firefox của chủ dự án phát ra loa (−28,6 dBFS ở monitor) |
| Trong lúc phát TTS (volume 0.6) | −0,5 dBFS | −29,8 dBFS, gần bằng nền |
| Whisper nghe bản thu | WER 0,21 | WER 0,21: "Bạn có nghĩa rồi push and branch feature, sau đó tạo pull request trên GitHub." |
| VAD khi trợ lý đang nói (ngưỡng 300 ms) | `speech_start` 1,18 s (trước lúc phát) | `speech_start` 2,18 s (trong lúc phát), tức là sẽ tự ngắt lời mình |

Kết luận:
- Ở mức 50%, micro hết bão hoà.
- Nhưng giọng trợ lý phát ra loa vẫn lọt vào micro đủ rõ để Whisper nghe ra và VAD tưởng là người dùng nói chen. Vì vậy **đường thô không có AEC thì bắt buộc `half_duplex`** (L-09 đã chốt cho GĐ2).
- Tiếng media khác phát ra loa (video, nhạc) cũng làm VAD báo nhầm. Đây là rủi ro khi dùng loa mà không có tai nghe.

**Đề xuất mức thu lâu dài** (chủ dự án quyết định):
- `Capture` khoảng **50%** (+6,75 dB) và giữ `Internal Mic Boost` ở 1 (+10 dB).
- Lý do 1: ở 100%, micro chạm trần ngay cả khi phòng im lặng, làm hỏng cả VAD lẫn AEC. Ở 50%, nền khoảng −28 dBFS và không còn chạm trần.
- Lý do 2: còn khoảng 25 dB dự phòng cho giọng nói.
- **Chưa đo** mức giọng thật của chủ dự án ở mức 50%. Nếu giọng thường dưới −30 dBFS thì nâng lên 60–65%. `autoGainControl` của Firefox cũng tự bù được một phần.

**Nguyên nhân:**
- Mức thu của ALSA đang ở tối đa: `Capture` 63/63 (+30 dB) cộng `Internal Mic Boost` 1/3 (+10 dB), tổng **+40 dB**.
- Với mức khuếch đại đó, tiếng phòng và tiếng Firefox đang phát đã làm micro bão hoà. VAD coi đó là tiếng nói, dù không ai nói.
- Tín hiệu bị cắt ngọn (chạm trần) còn làm hỏng khử vọng, vì thuật toán AEC giả định đường truyền tuyến tính.

**Chưa đo:**
- Tai nghe BT: chưa kết nối (`wpctl` không có node bluez đang chạy).
- Đường có khử vọng của Firefox: cần trang của la-frontend. Bài này hợp với E2E của la-verify ở GĐ2.

**Đề xuất:**
1. Mức thu: xem đề xuất ở trên. Hiện máy đã được trả về 100% như cũ.
2. **`half_duplex = true` khi dùng loa** làm mặc định ở GĐ2, tức là không nhận nói chen khi trợ lý đang nói. Lý do: ở đường thô, Whisper nghe lại được giọng trợ lý, và VAD đang báo nhầm ngay cả khi phòng im lặng.
3. **`half_duplex = false` khi dùng tai nghe.** Ở GĐ3 đo lại với khử vọng của Firefox và mức thu đã hạ. Nếu khi phát TTS mà VAD không báo `speech_start` nhầm, thì cũng tắt `half_duplex` cho loa.
4. Thêm vào thiết kế: khi mới kết nối, máy chủ kiểm tra mức nền micro. Nếu mức nền > −20 dBFS thì gửi `notice` "micro đang quá nhạy" để người dùng biết.

**Bài đo AEC của Firefox cho E2E ở GĐ2** (la-verify / la-qa chạy trên trang thật, máy chủ ghi trace):
1. Mở trang, bật micro (`echoCancellation: true`), dùng loa, `half_duplex = false`, không phát media nào khác.
2. Máy chủ phát 5 câu TTS qua TTS_OUT. Người dùng im lặng.
   - Đạt khi: không có `speech_start` nào trong lúc `speaking`.
   - Đạt khi: Whisper chạy trên đoạn mic lúc đó ra rỗng hoặc bị loại.
3. Lặp lại, nhưng người dùng nói chen ở câu thứ 3.
   - Đạt khi: có `speech_start` trong ≤0,3 s.
   - Đạt khi: `tts_state stopped` đến trong ≤0,5 s, tính từ gói AUDIO_IN có tiếng đầu tiên.
4. Lặp lại bước 2 với `echoCancellation: false` để so sánh.
5. Ghi mức thu (`amixer -c 1 sget Capture`) cùng kết quả.
6. Nếu bước 2 đạt ở mức thu đề xuất, bỏ `half_duplex` cho loa từ GĐ3.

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

## 6. Khởi động, làm nóng và health (GĐ2)
Đo ngày 22/10/2026. Mỗi lần đo chạy một tiến trình Python mới; model đã có sẵn trong cache trên đĩa. Câu thử là `gemini-2.5-flash-preview-tts__Kore__s1.mp3` (7,4 s). Đo 2 lần mỗi kiểu.

| Đo | Không làm nóng | Có `warmup()` |
|---|---|---|
| Nạp Whisper large-v3-turbo fp16 | 1.848–1.891 ms | 1.785–1.967 ms (nằm trong warmup) |
| Chạy Whisper câu giả để làm nóng | — | 662–669 ms |
| **STT lượt đầu của người dùng** | **734–751 ms** | **534–549 ms** |
| STT lượt 2, 3 | 532–554 ms | 519–546 ms |
| Silero: nạp / khối đầu | — | 20 ms / 3 ms |
| **Piper: câu đầu (gồm nạp) / sau đó** | ~1.200–1.300 ms (ước theo warmup) | 1.207–1.282 ms trong warmup, **sau đó 19–27 ms** |
| Tổng `warmup()` | — | 4.228–4.521 ms |
| Từ lúc mở tiến trình đến khi sẵn sàng | 3,8–3,9 s (chưa làm nóng, chưa nạp Piper) | 6,0–6,4 s |
| VRAM của process / RAM (RSS) | — | 2.180 MiB / 917 MiB |

- Làm nóng giúp lượt đầu nhanh hơn ~200 ms ở STT. Nếu lỡ rơi xuống tầng Piper thì nhanh hơn ~1,2 s, vì không phải nạp model lúc đang có người chờ.
- Gọi `server.voice.bridge.preload(cfg)` (tức `health.warmup`) một lần lúc `server.app` khởi động, trước khi nhận kết nối. Gọi lặp không nạp lại.
- `voice_health()` trả các trường sau:
  - `ready`, `status` (`cold`, `loading`, `ready`, `degraded`, `error`);
  - `gpu` (tên GPU, VRAM tổng/đã dùng/còn trống, VRAM của process; lấy qua `nvidia-smi`, cache 5 s);
  - `models` (whisper / silero / piper);
  - `warmup` (các số đo ở trên);
  - `problems`.
- Ý nghĩa `status`:
  - `degraded`: vẫn chạy được, nhưng hoặc Piper lỗi (mất tầng dự phòng cuối), hoặc VRAM còn < 500 MiB.
  - `error`: Whisper hoặc Silero lỗi, hoặc không thấy GPU.
- Tầng /ws dùng `ready` để hiện "sẵn sàng" trên trang.

## 7. Chạy lâu 30 phút: không thấy rò rỉ (GĐ2)
`server/voice/spike/soak.py`, chạy ngày 22/10/2026 từ 19:46 đến 20:16.
- Cấu hình: VAD Silero thật, Whisper large-v3-turbo thật trên GPU, TTS giả, brain giả, trang giả (ack `tts_state`). Cửa sổ chốt 700 ms để có nhiều lượt. Cứ 20 lượt thì cho Piper đọc 1 câu.
- Audio vào là file mẫu TTS (Gemini Kore + bộ g2 coral), không phải giọng người. Chi phí 0đ.
- Số thô ở `docs/spike/voice-bench/soak-30m.json`, mẫu mỗi 30 s.

| Chỉ số | Kết quả |
|---|---|
| Số lượt | 3.189 lượt (10 lượt bị luật chặn loại); 159 lần Piper |
| **VRAM của process** | **2.180 MiB cố định suốt 30 phút** (cả 61 mẫu đều bằng nhau) |
| STT (cả lượt) | p50 499 ms, p95 560 ms, max 1.090 ms. p50 theo từng khoảng 30 s nằm trong 486–531 ms, không tăng dần |
| Task asyncio còn sống | 1 (chỉ task chính) suốt 30 phút; `session._tasks` = 0 |
| Stream giữ lại | Tối đa 8 (giới hạn có chủ đích, để nhận ack muộn) |
| RAM (RSS) | 926 → 998–1.007 MiB ở phút 3–15, sau đó **giảm** còn 336–341 MiB đến hết |

- RSS giảm không phải do dọn bộ nhớ. Lúc đó máy đang thiếu RAM: `free -m` cho thấy swap dùng 5,9/8 GB, do các agent và ứng dụng khác chạy cùng. Kernel đã đẩy phần trang ít dùng của tiến trình (thư viện, model CPU) ra swap.
- Từ phút 3 đến phút 15, lúc chưa bị đẩy ra swap, RSS đi ngang ở 998–1.007 MiB, chênh không quá 10 MiB. Không thấy RAM tăng theo số lượt.
- **Kết luận:** không thấy rò rỉ VRAM, task hay stream. RAM đi ngang trong phần đo được không bị ảnh hưởng bởi swap.
- **Lưu ý cho GĐ4:** máy có 23,7 GB RAM, nhưng swap đã dùng 5,9 GB khi cả team đang chạy. Khi chạy thật chỉ có ứng dụng này nên sẽ nhẹ hơn. Nếu sau này thấy lượt đầu chậm sau lúc rảnh lâu, nghi trước tiên là bị đẩy ra swap.
- **VRAM khi chạy chung:** trong lúc đo có thêm một tiến trình khác giữ một bản Whisper nữa (2.180 MiB, `.venv` ở gốc repo, chỗ la-lead ráp T4.6). Hai bản cộng lại vẫn còn ~1,7 GB trống trên card 6 GB. Thêm bản thứ ba thì CUDA báo OOM (đã gặp ở test). Khi chạy thật chỉ nên có một tiến trình giữ Whisper.

## 8. T4.10: `gpt-4o-mini-tts` không trả header (đo 22/10, 20:38–20:46)
Script `server/voice/spike/tts_conn_probe.py` gọi API thật qua chính `OpenAiTts`, mỗi request một câu rất ngắn. Trace của httpcore cho biết request mở kết nối TCP mới hay dùng lại, lúc gửi xong header, lúc nhận header. Một request bị coi là treo khi chờ quá 30 s, tức `read timeout` của httpx.

| Kịch bản | Số request | Treo (không có header sau 30 s) | Trong đó trên kết nối TCP **mới** | Có header nhưng > 6 s |
|---|---|---|---|---|
| `seq`: nối tiếp, cách 0,5 s, client chung (20:40) | 10 | **4** | 3 | 0 |
| `burst`: 3 × 3 request song song (20:42) | 9 | **4** | 4 | 0 |
| `turn`: mỗi lượt 2 song song + 1 sau đó, giống bản thật (20:38 và 20:44) | 24 | 0 | 0 | 1 (11,1 s) |
| `turn_nokeep`: như `turn`, không giữ kết nối (20:45) | 12 | 0 | 0 | 0 |

Request thành công: thời gian chờ header p50 1,02 s, p90 2,01 s, lớn nhất 11,1 s (n=47).

**Kết luận:**
1. **Không phải do kết nối keep-alive đã chết.** 7/8 request treo nằm trên kết nối TCP vừa mở. Kịch bản không giữ kết nối cũng không tốt hơn.
2. **Không chỉ do gửi song song.** Gửi nối tiếp từng cái một vẫn treo 4/10.
3. Request treo **dồn vào từng khoảng thời gian**: 8/8 rơi vào 20:40–20:43, còn 20:44–20:46 thì 0/24. Request đã gửi xong header nhưng phía shop (hoặc kênh OpenAI phía sau) không trả lời. Đây là lỗi ở phía nhà cung cấp, client không sửa được.
4. Mẫu "request thứ 3 trở đi" trong tự test của la-lead nhiều khả năng chỉ là trùng hợp với khoảng shop bị nghẽn. Request thứ 3 thường mở lúc request đầu vừa xong, đúng khi tải đang cao.
5. Nhận một bản sẵn có chưa giúp được: request treo là treo hẳn, nên chờ thêm vô ích. Hiện chưa biết request treo có bị tính tiền không. Billing của cả team tăng 120đ trong lúc đo, nhưng số này lẫn cả các request của agent khác.

**Độ dài câu so với thời gian chờ byte đầu** (20:52–20:54; 3 lần mỗi mức, gửi nối tiếp, `docs/spike/voice-bench/tts-len-vs-ttfb.json`):
| Số ký tự | Byte đầu (s), 3 lần | Trung vị |
|---|---|---|
| 21 | 5,67 · 2,61 · 3,02 | 3,02 |
| 58 | 1,28 · 1,33 · 2,82 | 1,33 |
| 119 | 10,06 · 5,51 · 5,34 | 5,51 |
| 197 | 9,64 · 2,48 · 6,30 | 6,30 |

Shop trả audio OpenAI sau khi tổng hợp xong **cả câu**, nên câu dài thì chờ lâu hơn. Nhiễu theo thời điểm vẫn lớn: có lần câu 21 ký tự mất 5,7 s.

**Tự test bản thật sau khi sửa** (`bench/live_selftest.py`, 9 lượt, máy chủ chạy từ nhánh la-voice `9a1d4e5`, 20:47–20:51, tốn 219đ theo ledger):
- **Mất câu: 0/9 lượt.** Lần trước, D02 và G02 mất câu đầu. Lần này C02 có 1 câu bị trần soạn sẵn từ chối, được hoãn tới promote rồi phát bình thường (L-27).
- **Chuyển dự phòng: 1 lần.** C01, câu 2: openai timeout byte đầu, chuyển sang gemini. Log WARNING ghi đủ engine, seg, kind.
- Lúc khởi động không có request nào tới huggingface.co.
- Thời gian chờ byte đầu TTS của câu đầu (`tts_request` → `tts_api_first_byte`), 9 lượt: 1,05 · 1,25 · 1,25 · 1,65 · 2,54 · 2,76 · 2,87 · 3,26 · 5,24 s.

  Đây là phần lớn nhất của độ trễ còn lại khi chốt bằng Enter. Tính từ `turn_final_ms` đến `playback_start_ms`, các lượt chốt bằng Enter mất 4,1–8,7 s.

## 9. Tự test L-29 trên bản thật (22/10, 21:08–21:11)
- Máy chủ chạy từ cây chính (main `b64b78b`, có L-29) bằng `bin/live-assistant --no-browser`.
- 8 lượt `bench/live_selftest.py`: 4 lượt chốt bằng Enter, 4 lượt chờ 5 s. Kết quả ở `bench/results/t4.16-l29-selftest-20261022-2108.json`.
- Tắt máy chủ bằng SIGINT; sau đó cổng 8770 trống và GPU không còn tiến trình nào.

| Chế độ | `final → tts_first_byte` (ms) | p50 | p90 | Baseline trước L-29 (la-qa, p50/p90) |
|---|---|---|---|---|
| Enter | 4.769 · 3.897 · 4.344 · 6.244 | **4.556** | **5.802** | 6.436 / 11.047 |
| Chờ 5 s | 171 · 6.315 · 1.188 · 1.561 | **1.374** | **4.889** | 3.143 / 6.267 |

(p90 nội suy trên 4 mẫu.)

- **Engine thắng, tính trên 17 câu:** gpt-4o-mini-tts 14, Gemini 2 (D01 câu 1, G01 câu 0), Piper 1 (N02 câu 0).
  - Hedge đã bắn 5 lần. Một lần Gemini bắn ra nhưng thua chính openai (lượt 2, câu 2), bị huỷ sau ~1 s.
  - Baseline trước đó: 7 lần chuyển dự phòng trên 16 lượt.
- **Câu mất: 0.** Cả 8 lượt đều có `sentences_played = sentences_total`, `failed_segs = []`.
  - `seg_status`/`unplayed_segs` chưa có trong file kết quả, vì la-brain đang làm phần chép sang `assistant_done`. Nhưng `played = total` ở mọi lượt, tức là không có câu nào chưa phát.
- **Câu đầu chậm nhất:**
  - N02, 6,3 s: chờ 5 s nhưng không có bản soạn sẵn dùng được, LLM ra chữ đầu sau 2,6 s. Ở câu đầu, openai và Gemini đều chưa có tiếng nên Piper thắng ở mốc 3,0 s (byte đầu sau 3,07 s).
  - G01, 6,2 s: LLM 2,6 s; Gemini thắng ở khoảng 3 s.
  - Cả hai có độ trễ **TTS** được chặn ở ~3,1 s đúng như thiết kế L-29. Phần dư là LLM và thời gian chờ có đủ câu đầu.
- **Tiền:** ledger tăng 334,2đ cho 8 lượt, trong đó `unknown` tăng 172,1đ. `unknown` gồm các bản thua bị huỷ, đang được giữ ở mức trần ước tính; con số thật phải đối soát với trang usage của shop.

## 10. T4.17: shop tính tiền request bị huỷ thế nào (đo 22/10, 21:16–21:20)
- Thí nghiệm chạy lúc không ai khác gọi API: đọc số dư 4 lần trong 30 s trước đó, không thay đổi.
- Mỗi request chạy riêng, rồi chờ `GET /v1/dashboard/billing/usage` đứng yên 12 s.
- Tổng chênh lệch số dư trong cả khoảng (5.798,9đ) **bằng đúng** tổng các thí nghiệm, nên không lẫn request của người khác.
- Số thô ở `docs/spike/voice-bench/shop-billing-cancel.json`.

| Request | Shop tính mỗi lần (đ) | Ước tính của voice |
|---|---|---|
| gpt-4o-mini-tts đọc hết (×3) | 4,88 · 4,88 · 3,95 | 4,62 · 4,52 · 3,26 (thấp hơn shop khoảng 6–19%) |
| gpt-4o-mini-tts huỷ ở 0,3 s, trước header (×3) | 4,88 · 4,88 · **0** | — (2/3 lần vẫn bị tính đủ) |
| Gemini 2.5 flash TTS đọc hết (×2) | 24,58 · 17,86 | 18,71 · 17,85 (lấy theo `usageMetadata`) |
| Gemini huỷ ở 0,5 s, trước byte đầu (×2) | **0** · **0** | — |
| **Gemini huỷ ngay sau byte đầu (×2)** | **3.822 · 1.911** | — |

- **Kết luận:** ngắt stream Gemini sau byte đầu làm shop tính một khoản cố định rất lớn. Đây là lý do có **L-31 (bỏ Gemini khỏi chuỗi)**.
- OpenAI bị huỷ trước header thường vẫn bị tính đủ tiền (2/3 lần), nên giữ `mark_unknown` cho bản thua là đúng.
- Ước tính tiền OpenAI của voice đang **thấp hơn** shop: 3,95–4,88đ theo shop so với 3,26–4,62đ theo ước tính. Cần chỉnh hệ số khi đối soát (T4.17).
- **Bài học:** thí nghiệm có rủi ro về tiền phải thử 1 lần, xem số rồi mới chạy tiếp. Lần này tôi chạy cả chuỗi một mạch và tốn 5.733đ chỉ cho 2 lần huỷ Gemini.

## 11. T4.23: so 3 giọng Piper bằng Whisper nghe lại (22/10, 21:53–21:56)
Piper đọc 30 câu `g2-wer-script.tsv` (379 từ), rồi chế độ WER cục bộ cho Whisper large-v3-turbo nghe lại, có `initial_prompt` theo hồ sơ. Số thô ở `docs/spike/voice-bench/piper-voice-compare.json`. Độ trễ đo trên CPU, mỗi câu một lần, sau khi đã nạp model, gồm cả bước đổi sang 24 kHz.

| Giọng | WER tổng | Code | NestWidget | Viết tài liệu | Chung | Thời gian tổng hợp mỗi câu, p50 / p90 / max |
|---|---|---|---|---|---|---|
| **vi_VN-vais1000-medium** | **19,0%** | 17,0% | 38,2% | 10,1% | **8,0%** | 72 / 83 / 94 ms |
| vi_VN-25hours_single-low | 35,4% | 36,0% | 40,2% | 39,3% | 25,0% | 69 / 81 / 91 ms |
| vi_VN-vivos-x_low | 50,1% | 54,0% | 63,7% | 41,6% | 38,6% | 59 / 71 / 77 ms |

Để so sánh: cũng bộ câu này, giọng `gpt-4o-mini-tts` coral được Whisper nghe lại với WER 6,6% (mục 8 của báo cáo WER).

- **Chọn vais1000-medium** (đang dùng). Câu thuần Việt nghe khá rõ: hồ sơ Chung 8%, Viết tài liệu 10%. Hai giọng còn lại tệ hơn nhiều vì mất thanh điệu.
- Điểm yếu là từ tiếng Anh: espeak đọc theo kiểu tiếng Việt. Các từ Whisper nghe sai gồm python, terminal, traceback, git, commit, branch, pytest, fastapi, typescript, api, NestWidget, Brand Context, Shot, Outfy, pdf, docx, heading, Google Docs, slide, Firefox. Vì vậy hồ sơ NestWidget lên 38% và Code 17%.
- Độ trễ không phải vấn đề: dưới 0,1 s mỗi câu.
- Nếu hạ mốc Piper xuống 1,5 s, khoảng 60% lượt Enter sẽ nói bằng Piper. Câu tiếng Việt vẫn nghe được, nhưng tên kỹ thuật tiếng Anh sẽ khó nghe.
- Cách giảm (đề xuất, chưa làm): thêm một từ điển phiên âm cho Piper, chỉ áp dụng ở engine Piper. Ví dụ README → "rít mi", npm → "en pi em", GitHub → "gít hắp", Python → "pai thon". Lấy danh sách từ `initial_prompt` của các hồ sơ.

## 12. T4.22: tính lại tiền lần chạy cuối của la-qa theo giá mới
- File: `bench/results/t4.12-final-20261022-32.json`.
- Shop tăng 604,38đ; ledger cũ ghi 695,61đ, lệch +15,09%.
- Tách 117 request trong ledger theo dạng id: TTS là uuid hex 32 ký tự, LLM là uuid có gạch.

| Nhóm | Ledger cũ | Theo giá T4.22 |
|---|---|---|
| TTS estimated (65 request openai đọc hết) | 242,43 | 273,46 (×1,128 = 1.410/1.250) |
| TTS final (8 request Piper) | 0 | 0 |
| TTS unknown (8 bản openai thua, giữ ở mức trần) | 77,39 | 33,95 (giá đủ của câu: ×70/180×1,128) |
| LLM estimated (32) | 280,38 | 280,38 (không đổi, phần của brain) |
| LLM unknown (4, huỷ giữa chừng) | 95,41 | 95,41 (không đổi) |
| **Tổng** | **695,61 (+15,1%)** | **683,20 (+13,0%)** |

- Riêng phần TTS chỉ kéo được từ +15,1% xuống +13,0%. Sai lệch còn lại nằm ở các khoản **unknown**.
  - Nếu phần đã biết (LLM estimated cộng TTS đọc hết) là đúng, thì shop chỉ tính khoảng 50đ cho các khoản unknown.
  - Trong khi ledger mới vẫn ghi 129đ cho chúng.
- Để đạt ≤10% cần thêm một trong hai:
  - (a) Bản openai thua: ghi theo kỳ vọng 2/3 giá đủ, thay vì giá đủ (33,95 → 22,6đ). Tổng thành 671,9đ, lệch +11,2%.
  - (b) Brain ghi LLM bị huỷ theo số token đã stream, thay vì mức trần.
  - Làm cả hai, giả sử LLM bị huỷ chỉ tốn khoảng 30% mức trần, thì tổng khoảng 605đ, lệch gần 0%.
- Mẫu nhỏ (8 bản TTS thua, 4 lần huỷ LLM), nên tỉ lệ trên chỉ là ước lượng.

## 13. T4.26: `tts-1` so với `gpt-4o-mini-tts` (22/10, 21:56–21:59, API được phép riêng cho việc này)
- 7 request, chạy từng cái một, không huỷ stream giữa chừng. Câu tiếng Việt 57–59 ký tự (W01, W04, W15, W22).
- `tts-1` dùng giọng alloy, `gpt-4o-mini-tts` dùng giọng coral.
- **Tiền thật theo `shop_usage`: 42,98đ.** Request `tts-1` đầu tiên được chạy riêng: 7,37đ.
- Số thô ở `docs/spike/voice-bench/t4.26-tts1-vs-mini.json`.

| Model | Byte đầu (s), từng câu | Trung vị | Shop tính mỗi câu | Whisper nghe lại |
|---|---|---|---|---|
| tts-1 (alloy) | 11,29 · 3,52 · 10,71 · 7,70 | **9,2** | ~7,3đ (công thức của voice ước 3,4đ) | WER 2,0% (4 câu) |
| gpt-4o-mini-tts (coral) | 1,58 · 2,94 · 3,52 | **2,9** | 3,95–4,89đ (voice ước sau T4.22: 4,2–5,5đ) | WER 2,6% (3 câu) |

- **Không đổi engine chính.** Lúc đo, `tts-1` chậm hơn rõ (trung vị 9,2 s so với 2,9 s) và đắt hơn (~7,3đ so với ~4,5đ mỗi câu). Chất lượng tiếng Việt của hai bên tương đương.
- Shop tính `tts-1` gần gấp đôi bảng giá công khai ($18/1M ký tự). Công thức `PRICE_PER_CHAR` của voice cho `tts-1` vì vậy thấp hơn thật, nhưng `tts-1` không nằm trong chuỗi nên không ảnh hưởng gì.

## 14. T4.27: từ điển phiên âm cho Piper (22/10, 22:0x; offline, GPU dùng cho Whisper)
- `server/voice/tts/piper_lexicon.py`: khoảng 80 từ và cụm từ kỹ thuật tiếng Anh, viết lại bằng chính tả tiếng Việt, **chỉ** dùng trước khi đưa cho Piper. Ví dụ: README → "rít mi", npm → "en pi em", Python → "pai thon", NestWidget → "nét uýt dịt", Google Docs → "gu gồ đóc".
- Bật/tắt bằng `[tts].piper_lexicon`, mặc định bật.
- Piper tổng hợp có yếu tố ngẫu nhiên (`noise_scale`), nên mỗi cấu hình được đo lặp. Cách đo: vais1000 đọc 30 câu WER, Whisper nghe lại.

| | WER tổng (các lần đo) | Trung bình | Thuật ngữ nghe sai |
|---|---|---|---|
| Không từ điển | 19,0 · 15,8 · 16,6 · 17,4% | 17,2% | 18–22 |
| **Có từ điển** | 13,7 · 14,8 · 14,8 · 13,7% | **14,3%** | **10–12** |

- Theo hồ sơ (có từ điển): Chung 2,3–3,4%, Code 10–12%, Viết tài liệu 5,6–13,5%, NestWidget 26–36%.
- Mức cải thiện là khoảng 3 điểm WER và gần một nửa số thuật ngữ nghe sai. Whisper chỉ là thước đo gần đúng; tai người có thể nghe khác.
- Một lượt chỉnh thêm (branch → "bờ ren", API → "ây pi ai"…) cho 15,3%, nằm trong độ dao động nên đã bỏ, giữ bản đầu.
- Tên riêng của NestWidget vẫn khó nghe nhất. Nếu hạ mốc Piper xuống 1,5 s thì hồ sơ NestWidget sẽ bị ảnh hưởng nhiều nhất.

## 15. T4.35: từ điển Piper cho tên riêng NestWidget (22/10, 22:3x; offline, GPU dùng cho Whisper)
- Bộ câu (11): W09–W16 và câu trả lời mẫu của N01, N03, N04 trong `cases.json`. Câu trả lời mẫu chính là những gì Piper sẽ phải đọc; chúng có Import, Reject, Regenerate, runtime, model.
- Piper vais1000 đọc, Whisper nghe lại. Đo lặp vì Piper có yếu tố ngẫu nhiên.
- Script: `server/voice/spike/piper_lexicon_eval.py`. Số thô: `docs/spike/voice-bench/t4.35-*.json`.
- Có hai kiểu "người nghe":
  - `profile`: prompt thật của hồ sơ NestWidget (chỉ có 4 tên riêng);
  - `vocab`: prompt có đủ 22 tên riêng, giả lập người dùng đã quen tên trong sản phẩm. Chỉ dùng để đánh giá, không đổi cấu hình thật.

| Từ điển | WER, người nghe `profile` (5 lần) | WER, người nghe `vocab` (3 lần) |
|---|---|---|
| Không có | 32,0% | 26,5% |
| **Bảng hiện tại + Import/Reject/Regenerate/model** | **29,6%** | **20,7%** |
| Thử v2 (cách viết khác cho 15 từ) | 32,0% | 24,6% |

- **Giữ bảng hiện tại**, thêm 4 từ: Import → "im pọt", Reject → "ri dếch", Regenerate → "ri gien nơ rết", model → "mô đồ". Biến thể v2 không tốt hơn, nên đã bỏ.
- Các từ vẫn hay bị nghe sai: Brief, Shot, Canvas, NestWidget, Brand Context, Clip versions, UGC, Instagram. Đây là giới hạn của Piper và espeak vi; viết lại bằng chính tả tiếng Việt chỉ giúp được một phần.
- Khi người nghe đã biết tên sản phẩm, lỗi giảm khoảng 6 điểm (26,5 → 20,7%). Nghĩa là với chủ dự án vốn quen các tên này, Piper dễ nghe hơn con số 29,6%.
- Gợi ý cho la-po (không thuộc voice): `initial_prompt` của hồ sơ NestWidget hiện chỉ có 4 tên. Thêm Brief, Canvas, AI Generation, Shopify… có thể giúp Whisper nghe **giọng thật** của chủ dự án tốt hơn. Nhưng trước đây thêm danh sách tiếng Anh dài từng kéo Whisper sang tiếng Anh (voice.md mục 8), nên phải đo bằng giọng thật trước khi đổi.

## 16. T4.37: TTS tiếng Việt chạy trong máy trên GPU (22/10, 22:59–23:07)
- Không gọi API trả tiền; chỉ tải model từ Hugging Face.
- Mỗi model một venv riêng ở `~/.cache/la-voice-ttsr/`, không đụng `.venv` chung.
- Harness: `server/voice/spike/local_tts_bench.py`. Số thô: `docs/spike/voice-bench/t4.37-local-tts.json`. Mẫu nghe: `tests/fixtures/tts/vieneu/`.

| Model | License | Kết quả trên RTX 3050 6 GB |
|---|---|---|
| **VieNeu-TTS v3 Turbo** (`pnnbao-ump/VieNeu-TTS-v3-Turbo`, gói `vieneu` 3.8.3) | **Apache-2.0** (thẻ model ghi rõ được dùng cả thương mại) | Xem bảng dưới |
| F5-TTS ViVoice (`hynt/F5-TTS-Vietnamese-ViVoice`) | CC-BY-NC-SA-4.0, "Non-commercial research use only": dùng hằng ngày cho cá nhân là **vùng xám** | **CUDA hết VRAM** ngay cả khi chạy một mình (tiến trình 5,6 GiB), 2/2 lần. Có lẽ `model_last.pt` là checkpoint huấn luyện. Không vừa card khi chạy cùng Whisper |
| viXTTS (`capleaf/viXTTS`) | Coqui Public Model License (phi thương mại) | Không đo: license, và thẻ model ghi không tương thích thư viện TTS gốc |

**VieNeu v3 Turbo** đọc 30 câu WER (`infer_stream`, 48 kHz, PyTorch trên GPU). Whisper nghe lại có prompt hồ sơ.

| Lần | Giọng | Byte đầu p50 / max | RTF | WER (Whisper) | Ghi chú |
|---|---|---|---|---|---|
| 1 | Ngọc Huyền (nữ, Bắc) | **0,110 / 0,126 s** | 0,61 | **1,6%** | Nạp lần đầu 57 s (gồm tải model); đã cache thì 5–6 s |
| 2 | Ngọc Huyền | 0,111 / 0,284 s | 0,61 | 2,1% | Chạy **cùng lúc** với Whisper 2,2 GB đang nhận dạng |
| 3 | Minh Quân (nam, Bắc, mặc định) | 0,109 / 0,118 s | 0,61 | 4,0% | |

- **VRAM:** tiến trình VieNeu 1.512 MiB (torch đỉnh 1.089 MiB). Chạy chung với Whisper, đỉnh của cả card là **3.861 / 6.144 MiB**, còn khoảng 2,2 GB trống.
- **So sánh trên cùng bộ 30 câu:**

| Engine | WER | Byte đầu | Tiền |
|---|---|---|---|
| gpt-4o-mini-tts coral (shop) | 6,6% | trung vị 2,9 s, có lúc treo | ~4–5đ/câu |
| Piper vais1000 + từ điển | 14,3% | ~0,07 s | 0đ |
| **VieNeu v3 Turbo** | **1,6–4,0%** | **0,11 s** | **0đ** |

- RTF 0,61 nghĩa là sinh nhanh hơn tốc độ đọc. Stream sẽ không bị đứt giữa câu khi chỉ có một luồng.
- Có 23–25 giọng sẵn (Bắc, Trung, Nam); danh sách nằm trong file JSON.
- Gói tự gắn watermark không nghe thấy. Muốn tắt thì dùng `apply_watermark=False`; Apache-2.0 cho phép.
- Đường suy luận không gửi gì ra ngoài. Chỉ `vieneu/serve.py` (không dùng) gọi `api.ipify.org`. Khi chạy nên đặt `HF_HUB_OFFLINE=1`.

**Đề xuất** (chưa làm, cần la-lead và chủ dự án duyệt):
1. Đưa VieNeu v3 Turbo vào chuỗi TTS. Hướng mạnh nhất là **làm engine chính**: byte đầu 0,11 s so với 2,9 s, 0đ, WER thấp hơn. Chuỗi mới: VieNeu → `gpt-4o-mini-tts` → Piper.
2. Chạy VieNeu trong **tiến trình riêng** dùng venv riêng (torch 2.8 cu128, transformers 5.x), nói chuyện với server qua 127.0.0.1 hoặc pipe. Không gộp vào `.venv` chung, để tránh xung đột thư viện CUDA với ctranslate2/faster-whisper. Engine voice mới (`vieneu_local`) gọi tiến trình đó; stream PCM 48 kHz, đổi về 24 kHz (hoặc khai `rate=48000` trong TTS_OUT).
3. Chủ dự án nghe vài giọng để chọn giọng mặc định (mẫu ở `tests/fixtures/tts/vieneu/`).
4. Nếu chạy VieNeu trên GPU: tổng VRAM khoảng 3,9 GB, ổn. Phương án dự phòng là VieNeu ONNX trên CPU (tác giả báo byte đầu 140–400 ms), chưa đo.
