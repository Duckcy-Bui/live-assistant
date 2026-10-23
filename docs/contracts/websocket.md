# Hợp đồng WebSocket giữa trang và máy chủ (T2.3, bản nháp v1)

Người viết: la-frontend. Ngày 22/10/2026. Trạng thái: **nháp, chờ la-lead gộp vào thiết kế GĐ1**. Phía máy chủ đã có khung chạy được ở `server/app/` (T2.7).
Liên quan: `docs/spike/frontend.md` (T1.4), `docs/spike/voice.md` (T1.1–T1.2), `PLAN.md` mục 2.

## 1. Nguyên tắc
- Mỗi lúc chỉ có **một kết nối**, giữa một tab Firefox và máy chủ Python ở `127.0.0.1`.
- Frame **text** là JSON UTF-8, dùng cho điều khiển, chữ, trạng thái và chi phí.
- Frame **binary** dùng cho dữ liệu nặng: micro lên, khung hình lên, TTS xuống. Mỗi frame binary là đúng một gói, có header 16 byte.
- **Máy chủ quyết định** VAD, lượt nói, nói chen, chọn model và chi phí. Trang thu, phát, hiển thị, và báo lại những gì nó đã làm.
- Số nhị phân dùng **little-endian**. Thời điểm `t_ms` là mili giây Unix (`Date.now()` ở trang, `time.time()*1000` ở máy chủ). Hai đầu chung một máy nên chung đồng hồ.
- Thứ tự message được WebSocket giữ nguyên. Không cần đánh số lại.
- Không có key, không có đường dẫn file cá nhân nào đi qua giao thức này.

## 2. Kết nối
- URL: `ws://127.0.0.1:<port>/ws`. Trang được máy chủ đó phục vụ, nên cùng origin.
- **Máy chủ phải kiểm `Origin`**: chỉ nhận `http://127.0.0.1:<port>`. Sai thì từ chối với mã 4003. Lý do: một trang web lạ đang mở trong Firefox vẫn có thể thử nối vào cổng trong máy.
- Máy chủ chỉ nghe ở `127.0.0.1` (S2).
- Message đầu tiên của trang **phải** là `hello`. Máy chủ trả `welcome`. Trước `welcome`, trang không gửi gì khác. Quá 5 s không có `hello` thì máy chủ đóng với mã 4000.
- Có kết nối mới (tab khác, hoặc tải lại trang) thì máy chủ đóng kết nối cũ với mã 4001, kết nối mới thắng.

## 3. Frame binary

### 3.1 Header chung, 16 byte
| Byte | Kiểu | Trường | Ý nghĩa |
|---|---|---|---|
| 0 | u8 | `kind` | `0x01` micro lên, `0x02` khung hình lên, `0x81` TTS xuống |
| 1 | u8 | `ver` | Luôn `1` |
| 2–3 | u16 | `flags` | Hiện để `0`. Bên nhận bỏ qua bit lạ |
| 4–7 | u32 | `seq` | Số thứ tự riêng cho từng `kind`, tăng 1 mỗi gói, quay vòng về 0 sau 2³²−1. Đặt lại về 0 mỗi lần kết nối |
| 8–15 | f64 | `t_ms` | Thời điểm, ý nghĩa theo từng `kind` |

Python: `struct.Struct('<BBHId')`. JS: `DataView` với `littleEndian = true`.
`kind` lạ hoặc `ver` khác 1: bỏ gói đó và gửi `notice` mã `bad_packet`. Không đóng kết nối.

### 3.2 `0x01` AUDIO_IN: micro, trang → máy chủ
- Payload ngay sau header: **PCM Int16 LE, mono, 16 000 Hz**.
- Mỗi gói 20 ms (320 mẫu, 640 byte). Máy chủ phải nhận được mọi độ dài từ 160 đến 4096 mẫu.
- `t_ms` = lúc trang nhận gói từ AudioWorklet. Gói ra đều 50 gói/giây (đã đo ở T1.4).
- Trang gửi **liên tục**, kể cả khi trợ lý đang nói, để máy chủ bắt được nói chen. Trang ngừng gửi khi tạm dừng nghe (mục 4.3), khi dừng phiên (mục 4.5) hoặc khi mất kết nối.
- Trang **không đệm** âm thanh trong lúc mất kết nối. Câu nói trong lúc mất kết nối bị bỏ, để không gửi lên một câu cũ khi kết nối lại.
- Khử tiếng vọng và lọc ồn là của trình duyệt (`echoCancellation`, `noiseSuppression`, `autoGainControl` đều bật).

### 3.3 `0x02` FRAME_IN: khung hình, trang → máy chủ
Header chung, rồi 12 byte header riêng, rồi JPEG.

| Byte | Kiểu | Trường | Ý nghĩa |
|---|---|---|---|
| 16–17 | u16 | `width` | Chiều rộng JPEG, px |
| 18–19 | u16 | `height` | Chiều cao JPEG, px. Cạnh dài ≤ `max_edge` (`[app].max_edge`, mặc định 1280, cho phép tới 1456; T4.73) |
| 20–21 | u16 | `diff_bp` | Mức đổi so với khung gửi trước, theo phần vạn (0–10000) |
| 22 | u8 | `reason` | Lý do gửi, xem bảng dưới |
| 23 | u8 | — | `0` |
| 24–27 | u32 | `req_id` | `id` của `frame_request` mà khung này trả lời. `0` nếu trang tự gửi |
| 28– | | JPEG | Ảnh JPEG |

Python: `struct.Struct('<HHHBBI')` cho header riêng.
`t_ms` = lúc vẽ khung từ luồng video.

| `reason` | Nghĩa |
|---|---|
| 1 | Khung đầu tiên sau khi bắt đầu chia sẻ |
| 2 | Màn hình đổi rồi đứng yên |
| 3 | Màn hình đổi liên tục quá `settle_ms` |
| 4 | Người dùng bấm "Gửi khung ngay" |
| 5 | Trả lời `frame_request` của máy chủ |
| 6 | Khung đầu tiên sau khi kết nối lại |
| 7 | Khung đầu tiên sau khi tiếp tục nhìn |

Quy định:
- Máy chủ chỉ giữ **khung mới nhất** trong RAM, không ghi xuống đĩa (S3). Mỗi lượt gọi model chỉ kèm khung đó (B6).
- Trang không gửi khung khi đang tạm dừng nhìn hoặc chưa chia sẻ.
- Khi gửi bị nghẽn, trang bỏ khung trước, không bỏ âm thanh (mục 7).

### 3.4 `0x81` TTS_OUT: giọng trợ lý, máy chủ → trang
Header chung, rồi 8 byte header riêng, rồi PCM.

| Byte | Kiểu | Trường | Ý nghĩa |
|---|---|---|---|
| 16–19 | u32 | `turn` | Lượt mà đoạn này thuộc về |
| 20–21 | u16 | `seg` | Số thứ tự câu trong lượt, từ 0 |
| 22–23 | u16 | `rate` | Tần số lấy mẫu, Hz (vd 24000) |
| 24– | | PCM | Int16 LE, mono |

Python: `struct.Struct('<IHH')`. `t_ms` = lúc máy chủ gửi gói.

- v1 chỉ dùng PCM. Cả `gpt-4o-mini-tts` (`response_format=pcm`) lẫn Gemini TTS đều trả PCM 24 kHz (theo `docs/spike/voice.md`). Model nào trả mp3 thì máy chủ giải mã ra PCM trước khi gửi.
- Nên cắt gói khoảng 100–200 ms (4 800–9 600 byte ở 24 kHz). Gói to hơn vẫn hợp lệ.
- Trang tạo `AudioBuffer` theo đúng `rate` (Web Audio tự đổi sang tần số của loa). Trang xếp các gói liền nhau, bắt đầu phát khi đã có ≥100 ms hoặc khi nhận `tts_end` của câu đó.
- Gói thuộc lượt đã bị dừng (mục 4.4) thì trang bỏ, không phát.

## 4. Message JSON
Mọi message có trường `type`. Trường lạ thì bên nhận bỏ qua; nhờ vậy thêm trường mới không làm vỡ phía bên kia. `type` lạ thì bỏ qua và ghi log.

### 4.1 Bắt tay
**`hello`** (trang → máy chủ):
```json
{"type": "hello", "proto": 1, "client": "web/0.1",
 "resume": {"session_id": "s_8f3a…", "last_turn": 12},
 "audio_in": {"format": "s16le", "rate": 16000, "frame_ms": 20, "input_latency_ms": null},
 "audio_out": {"sample_rate": 48000, "output_latency_ms": 42.7, "base_latency_ms": 10.7},
 "session": "active",
 "audio_device": {"headphones": false},
 "controls": {"vision": "on", "listen": "on"},
 "sharing": {"active": true, "width": 1920, "height": 1080, "surface": "window"}}
```
- `audio_device.headphones`: ô "Tôi đang dùng tai nghe" trên trang (T5.2), mặc định `false` và không lưu qua lần tải trang. Thiếu trường này thì máy chủ coi là `false`.
- `session`: `active` nếu trang đang chạy phiên (micro đã bật), `stopped` nếu chưa bấm "Bắt đầu" hoặc đã dừng phiên (mục 4.5). Thiếu trường này thì máy chủ coi là `active`.
- `resume` chỉ có khi trang đã có `session_id` (lưu ở `sessionStorage`). Mở trang lần đầu thì bỏ trường này.
- `audio_in.input_latency_ms` lấy từ `track.getSettings().latency` nếu trình duyệt có, không có thì `null`. `audio_out` lấy từ `AudioContext` dùng để phát TTS (`outputLatency`, `baseLatency`), chưa có thì `null`. Hai số này là **ước tính** cho L-14b khi chưa đo click.
- `sharing.surface` lấy từ `track.getSettings().displaySurface`, không biết thì `null`. **Không gửi tiêu đề cửa sổ.**

**`welcome`** (máy chủ → trang):
```json
{"type": "welcome", "proto": 1, "session_id": "s_8f3a…", "resumed": true,
 "profile": {"id": "chung", "name": "Chung"},
 "profiles": [{"id": "code", "name": "Code"}, {"id": "nestwidget", "name": "Nghiên cứu NestWidget"},
              {"id": "viet-tai-lieu", "name": "Viết tài liệu"}, {"id": "chung", "name": "Chung"}],
 "session": "active",
 "controls": {"vision": "on", "listen": "on"},
 "frame": {"interval_ms": 1000, "threshold": 0.01, "pixel_delta": 24, "settle_ms": 3000,
           "max_edge": 1280, "jpeg_quality": 0.9},
 "state": "idle",
 "health": {"ready": true, "status": "ready", "problems": []},
 "features": {"barge_in": false},
 "privacy": {"llm": "ShopAIKey (Claude)", "tts": "ShopAIKey (gpt-4o-mini-tts)", "tts_mode": "shop"}}
```
- `health`: tình trạng voice lúc này (xem `health` ở mục 4.11).
- `features.barge_in`: `false` khi phiên đang half-duplex (dùng loa, L-09). Khi đó trang **không** hiện "bạn có thể nói chen" (ui-copy mục 3). Thiếu trường này thì trang coi như `false` (T5.91, không hứa nói chen khi chưa biết).
- `features.end_of_turn_ms` (T5.91, có thể thiếu): `[voice].end_of_turn_silence_ms`, số ms im lặng để chốt câu. Trang dùng cho câu “Nói xong, im khoảng {n} giây để gửi.”; thiếu thì dùng mặc định 5000 (giá trị mặc định của khoá này).
- `audio_device`: `{headphones, half_duplex}` mà máy chủ đang áp dụng cho phiên (mục 4.12).
- `privacy`: tên nơi nhận dữ liệu **đang dùng thật**, để hiện ở màn hình đầu (ui-copy mục 1). Chủ dự án ghi đè được bằng `[app].privacy_llm` / `[app].privacy_tts`.
  - `tts_mode` (T5.74, la-po 4259793): máy chủ xét TOÀN BỘ chuỗi `[[tts.chain]]` đang áp dụng (`server/app/wiring.py` `tts_privacy`), không chỉ engine đầu.
    - `"shop"`: chuỗi có dịch vụ shop (openai/gemini); `tts` = `"ShopAIKey ({model của mục shop đầu tiên})"`.
    - `"local"`: chỉ VieNeu và/hoặc Piper trong máy.
    - `"fake"`: chạy `--fake`.
    - `null`: chuỗi có engine chưa rõ, hoặc máy chủ cũ.
  - Trang chọn cả đoạn câu giọng đọc (`#rieng-tu-giong`) theo `tts_mode`: shop → câu dự phòng kèm `tts`; local → "Giọng đọc chỉ chạy trong máy; chữ câu trả lời không gửi ra ngoài để tạo giọng."; fake → "Không gửi ra ngoài (chế độ giả)."; `null` → giữ câu cũ, không tự coi là giả hay trong máy.
  - `--tts <engine>` chỉ chạy một engine: lấy mục cùng engine trong chuỗi để có model.
- `proto` khác nhau: máy chủ đóng với mã 4000, kèm lý do.
- `profiles`: 4 ID cố định theo L-08/L-10: `code`, `nestwidget`, `viet-tai-lieu`, `chung`. Hồ sơ mặc định là `chung`. Tên hiển thị lấy từ `profiles/manifest.toml`.
- `session`: trạng thái phiên mà máy chủ đang áp dụng, theo `hello.session`.
- `frame`: tham số lấy khung nằm ở `config.toml` của máy chủ. Trang dùng các giá trị này thay cho mặc định của nó.
- `resumed: true`: máy chủ còn giữ phiên cũ. Ngay sau `welcome`, máy chủ gửi `history` và `cost`. Máy chủ không gửi `frame_request` ở đây, vì trang tự gửi khung `reason = 6` sau khi kết nối lại (mục 5).

### 4.2 Giữ kết nối
- **`ping`** (trang → máy chủ) mỗi 5 s, và 3 lần cách nhau 200 ms ngay sau `welcome`:
  `{"type": "ping", "t_ms": 1792670400123, "clock": {"offset_ms": 1.8, "rtt_ms": 0.9}}`. `clock` là kết quả trang đo được từ `pong` trước đó; chưa có thì bỏ.
- **`pong`** (máy chủ → trang): `{"type": "pong", "t_ms": 1792670400123, "server_rx_ms": 1792670400124.6, "server_tx_ms": 1792670400124.9, "server_t_ms": 1792670400124.9}`. `t_ms` chép lại từ `ping`. `server_t_ms` bằng `server_tx_ms`, giữ cho tương thích.
- **Đồng bộ đồng hồ (L-14).** Gọi t1 = `ping.t_ms`, t2 = `server_rx_ms`, t3 = `server_tx_ms`, t4 = lúc trang nhận `pong`. Trang tính `offset_ms = ((t2 − t1) + (t3 − t4)) / 2` (máy chủ − trang) và `rtt_ms = (t4 − t1) − (t3 − t2)`, rồi gửi kèm ở `ping` sau.
  - Máy chủ giữ 20 mẫu gần nhất và dùng mẫu có `rtt_ms` nhỏ nhất.
  - Máy chủ quy **mọi** thời điểm trang gửi lên về đồng hồ máy chủ trước khi chuyển cho voice/brain: `t_ms` của AUDIO_IN, FRAME_IN, `tts_state`. Chưa có mẫu nào thì offset = 0 (cùng máy).
  - Ở `tts_state`, máy chủ chuyển cho voice `t_ms` đã quy đổi, kèm `t_ms_page` (giá trị gốc) và `clock_offset_ms`.
- Trang không nhận được message nào (JSON hay binary) trong 15 s: tự đóng với mã 4008, rồi kết nối lại.
- Máy chủ không nhận được message nào trong 15 s: đóng với mã 4008.

### 4.3 Điều khiển nhìn và nghe (S3)
**`controls`**, hai chiều:
```json
{"type": "controls", "vision": "paused", "listen": "on", "by": "page"}
```
- `vision`: `on` | `paused` | `off` (`off` = chưa chia sẻ hoặc đã dừng chia sẻ). `listen`: `on` | `paused`.
- `by`: `page` (bấm nút), `voice` (câu lệnh "tạm dừng nhìn"), `shortcut` (phím tắt GNOME qua `bin/la-ctl`, mục 4.13), `server` (vd hết tiền ngày).
- Trang bấm nút: đổi trạng thái tại chỗ **ngay**, rồi gửi `controls`. Không chờ máy chủ.
- Máy chủ nhận được thì áp dụng, rồi gửi lại `controls` đầy đủ để xác nhận. Lệnh đến từ giọng nói hay phím tắt thì máy chủ gửi `controls` xuống, trang làm theo và đổi nút.
- `vision` chuyển sang `paused` hoặc `off`: máy chủ **xoá ngay khung đang giữ** và không kèm khung nào vào lượt gọi model cho tới khi có khung mới với `reason` 1, 6 hoặc 7.
- `listen` chuyển sang `paused`: trang ngừng gửi AUDIO_IN và tắt track micro (`enabled = false`). Máy chủ đặt lại VAD và bỏ câu đang nói dở. Lúc đang tạm nghe thì không bật lại bằng giọng nói được, chỉ bằng nút hoặc phím tắt.

### 4.4 Lượt nói, chữ và nói chen
Máy chủ đánh số `turn` (u32, tăng dần trong một phiên). Một lượt mới bắt đầu khi VAD báo có người nói, hoặc khi người dùng gõ chữ. Voice và brain lấy số từ cùng một bộ đếm của phiên (`next_turn()` ở `server/app/session.py`), nên hai nguồn không trùng số.

**Thứ tự giữa các message:** `state`, `user_text` và TTS do voice gửi; `assistant_text`, `assistant_done` và `cost` do brain gửi. Thứ tự giữa hai nhóm này **không cố định**. Ví dụ, `state idle` có thể đến trước `assistant_done`. Khi bị nói chen, `state user_speaking` của lượt mới đến trước `assistant_done` của lượt cũ. Trang ghép message theo `turn`, không theo thứ tự đến.

**`state`** (máy chủ → trang): dùng cho đèn trạng thái.
```json
{"type": "state", "state": "user_speaking", "turn": 13, "t_ms": 1792670401200}
```
| `state` | Nghĩa |
|---|---|
| `idle` | Đang nghe, chưa ai nói |
| `user_speaking` | VAD thấy người dùng đang nói |
| `thinking` | Đã có chữ, đang chờ model |
| `speaking` | Máy chủ đang gửi TTS |
| `budget_paused` | Đã chạm trần tiền ngày, không gọi model nữa |
| `stopped` | Phiên đã dừng (mục 4.5): không nghe, không nhìn, không gọi model |
| `error` | Lỗi, chi tiết nằm trong `notice` |

**`user_text`** (máy chủ → trang): chữ người dùng nói, do Whisper nhận ra.
```json
{"type": "user_text", "turn": 13, "text": "mở file README giúp mình", "final": false}
```
- Mỗi message **thay toàn bộ** chữ của lượt đó, không phải nối thêm.
- `final: false`: kết quả chạy sớm (khi im lặng được 400–500 ms). `final: true`: đã chốt hết lượt (700 ms).
- Máy chủ bỏ lượt (tiếng ồn, Whisper bịa chữ): gửi `{"type": "user_text", "turn": 13, "text": "", "final": true, "dropped": true}`. Trang xoá dòng của lượt đó.

**Cửa sổ chờ 5 s (L-17).** Lượt chỉ được chốt khi người dùng im lặng `end_of_turn_silence_ms` (mặc định 5000, chỉnh trong config), hoặc khi người dùng "gửi ngay". Trong lúc chờ, máy chủ soạn sẵn câu trả lời ở nền nhưng **không phát gì** trước khi chốt lượt.

**`turn_pending`** (máy chủ → trang, voice gửi qua bridge): bật/tắt đồng hồ đếm ngược "Đang chờ bạn nói tiếp…".
```json
{"type": "turn_pending", "turn": 13, "remaining_ms": 4550, "deadline_ms": 1792670406900}
{"type": "turn_pending", "turn": 13, "remaining_ms": null, "deadline_ms": null}
```
- `remaining_ms` là số: người dùng đã ngừng nói, còn chừng ấy ms nữa thì máy chủ chốt lượt. `deadline_ms` là lúc chốt, theo **đồng hồ máy chủ**. Trang quy `deadline_ms` về đồng hồ của mình bằng offset đo qua ping (mục 4.2) rồi đếm ngược. Chưa đo được offset thì đếm theo `remaining_ms`.
- `remaining_ms: null`: người dùng nói tiếp, nên trang **ẩn** đồng hồ. Lần ngừng sau, máy chủ gửi số mới.
- Lượt đã chốt thì trang nhận `user_text final: true` và ẩn đồng hồ, không cần message riêng.

**`turn_commit`** (trang → máy chủ): người dùng bấm Enter/Space (khi con trỏ không ở trong ô nhập hay trên nút) hoặc nút "Gửi ngay".
```json
{"type": "turn_commit", "by": "key", "t_ms": 1792670403100}
```
- `by`: `key` (Enter/Space) hoặc `button`. Tầng /ws chuyển cho `voice.on_client` với `t_ms` theo giờ máy chủ. Voice chốt lượt đang chờ ngay. Không có lượt nào đang chờ thì bỏ qua.
- Nói "xong" hoặc "hết" ở cuối câu cũng gửi ngay. Việc này voice tự nhận ra (bỏ từ đó khỏi chữ), trang không gửi gì.

**`text_in`** (trang → máy chủ): người dùng gõ vào ô chữ thay vì nói.
```json
{"type": "text_in", "text": "giải thích lỗi trên màn hình"}
```
Máy chủ coi như một lượt đã chốt, và trả `user_text` với `final: true` cùng `turn` mới.

**`assistant_text`** (máy chủ → trang): chữ trợ lý, nối thêm theo dòng chảy.
```json
{"type": "assistant_text", "turn": 13, "delta": "File README nằm ở "}
```

**`assistant_done`** (máy chủ → trang): lượt trả lời kết thúc.
```json
{"type": "assistant_done", "turn": 13, "text": "File README nằm ở thư mục gốc…",
 "model": "claude-sonnet-5-5", "with_frame": true, "interrupted": false,
 "timing": {"speech_end_ms": 1792670402000, "turn_final_ms": 1792670402700,
            "llm_first_text_ms": 1792670405100, "tts_first_byte_ms": 1792670406400,
            "playback_start_ms": 1792670406520, "output_latency_ms": 42.7},
 "sentences_total": 3, "sentences_played": 3, "deferred": null, "failed_segs": []}
```
- `text` là phần người dùng **đã nghe** (`SpeechResult.spoken_text`, theo ACK của trang). Trang thay phần đã nối bằng bản này, trừ trường hợp `failed_segs` khác rỗng (xem dưới).
- `sentences_total`, `sentences_played`, `deferred`, `failed_segs` (la-brain chuyển nguyên từ `SpeechResult` của voice; thiếu thì `null`):
  - `sentences_total` / `sentences_played`: số câu của lượt / số câu trang đã ACK phát xong. **Không** suy ra mất câu từ hiệu hai số này, vì số đã phát phụ thuộc ACK.
  - `deferred`: các câu TTS bị hoãn (T4.10 của la-voice). Trang không hiển thị gì riêng.
  - `failed_segs`: danh sách `seg` voice xác định là **không có âm thanh**. Khác rỗng thì trang giữ nguyên chữ đã stream (để người dùng còn đọc được) và hiện câu ui-copy mục 5: "Chưa phát được giọng đọc. Bạn vẫn có thể đọc câu trả lời bên dưới."
  - Trang bỏ qua mọi trường không biết của `assistant_done`.
- Nguồn LLM của lượt (T5.57; chỉ gửi khi bật `[brain.fallback_provider]`, cùng nghĩa với `cost.last` ở mục 4.8):
  - `answered_provider`: id nguồn của attempt thắng, tức attempt đã tạo câu trả lời; `null` nếu không có câu trả lời.
  - `answered_provider_is_fallback`: `true` khi câu trả lời do nguồn dự phòng tạo; `false` khi do nguồn chính; `null` khi không có câu trả lời.
  - `fallback_tried`: như `cost.last.fallback_tried` (mục 4.8).
  - Trang (ui-copy 23), mục Model trên thanh trạng thái:
    - từ notice `llm_provider_fallback` của lượt đang chạy tới khi có `assistant_done`: "Đang thử nguồn dự phòng" (notice chỉ là báo thoáng qua, tối đa 1 lần mỗi 60 s mỗi phiên);
    - `answered_provider_is_fallback === true`: "Nguồn của lượt vừa rồi: nguồn dự phòng";
    - `fallback_tried === true` mà `answered_provider === null`: "Lượt vừa rồi đã thử nguồn dự phòng" (không suy từ notice);
    - nguồn chính trả lời (kể cả sau khi đã thử dự phòng), lượt thường hoặc cờ tắt: không ghi gì thêm.
- `interrupted: true` khi bị nói chen, bị huỷ câu trả lời hoặc dừng phiên. Khi đó `text` chỉ gồm phần mà người dùng **đã nghe** (tính theo `tts_state`). Phần này cũng là phần máy chủ lưu vào lịch sử hội thoại.
- `timing` dùng tên mốc L-14, đều theo **đồng hồ máy chủ**. Mốc nào chưa có thì để `null`. `tts_first_byte_ms` là lúc tầng /ws ghi gói TTS_OUT đầu tiên của lượt xuống socket. Độ trễ cảm nhận theo L-14b do la-qa tính, không tính ở đây.

**`tts_start`**, **`tts_end`** (máy chủ → trang): bao quanh các gói TTS_OUT của một câu.
```json
{"type": "tts_start", "turn": 13, "seg": 0, "rate": 24000, "format": "s16le", "text": "File README nằm ở thư mục gốc."}
{"type": "tts_end", "turn": 13, "seg": 0, "samples": 52800}
```
Nếu trang nhận gói TTS_OUT mà chưa thấy `tts_start` của câu đó, trang vẫn phát theo `rate` trong header riêng.

**`tts_state`** (trang → máy chủ): trang báo đã phát đến đâu.
```json
{"type": "tts_state", "turn": 13, "seg": 0, "state": "start", "t_ms": 1792670406520, "output_latency_ms": 42.7, "base_latency_ms": 10.7}
{"type": "tts_state", "turn": 13, "seg": 0, "state": "end", "played_ms": 2200, "t_ms": 1792670408720}
{"type": "tts_state", "turn": 13, "seg": 1, "state": "stopped", "played_ms": 640, "t_ms": 1792670409400}
```
- `start`: mẫu đầu tiên của câu được AudioContext bắt đầu phát. `tts_state start` của seg 0 là `playback_start_ms` (L-14, sau khi quy về đồng hồ máy chủ). `output_latency_ms`/`base_latency_ms` lấy từ `AudioContext` lúc đó (`null` nếu trình duyệt không có).
- `end`: phát hết câu. `stopped`: bị dừng giữa chừng. `played_ms` là thời lượng đã thật sự ra loa.
- Máy chủ dùng các mốc này để biết loa đang kêu hay không (chống tự nghe tiếng mình) và để cắt `text` khi bị nói chen.

**`tts_stop`** (máy chủ → trang): **dừng phát ngay**.
```json
{"type": "tts_stop", "turn": 13, "reason": "barge_in", "t_ms": 1792670409380}
```
- `reason`: `barge_in` (người dùng nói chen), `user_stop` (huỷ câu trả lời hoặc dừng phiên), `superseded` (có lượt mới thay), `error`.
- Trang phải: dừng mọi `AudioBufferSourceNode` của lượt `≤ turn`, xoá hàng đợi, bỏ mọi gói TTS_OUT đến sau có `turn ≤` lượt này, rồi gửi `tts_state` với `state: "stopped"`.
- Máy chủ đồng thời huỷ dòng chảy model và các yêu cầu TTS còn chờ của lượt đó.
- **Ngân sách thời gian nói chen ≤0,5 s:** VAD báo có tiếng khoảng 0,2 s, máy chủ gửi `tts_stop` ngay, trang dừng loa trong ≤50 ms kể từ lúc nhận. Đo bằng `t_ms` của gói AUDIO_IN có tiếng đầu tiên so với `t_ms` của `tts_state stopped`.

### 4.5 Hai mức dừng (L-10)
| | **Huỷ câu trả lời** | **Dừng phiên** |
|---|---|---|
| Cách gọi | Phím Esc, nút "Dừng câu trả lời", hoặc nói "thôi", "dừng", "dừng lại", "im đi" **trong lúc trợ lý đang nói** | Nút "Dừng phiên", hoặc nói "dừng phiên", "kết thúc phiên" |
| Message | `interrupt` | `session_stop` |
| Kết quả | Dừng lời và huỷ lượt đang chạy. Vẫn nghe, vẫn nhìn | Dừng nghe, nhìn và phát. Chặn mọi lần gọi API mới |
| Tiếp tục | Nói câu mới như bình thường | Chỉ bằng nút "Bắt đầu" hoặc phím tắt (`session_start`), vì micro đã tắt |

**`interrupt`** (trang → máy chủ): huỷ câu trả lời.
```json
{"type": "interrupt", "reason": "esc"}
```
- `reason`: `esc` hoặc `button`.
- Trang dừng loa ngay tại chỗ, không chờ máy chủ. Máy chủ huỷ lượt đang chạy (model, TTS) và trả `tts_stop` với `reason: "user_stop"`.
- Lệnh nói "thôi" hoặc "dừng" do voice và brain tự nhận ra trong máy chủ. Trang không gửi gì; nó chỉ nhận `tts_stop` như trên.

**`session_stop`**, hai chiều:
```json
{"type": "session_stop", "by": "button"}
```
- `by`: `button` hoặc `hotkey` khi trang gửi. `voice` khi người dùng nói "dừng phiên". `server` khi máy chủ tự dừng.
- Trang gửi: trước tiên tự dừng tại chỗ, **không chờ máy chủ**:
  1. dừng loa và xoá hàng đợi TTS;
  2. dừng hẳn track micro (`track.stop()`, tắt đèn micro của hệ thống);
  3. dừng chia sẻ màn hình (`track.stop()`);
  4. khoá ô chữ.
- Máy chủ nhận (hoặc tự quyết định, `by: "voice"`):
  1. huỷ lượt đang chạy, gửi `tts_stop` với `reason: "user_stop"`;
  2. bỏ VAD, xoá khung đang giữ;
  3. từ đó **bỏ** mọi AUDIO_IN, FRAME_IN, `text_in` và không gửi `frame_request`. Với `text_in`, máy chủ báo `notice` mã `session_stopped`;
  4. gửi lại `session_stop` (cùng `by`) để xác nhận, rồi `state: "stopped"`.
- Khi `by: "voice"`, trang làm đủ 4 bước như lúc tự bấm nút.
- WebSocket **vẫn giữ**: `ping`/`pong`, `profile_set` và việc xem lịch sử vẫn chạy bình thường.

**`session_start`** (trang → máy chủ): người dùng bấm "Bắt đầu" hoặc phím tắt.
```json
{"type": "session_start", "by": "button",
 "controls": {"vision": "on", "listen": "on"},
 "sharing": {"active": true, "width": 1920, "height": 1080, "surface": "window"}}
```
- Trang mở lại micro trước. Nếu người dùng chọn chia sẻ thì mở lại hộp thoại chia sẻ (cần người bấm). Xong mới gửi `session_start`, với `controls` và `sharing` đúng như lúc gửi `hello`.
- Máy chủ áp dụng `controls`, rồi gửi lại `session_start` để xác nhận, `controls`, và `state: "idle"`.
- Máy chủ không bao giờ tự gửi `session_start`.

### 4.6 Khung hình theo yêu cầu
**`frame_request`** (máy chủ → trang):
```json
{"type": "frame_request", "id": 57, "reason": "user_spoke"}
```
- Máy chủ gửi message này khi VAD báo **bắt đầu** có người nói. Khung về tới trước lúc Whisper chốt chữ, và khớp với chỗ con trỏ đang chỉ.
- **L-13:** màn hình đã đổi so với khung gửi gần nhất thì trang gửi ngay FRAME_IN với `reason = 5` và `req_id = id`. Màn hình **không đổi** thì trang **không gửi lại byte**, mà trả:
  `{"type": "frame_unchanged", "id": 57, "frame_seq": 41, "t_ms": 1792670401230}`. `frame_seq` là `seq` của FRAME_IN gần nhất trang đã gửi trên kết nối này.
- **"Màn hình đổi" (T5.76, `web/frame-diff.js`):** so ảnh xám thu nhỏ với khung đã gửi. Ảnh thu nhỏ vẽ thẳng từ video, rộng `videoWidth/12` trong khoảng [160, 320] px (1920 → 160, 2560 → 213, 3840 → 320), để con trỏ 24 px vẫn thấy ở màn độ phân giải cao; canvas 1280 để gửi chỉ vẽ khi gửi thật. Đổi khi ≥1% điểm lệch > 24/255, **hoặc** có ít nhất một ô 8×8 px (≈96 px trên màn 1920) có ≥2 điểm lệch > 12/255. Con trỏ di chuyển trên nội dung đứng yên cũng là màn hình đổi, nên `frame_request` lúc người dùng nói sẽ có khung mới khi chuột vừa di (trước T5.76: ảnh 80 px, chỉ ngưỡng 1%, nên con trỏ bị bỏ qua). Ô bật/tắt tại chỗ (dấu nháy, con trỏ khối terminal, spinner, chữ số giây: trạng thái hiện tại của ô đã có trong 20 s trước, xen giữa là trạng thái khác) không tính là đổi (`boNhapNhay`, lead 14:18), nên dấu nháy không làm gửi khung liên tục; bộ lọc này chỉ dùng cho lấy mẫu định kỳ và `frame_request` lý do `observe`. `frame_request` cho câu hỏi (`user_spoke`, bản soạn) so với khung đã gửi bằng luật ô, không lọc, nên con trỏ quay lại chỗ cũ vẫn có khung mới (thẻ C, lead 14:22). Log từng lượt ghi `frame_fresh`/`frame_age_ms` (server/app/README.md mục T5.50).
- Máy chủ chỉ chấp nhận `frame_unchanged` khi đủ 4 điều kiện: `id` khớp một `frame_request` đang chờ, đang giữ khung, `frame_seq` khớp `seq` của khung đó, và khung thuộc cùng "kỷ nguyên nhìn" (`epoch`, tăng mỗi lần khung bị xoá vì tạm dừng nhìn, dừng chia sẻ, dừng phiên hay mất kết nối). Khi đủ điều kiện, máy chủ cập nhật `last_confirmed_mono` của khung và trả khung đó cho brain. Thiếu điều kiện nào thì coi như không có khung.
- Đang tạm dừng nhìn hoặc chưa chia sẻ: trang không gửi khung, mà trả `{"type": "frame_unavailable", "id": 57, "why": "paused"}`. `why` là `paused` hoặc `not_sharing`.
- `reason`: `user_spoke` (lúc bắt đầu nói, L-03), `draft` / `final` (brain mở bản soạn nền hoặc bản chốt, L-26), `resume` (sau khi kết nối lại), `observe` (máy chủ tự quan sát, GĐ3). Trang xử lý mọi `reason` giống nhau.
- **L-26:** mỗi lần mở bản soạn (draft hoặc final), brain gọi `ctx.request_frame(reason, timeout=2.0)`. Trang trả khung mới hoặc `frame_unchanged`. `frame_unchanged` hợp lệ làm mới `last_confirmed_mono` của khung đang cache. Khung chỉ được kèm vào request khi lần xác nhận gần nhất còn trong `max_frame_age_ms = 2000`; quá hạn thì gửi không kèm ảnh, cùng câu "không có ảnh hiện tại". Đang tạm dừng nhìn thì máy chủ không xin khung và không gửi ảnh.

### 4.7 Hồ sơ việc
- **`profile_set`** (trang → máy chủ): `{"type": "profile_set", "id": "viet-tai-lieu"}`. ID hợp lệ: `code`, `nestwidget`, `viet-tai-lieu`, `chung`. ID khác thì máy chủ trả `notice bad_packet` và giữ hồ sơ cũ.
- **`profile`** (máy chủ → trang): `{"type": "profile", "id": "viet-tai-lieu", "name": "Viết tài liệu", "by": "page"}`. Máy chủ gửi message này sau khi đổi hồ sơ, dù đổi bằng nút hay bằng câu "chuyển sang chế độ code" (`by: "voice"`).

### 4.8 Chi phí (L-35: bảng tiền từng lượt; shape theo la-brain T5.15)
**`cost`** (máy chủ → trang): gửi khi tiền của một lượt có thay đổi (kể cả khi tiền TTS đến muộn), và ngay sau `welcome`.
```json
{"type": "cost", "currency": "VND", "credit_to_vnd": 3250,
 "session": 412.5, "today": 3820.0, "day_cap": 20000, "hour_rate": 3100.0, "hour_window_s": 3600,
 "unknown_vnd": 8, "includes_reservations": true, "includes_hedge": true, "includes_cancelled_drafts": true,
 "last": {"turn": 13, "llm_model": "claude-haiku-4-5", "models": ["claude-haiku-4-5", "claude-haiku-4-5"],
          "input_tokens": 2150, "output_tokens": 96, "llm_vnd": 38.2, "tts_vnd": 4.1,
          "tts_by_engine": {"openai": {"vnd": 4.1, "credit_usd": 0.0013, "estimated": true, "unknown": false, "requests": 2},
                            "piper": {"vnd": 0, "credit_usd": 0, "estimated": false, "unknown": false, "requests": 1}},
          "discarded_vnd": 3.0, "total_vnd": 42.3, "credit_usd": 0.0130, "estimated": true, "unknown": false, "completed": true,
          "llm_attempts": [{"request_id": "…", "model": "…", "source": "primary", "revision": 2, "input_tokens": 1100,
                            "output_tokens": 48, "vnd": 19.1, "cost_status": "estimated", "discarded": false,
                            "usage_basis": null}]},
 "rows": null}
```
- **`last`:** dòng tiền của **một** lượt. Trang **cập nhật đè theo `turn`** (upsert): tin sau của cùng lượt thay dòng cũ, không cộng lặp. `last` có thể là lượt cũ, kể cả **sau `assistant_done`** (TTS đến muộn, hoặc stream LLM đọc nốt ở nền theo L-36/T4.33). `last: null` thì không có dòng nào đổi.
- **`llm_model`:** model thắng của bản được promote, hoặc `null`. **`models`:** tên model **không trùng** đã thực sự được giữ tiền (mọi revision và hedge); số lần gọi xem `llm_attempts`.
- **`input_tokens` / `output_tokens`:** `null` khi còn request thiếu usage. Không giả là 0.
- **`total_vnd` = `llm_vnd` + `tts_vnd`.** **`discarded_vnd`:** chỉ tiền (LLM + TTS) của **bản soạn không được promote**. Hedge thua trong bản đã promote **không** tính vào đây; tiền đó đã nằm trong `llm_vnd`. `discarded_vnd` là **phần con** đã nằm trong `llm_vnd`/`tts_vnd`/`total_vnd`, **không cộng thêm lần hai**.
- **`tts_text_sent`:** `true` khi lượt đã mở ít nhất một request TTS của shop (hedge 1,0 s hoặc tầng sau), tức chữ câu trả lời đã gửi ra ngoài, **kể cả khi VieNeu thắng sau đó** (L-37, ui-copy mục 13). Brain đặt từ `voice.notice code=tts_text_sent` theo `turn_id`/`tts_request_id`; giữ cả trong `rows`. Chỉ là metadata, không phải bằng chứng phí shop. Trang: lần đầu thấy `true` ở `last` thì báo "Đã gửi chữ câu trả lời sang dịch vụ đọc dự phòng của shop." (không báo lại khi dựng bảng từ `rows`), ô TTS thêm "· Đã gửi chữ sang dịch vụ đọc của shop", dòng có `data-tts-text-sent`, CSV cột `da_gui_chu_giong_shop`.
- **`tts_by_engine`:** tiền TTS theo engine. Khoá `unknown` (nếu có) tạm chứa tiền **giữ chỗ** của TTS chưa có sự kiện engine; trang hiện "(chưa xác định)", không coi là 0.
- **Nguồn LLM (T5.57; quyết định la-lead 13:19/13:23/13:24, câu chữ ui-copy mục 23; chốt tên với la-brain):**
  - Luôn có, kể cả khi cờ tắt (metadata phân tiền, KHÔNG phải bằng chứng nguồn nào tạo câu trả lời):
    - `llm_attempts[].provider`: id nguồn của từng lần gọi (`"shopaikey"` là nguồn chính; `"unknown"` nếu thiếu);
    - `llm_by_provider`: `{id: {"vnd", "requests", "estimated", "unknown"}}`. Đây là phần phân rã của `llm_vnd`, gồm cả bản soạn bị bỏ và lần gọi lỗi. Không cộng thêm vào tổng.
  - Chỉ gửi khi `[brain.fallback_provider].enabled = true`; cờ tắt thì không có các khoá này:
    - `provider`: id nguồn của attempt THẮNG, tức attempt đã tạo câu trả lời của lượt; `null` khi lượt không có câu trả lời;
    - `provider_is_fallback`: `true` khi attempt thắng thuộc nguồn dự phòng, `false` khi thuộc nguồn chính, `null` khi không có câu trả lời. Lượt thử dự phòng mà thất bại thì không phải `true`;
    - `fallback_tried`: `true` khi lượt đã bắt đầu ít nhất một attempt ở nguồn dự phòng (OR qua mọi revision, kể cả attempt lỗi hoặc bản soạn bị bỏ); `false` khi chưa (kể cả bị từ chối ngân sách trước khi bắt đầu). Không phụ thuộc notice (la-brain 279e220, lead 13:34);
    - `provider`/`provider_is_fallback` lấy từ attempt được chọn của đúng bản được promote; sự kiện đến muộn không đổi nguồn thắng; thất bại sau khi đã có một phần chữ vẫn giữ nguồn của phần chữ đó (la-brain 5cfd897, CONTRACT mục 11).
  - Trang chỉ dựa vào các cờ trên, không tự suy từ id, từ model hay từ `llm_by_provider`. Thiếu khoá thì không hiện gì thêm. Chưa có trường tên nguồn được phép hiện, nên trang dùng câu chung "nguồn dự phòng" và không hiện id nguồn (ví dụ `fixture_backup`).
  - Bảng tiền: `provider_is_fallback === true` thì cột Model thêm "· Lượt này dùng nguồn dự phòng" và dòng có `tr[data-nguon-du-phong]`. CSV có cột `nguon_llm` (`provider`) và `nguon_du_phong` (`provider_is_fallback`).
- **Credit:** trang luôn tính `total_vnd / credit_to_vnd` (và tổng phiên/ngày/giờ cũng vậy), **không** dùng `credit_usd` trong event làm tỷ giá. Không có `credit_to_vnd` thì hiện "Chưa quy đổi được credit".
- **`estimated` / `unknown`:** cờ của lượt. `unknown = true` nghĩa là còn khoản chưa xác định; số đó **không** phải 0.
- **`completed`:** `true` khi lượt đã `assistant_done` hoặc lệnh điều khiển đã xong. **Không** bảo đảm tiền đã đối soát: TTS hoặc drain LLM đến muộn vẫn upsert lượt đó, có thể kèm `unknown`. `false` khi lượt chưa có kết quả cuối (vd bản soạn bị bỏ trước final: vẫn có tiền, vẫn cộng phiên).
- **`rows`:** chỉ có ở tin `cost` gửi sau `welcome` khi `resumed: true`. Đó là toàn bộ các dòng máy chủ đang giữ trong RAM (mỗi dòng cùng dạng `last`), để trang dựng lại bảng. Các tin khác đặt `rows: null`.
- **`hour_rate`:** tiền của **toàn ledger** trong cửa sổ trượt `hour_window_s` (3600 s), không riêng phiên này, gồm cả giữ chỗ và khoản unknown; không ngoại suy. Không đủ dữ liệu thì `null`.
- **`unknown_vnd`:** phần của `today` còn giữ chỗ/chưa xác định (ngày ledger Asia/Bangkok). `includes_reservations` / `includes_hedge` / `includes_cancelled_drafts`: tổng đã gồm giữ chỗ, hedge và bản soạn bị huỷ. Trang chưa hiện riêng các trường này; CSV/bảng dùng cờ `unknown` của từng dòng.
- `session`, `today`: tổng của máy chủ. Trang **không** tự cộng các dòng ra tổng. `session` **không** về 0 khi qua nửa đêm; `today` theo ngày. `day_cap`: trần tiền ngày (C3).
- Nguồn chi tiết (JSON và ngữ nghĩa phía brain): `docs/contracts/brain.md` mục 9 (T5.15).
- Khi chạm 80% và 100% trần, máy chủ gửi thêm `notice`. Theo L-34, chạm trần **không** dừng phiên.

**Bảng tiền trên trang** (ui-copy mục 10):
- Tên bảng "Chi phí từng lượt", mới nhất ở trên, mỗi lượt đúng một dòng.
- Có `assistant_done` mà chưa có `last` của lượt đó thì dòng hiện **"Đang cập nhật"**; không điền 0, không dùng tiền lượt trước.
- Nút "Tải CSV" tạo file trong máy, không gửi đi đâu. CSV không chứa câu hỏi, câu trả lời, ảnh hay token xác thực.
- CSV (T4.48): mỗi dòng có `session_id` (của máy chủ) và `turn`, nên gộp CSV nhiều phiên không trùng định danh. Cột `credit_to_vnd` là hệ số đã dùng cho chính dòng đó, lấy lúc nhận tin `cost` gần nhất của lượt; trang không áp hệ số mới cho dòng cũ. Số trong file là số gốc. Dòng cuối file bắt đầu bằng `#` là chú thích: "Mỗi ô trên trang làm tròn riêng; tổng tính từ số chưa làm tròn." Trang cũng hiện chú thích này dưới bảng.

### 4.9 Lịch sử khi kết nối lại
**`history`** (máy chủ → trang): gửi sau `welcome` khi `resumed: true`.
```json
{"type": "history", "items": [
  {"turn": 12, "role": "user", "text": "…"},
  {"turn": 12, "role": "assistant", "text": "…", "interrupted": false}]}
```
Gồm tối đa 20 lượt gần nhất. Trang vẽ lại khung chữ từ danh sách này. Cùng lúc, tin `cost` sau `welcome` mang `rows` (mục 4.8) để trang dựng lại bảng tiền; dòng tiền có thể còn lượt cũ hơn 20 lượt của `history`.
T5.83: tầng /ws thêm vào mỗi mục khoá `acceptance` (nhãn thẻ G2 đã chụp của lượt, 6 khoá, hoặc `null`; mục 4.20).

### 4.10 Thông báo và lỗi
**`notice`** (máy chủ → trang):
```json
{"type": "notice", "level": "warn", "code": "budget_80", "message": "Đã tới mức cảnh báo chi phí. Phiên vẫn bật."}
```
| `code` | `level` | Khi nào |
|---|---|---|
| `budget_80` | warn | Tiền ngày đạt 80% |
| `budget_100` | error | Chạm trần. Brain thật không gửi `state budget_paused` (chỉ bản giả gửi). Câu báo 0đ vẫn đọc bằng giọng trong máy (L-47) |
| `llm_provider_fallback` | warn | T5.57 (brain gửi, chỉ khi bật `[brain.fallback_provider]`): nguồn LLM chính lỗi, lượt đã BẮT ĐẦU thử nguồn dự phòng. Có thêm `turn` (int) và `provider` (id nguồn đang thử; trang không hiện id này). Mỗi phiên tối đa một lần mỗi `notice_interval_s` (≥60 s). Dấu theo lượt không dựa vào notice này mà dựa vào `assistant_done`/`cost.last` (mục 4.6, 4.8). Câu chữ ui-copy 23 |
| `provider_error` | error | Gọi model hoặc TTS lỗi hẳn ở lượt này |
| `stt_dropped` | info | Bỏ một lượt vì Whisper không tin cậy |
| `tts_fallback` | warn | TTS chuyển sang Gemini (L-12). Tầng /ws tạo từ `voice.notice provider_fallback`. `provider_fallback` chỉ là tên sự kiện nội bộ của voice, không bao giờ gửi lên trang |
| `tts_fallback_local` | warn | TTS chuyển sang Piper trong máy (`voice.notice` có `engine: "piper"`) |
| `tts_failed` | warn | Không phát được giọng đọc (`voice.error stage=tts`) |
| `budget_insufficient` | error | Ngân sách còn lại không đủ cho lần gọi tiếp theo |
| `budget_unknown` | error | Chưa xác nhận được ngân sách còn lại của cả team |
| `slow` | info | Câu trả lời đang chậm (vd watchdog L-25) |
| `turn_cancelled` | info | Đã hủy lượt (vd L-25 quá 12 s chưa có tiếng) |
| `voice_command` | info | T5.1: brain xác nhận một lệnh nói bằng chữ (vd đã đổi hồ sơ); trang hiện `message` của brain. Voice gọi `finish_control(turn)`, không đọc thành tiếng |
| `no_current_frame` | info | L-26: không có khung được xác nhận trong 2 s, request gửi không kèm ảnh (brain gửi) |
| `thinking_deep` | info | L-11 lượt nặng (brain gửi). Theo L-36/T4.33 model nặng tạm là Haiku; trang hiện `message` của brain ("Đang dùng model nhanh cho câu hỏi này."), không tự ghi "Đang nghĩ kỹ…" |
| `llm_drain_incomplete` | warn | T4.33/L-36: stream LLM đang đọc nốt ở nền để tính đủ tiền bị ép đóng. Trang: "Một yêu cầu đã đóng trước khi có đủ số tiền. Có thể đã bị tính phí; tạm giữ mức trần." |
| `tts_local_recovering` / `tts_local_ready` | warn / info | L-37: worker VieNeu chết và đang dậy lại / đã dậy lại (bridge chuyển như notice STT; `restarts`, `engine: "vieneu_local"`, không có lượt). Lần sẵn sàng đầu lúc khởi động không báo. Câu chữ ui-copy mục 13 |
| `stt_recovering` / `stt_recovered` / `stt_unavailable` | warn / info / error | Voice (voice.md mục 13) đang khôi phục / đã khôi phục / chưa khôi phục được nhận giọng nói. Câu chữ ui-copy mục 12 |

Trang có sẵn bảng câu chữ theo `code` (ui-copy mục 4–5). `message` của máy chủ chỉ dùng khi trang không biết `code` đó.

T5.44, trần tiền ngày:
- Brain gửi `budget_80`/`budget_100` ngay sau mỗi tin `cost` (`session._send_cost`). Ngưỡng giống `today`/`day_cap` của tin đó: từ 80% và từ 100%.
- Trang hiện cảnh báo cố định ở thanh trạng thái (`#den-tran-tien`, câu ui-copy mục 16). Mức là mức cao nhất trong ba nguồn: tin `cost` mới nhất, notice đến sau tin đó, và `state budget_paused`.
- Tin `cost` mới có `today` dưới 80% trần thì cảnh báo ẩn, ví dụ khi sang ngày mới.
- Bản giả (`--fake`) giả lập bằng câu gõ: `giả lập gần trần` (16.000đ), `giả lập hết tiền` (20.000đ), `giả lập đặt lại tiền` (0đ). Khi đã chạm trần, câu hỏi mới nhận câu báo 0đ có tiếng thay cho câu trả lời.
| `bad_packet` | warn | Nhận gói binary hoặc JSON sai định dạng |
| `too_large` | warn | Message vượt giới hạn ở mục 7, đã bị bỏ |
| `server_error` | error | Máy chủ lỗi khi xử lý một message. Kết nối vẫn giữ |
| `session_stopped` | warn | Nhận `text_in` khi phiên đã dừng. Bấm "Bắt đầu" để tiếp tục |

Mỗi `code` được gửi tối đa một lần mỗi 5 s cho một kết nối, để gói sai liên tục không làm ngập trang.

`message` là câu tiếng Việt để hiện thẳng lên trang. Câu chữ cuối cùng do la-po chốt ở `docs/spec/ui-copy.md`.

### 4.11 Tình trạng hệ thống và lượt (T4.8)
**`health`** (máy chủ → trang), gửi lúc `welcome` và mỗi khi tình trạng voice đổi:
```json
{"type": "health", "ready": true, "status": "degraded", "problems": ["VRAM còn 300 MiB < 500 MiB"]}
```
`status`: `cold` | `loading` | `ready` | `degraded` (chạy được, có hạn chế) | `error`. Lấy từ `server/voice/health.py`.

**`turn_info`** (máy chủ → trang, **brain gửi**), cập nhật từng phần cho một lượt; trường nào không gửi thì giữ nguyên:
```json
{"type": "turn_info", "turn": 13, "think_hard": true}
{"type": "turn_info", "turn": 13, "draft": "drafting"}
{"type": "turn_info", "turn": 13, "answered_by": "hedge"}
```
| Trường | Trang hiện (ui-copy mục 3) |
|---|---|
| `think_hard: true` (lượt chọn Sonnet, L-11) | "Đang nghĩ kỹ…" thay cho "Đang chuẩn bị câu trả lời…" |
| `answered_by: "hedge"` khi `think_hard` | "Lượt này dùng model nhanh dự phòng." |
| `draft: "drafting"` (có bản soạn nền, chưa chốt lượt) | "Đang chuẩn bị câu trả lời, chưa phát. Bạn vẫn có thể nói tiếp." |
| `draft: "limit"` (chạm giới hạn L-22) | "Vẫn đang nghe. Câu trả lời sẽ được chuẩn bị khi bạn gửi." |
| `draft: "none"` | Bỏ dòng trạng thái soạn nền |

**HTTP** (cùng máy chủ, chỉ 127.0.0.1):
- `GET /ready`: trả 200 khi voice đã nạp và làm nóng xong (kể cả `degraded`), 503 khi chưa. Thân là `{ready, status, problems}`. `bin/live-assistant` chờ ở đây trước khi mở Firefox.
- `GET /health`: trả 200, thân là toàn bộ `health()` của voice (GPU, model, thời gian làm nóng).
- Mọi phản hồi HTTP đều có `Content-Security-Policy: default-src 'none'; script-src 'self'; worker-src 'self'; style-src 'self'; img-src 'self' blob:; media-src 'self' blob: mediastream:; connect-src 'self' ws://127.0.0.1:{port}; …; frame-ancestors 'none'`. Trang không tải gì từ bên ngoài.

### 4.12 Tai nghe và nói chen (T5.2, GĐ3)
**`audio_device`** (trang → máy chủ), gửi khi người dùng bật/tắt ô "Tôi đang dùng tai nghe":
```json
{"type": "audio_device", "headphones": true, "by": "page"}
```
**`audio_device`** (máy chủ → trang), xác nhận:
```json
{"type": "audio_device", "headphones": true, "half_duplex": false, "barge_in": true}
```
- Luật: `half_duplex = cấu_hình[voice].half_duplex AND NOT headphones`. Dùng loa thì half-duplex như L-09; dùng tai nghe thì full-duplex. Cấu hình đo đặt `half_duplex = false` thì phiên luôn full-duplex.
- Máy chủ gọi `voice.set_half_duplex(half_duplex)` (bridge có sẵn). `headphones` không phải kiểu boolean thì máy chủ bỏ qua, giữ nguyên chế độ và trả trạng thái hiện tại.
- Trang đổi `features.barge_in` theo trường `barge_in` trong message xác nhận.

**Dừng loa khi nhận `tts_stop` (T5.2):** trang gọi `stop()` mọi `AudioBufferSourceNode` của lượt `≤ turn`, xoá hàng đợi, và gửi `tts_state stopped` **ngay trong cùng lần xử lý message**:
- câu đang kêu: `played_ms` là thời lượng đã kêu;
- lượt chưa có câu nào kịp kêu: một `tts_state stopped` cho câu đầu còn chờ, `played_ms: 0`, để voice không phải đợi.

Smoke Firefox đo khoảng từ lúc nhận `tts_stop` đến lúc gửi xong `tts_state stopped`: **< 1 ms** (dưới độ phân giải `performance.now()`), mục tiêu ≤50 ms. Tiếng thật tắt sau đó thêm một khối render cộng `outputLatency`.

**Đo nói chen GĐ3 (T5.48; tên trường chốt với la-voice T5.42 và la-qa T5.41):**
- Chỉ bật khi trang mở bằng `?do_noi_chen=1`. Không đo thì trang giữ y như trên, không gửi thêm gì.
- Khi đo, `tts_state stopped` vẫn gửi ngay như trên. Sau đó trang gửi thêm **`tts_stop_timing`** (trang → máy chủ), một lần cho mỗi `tts_stop`:
```json
{"type": "tts_stop_timing", "turn": 13, "seg": 1, "reason": "barge_in", "server_t_ms": 1792670409380,
 "playing_nodes_at_stop": 1, "rx_t_ms": 1792670409131.2, "rx_perf_ms": 81234.5,
 "stopped_sent_perf_ms": 81234.6, "stopped_sent_t_ms": 1792670409131.3,
 "silent_t_ms": 1792670409142.0, "silent_perf_ms": 81245.3, "silent_method": "onended",
 "ac_stop_s": 61.92, "output_latency_ms": 25.0, "base_latency_ms": 10.0, "audible_silent_t_ms": 1792670409167.0}
```

| Trường | Ý nghĩa |
|---|---|
| `seg` | Câu đang kêu lúc nhận `tts_stop` (nhỏ nhất nếu nhiều câu); `null` nếu không câu nào đang kêu |
| `server_t_ms` | `t_ms` của tin `tts_stop`, chép lại nguyên |
| `playing_nodes_at_stop` | Số `AudioBufferSourceNode` đang kêu lúc dừng; 0 = chỉ xoá hàng đợi |
| `rx_*` | Lúc trang nhận `tts_stop` |
| `stopped_sent_*` | Lúc trang gửi xong `tts_state stopped` |
| `silent_*` | Lúc `onended` của node cuối bị dừng, tức đồ thị audio đã ngừng. Đây là mốc callback, **không** phải âm thanh đo ở loa |
| `silent_method` | `onended`; `not_playing` (không node nào đang kêu, mốc im = lúc nhận; QA không đưa vào mẫu nói chen đang phát); `timeout` (500 ms chưa thấy `onended`, mọi `silent_*`/`audible_*` = `null`) |
| `ac_stop_s` | `AudioContext.currentTime` lúc gọi `stop()` |
| `audible_silent_t_ms` | **Ước tính** lúc loa im = `silent_t_ms + output_latency_ms`. Trình duyệt không có `outputLatency` thì `null`, không coi là 0 |

- Đồng hồ: `*_t_ms` là epoch ms của trang. `*_perf_ms` là `performance.now()` của trang, máy chủ **không** cộng offset cho nhóm này.
- Máy chủ quy `rx_t_ms`, `stopped_sent_t_ms`, `silent_t_ms`, `audible_silent_t_ms` về đồng hồ máy chủ bằng offset ping/pong, như `tts_state`. Sau đó máy chủ làm ba việc:
  - ghi mốc lượt `client_stop_rx_ms`, `client_silent_ms`, `client_audible_silent_ms` (lấy cái đầu tiên của lượt);
  - log một dòng `tts_stop_timing {...}` ở logger `la.app`, kèm `session_id`, các trường `*_perf_ms`, `clock_offset_ms` và `clock_rtt_ms` để QA ghép;
  - chuyển cho voice qua `voice.on_client` tin `{"type": "tts_stop_timing", "turn", "seg", "reason", "rx_ms", "stopped_sent_ms", "silent_ms", "audible_silent_ms", "silent_method", "output_latency_ms", "playing_nodes_at_stop", "clock_offset_ms", "clock_rtt_ms"}`, trong đó `*_ms` đã là giờ máy chủ.
- Tin sai định dạng (`turn` không phải số nguyên, `silent_method` lạ) thì máy chủ báo `notice bad_packet`. Số không hữu hạn thì máy chủ thay bằng `null`.
- QA tính: `page_ms = silent_perf_ms − rx_perf_ms` (giữ cả chặng ACK `stopped_sent_perf_ms − rx_perf_ms`); tổng ước tính = `audible_silent_ms − onset`.

### 4.13 Phím tắt (T5.4)
- `controls.by` có thêm giá trị `shortcut`: lệnh đến từ phím tắt GNOME qua `bin/la-ctl`. Trang làm theo như với `voice`/`server`.
- **`rechoose_request`** (máy chủ → trang): `{"type": "rechoose_request", "by": "shortcut"}`. Trang hiện lời nhắc bấm "Chọn lại cửa sổ" (hoặc "Chia sẻ cửa sổ" nếu chưa chia sẻ) và làm nổi nút đó. Trang không tự mở hộp thoại, vì `getDisplayMedia` cần thao tác của người dùng.
- **HTTP `POST /control`** (chỉ cho chương trình trong máy, không cho trình duyệt):
  - Body: `{"target": "listen"|"vision", "action": "toggle"|"pause"|"resume"}` hoặc `{"target": "rechoose"}`, tối đa 1 KB.
  - Header `X-LA-Control-Token`: token trong `~/.config/live-assistant/control-token` (file 600, thư mục 700, máy chủ tạo lần đầu chạy). So bằng `hmac.compare_digest`.
  - Từ chối: có `Origin` hoặc `Sec-Fetch-Site` → 403; `Host` khác `127.0.0.1:{port}` → 403; thiếu token → 401; sai token → 403; chưa cấu hình token → 503; lệnh sai → 400; chưa có trang đang mở, phiên đã dừng, hoặc `vision` khi chưa chia sẻ → 409.
  - Trả về: 200 `{"ok": true, "controls": {...}}`. Không trả, không log token.

### 4.14 Tự quan sát (T5.6, đã chốt với la-brain; mặc định tắt)
Căn cứ `docs/spec/observe-mode.md`. **Không đổi frame binary.** Mọi số liệu đi bằng JSON gắn với `req_id`/`frame_seq`. Trang đo và báo; **máy chủ (brain) quyết định** có xin khung `observe` hay không (người dùng rảnh, nghỉ 60/180 s, trần, tiền). Cờ bật là `[brain.policy].observe = false`; mọi ngưỡng nằm ở `[brain.observe]`.

**Bộ ba nhận diện ca:** `(source_epoch, baseline_id, revision)`, đều là số nguyên do trang đếm.
- `source_epoch` tăng khi: bắt đầu chia sẻ, chọn lại cửa sổ, đổi kích thước nguồn, tiếp tục nhìn, `session_start`, kết nối lại.
- `baseline_id` tăng mỗi lần lập mốc mới: các lúc trên, khi `enabled` chuyển sang `true`, và khi `observe_reset` hợp lệ.
- `revision` về 0 khi lập mốc mới, và tăng mỗi lần trang gửi `observe_invalidate`.
- Brain chỉ giữ việc của **đúng** bộ ba hiện tại; bộ ba khác là cũ.

**Bật/tắt (hai tầng).**
- `available` là cổng chính: `[brain.policy].observe`, mặc định `false`.
- `enabled` là lựa chọn của người dùng trong phiên. Mỗi phiên mới và mỗi lần kết nối lại đều bắt đầu với `enabled = false`.
- Đổi hồ sơ thì brain tắt `enabled`.
- Tạm dừng nhìn hoặc tạm dừng nghe thì **giữ** `enabled`, nhưng trang lập mốc mới và không tính hay gửi gì cho tới khi đủ điều kiện lại: phiên chạy, đang nghe, đang nhìn, có nguồn hợp lệ, trang đang hiện.

**`observe_set`** (trang → máy chủ), từ nút riêng "Tự quan sát: Tắt/Bật" (chỉ hiện khi `available`):
```json
{"type": "observe_set", "enabled": true, "by": "page"}
```
Tầng /ws chuyển nguyên cho `brain.on_client`. Brain quyết định (`available = false` thì giữ tắt) rồi luôn trả `observe_config`. Trang **không** tự bật khi chưa nhận `observe_config` có `enabled: true`.

**Cấu hình.** `welcome.observe` lấy từ `brain.welcome_info()["observe"]` (gồm `available`, `enabled`, ngưỡng); không có thì coi như không có tính năng. Khi đổi, brain gọi `await ctx.set_observe(**config)`, tầng /ws gửi nguyên các khoá:
```json
{"type": "observe_config", "available": true, "enabled": false, "paused_reason": null, "retry_at_ms": null,
 "change_bp_min": 800, "small_total_bp_min": 100, "tile_bp_min": 2500, "grid": 4,
 "stable_ms_min": 2000, "stable_delta_bp": 100, "stable_samples": 2, "candidate_min_gap_ms": 2000}
```
- "Ổn định" nghĩa là `stable_samples` lần lấy mẫu liền nhau đều đổi < `stable_delta_bp` so với mẫu trước, **và** `stable_ms ≥ stable_ms_min`. Trang dùng `stable_delta_bp` cả cho nhánh `observe_invalidate changed`.
- `enabled: false`: trang không tính và không gửi gì của mục này. Trang không tự đặt ngưỡng.
- `paused_reason`: brain đặt; trang chỉ hiển thị.
  - `null`: không bị chặn, hoặc chưa biết.
  - `"budget"`: hết quỹ tiền quan sát trong 60 phút trượt.
  - `"rate_limit"`: chạm trần số lần trong 60 phút trượt (12 lần xem / 6 lần nói / 24 lần xin khung).
- `retry_at_ms`: số hoặc `null`. Mốc **giờ máy chủ** (ms Unix) mà một suất được mở lại, tính từ lúc các lượt cũ hết hạn trong cửa sổ trượt, không hẹn cứng 60 phút. Không biết thì `null`. Trang quy về giờ trang bằng offset ping (mục 4.2) trước khi hiển thị.

**Chữ trạng thái** (observe-mode.md mục 6; chỉ hiện chữ, không đọc thành tiếng, không thay đèn nhìn/nghe):
| Điều kiện ở trang | Chữ |
|---|---|
| `enabled = false` | "Tự quan sát đang tắt." |
| `enabled` và đủ điều kiện | "Đã bật tự quan sát cho cửa sổ đang chia sẻ." |
| `enabled` mà đang tạm dừng nghe | "Tự quan sát tạm ngừng vì bạn đã tạm dừng nghe." |
| `paused_reason = "budget"` | "Đã hết ngân sách tự quan sát trong giờ này." |
| `paused_reason = "rate_limit"` | "Tự quan sát đã chạm giới hạn số lần trong 60 phút gần nhất. Đã tạm ngừng nhắc tự động." (có `retry_at_ms` thì thêm giờ mở lại) |
| `paused_reason` lạ | "Tự quan sát đang tạm ngừng." |

Thứ tự ưu tiên đầy đủ và các câu khác (đang cập nhật, chưa chia sẻ, tạm dừng nhìn, trang ẩn, đang trò chuyện): ui-copy mục 8.

**Mốc chuẩn (baseline) do trang giữ.** Mốc là ảnh xám thu nhỏ (80 px, như mục 3.3) ở trạng thái **ổn định**, không phải khung gửi gần nhất của hội thoại. Lập mốc mới **không** gửi gì và **không** gọi model.

**`observe_candidate`** (trang → máy chủ): màn hình đã đổi đủ so với mốc **và** đã ổn định.
```json
{"type": "observe_candidate", "source_epoch": 3, "baseline_id": 5, "revision": 1,
 "change_bp": 1240, "tile_max_bp": 3100, "tiles_changed": 3, "stable_ms": 2150,
 "visual_idle_ms": 2150, "visible": true, "frame_seq": 41, "t_ms": 1792670401230}
```
- Gửi khi `visible`, `stable_ms ≥ stable_ms_min`, **và** (`change_bp ≥ change_bp_min` hoặc (`change_bp ≥ small_total_bp_min` và `tile_max_bp ≥ tile_bp_min`)).
- `change_bp`: phần vạn điểm ảnh thu nhỏ đổi **so với mốc** (ngưỡng điểm ảnh 24/255 như mục 3.3). Đây **không** phải `diff_bp` của FRAME_IN.
- `tile_max_bp`: mức đổi lớn nhất trong lưới `grid × grid` ô so với mốc. `tiles_changed`: số ô có mức đổi ≥ `tile_bp_min`.
- `stable_ms`: thời gian đơn điệu (performance.now) từ lần lấy mẫu gần nhất mà khung đổi ≥ `stable_delta_bp` so với mẫu trước.
- `visual_idle_ms`: thời gian đơn điệu từ lần lấy mẫu gần nhất mà **ảnh nguồn đổi bất kỳ** (≥1 điểm ảnh thu nhỏ lệch >24/255, kể cả con trỏ hay dấu nháy). Không đo được thì `null`; brain bỏ nhánh "kẹt" khi `null`.
- Trang **không** gửi `interaction_age_ms`: thao tác trên trang Live Assistant không chứng minh được thao tác trong nguồn.
- `frame_seq`: `seq` của FRAME_IN gần nhất trang đã gửi trên kết nối này (`null` nếu chưa gửi).
- Mỗi bộ ba gửi `observe_candidate` **tối đa một** lần. Hai lần gửi cách nhau ≥ `candidate_min_gap_ms`.
- Tầng /ws quy `t_ms` về giờ máy chủ rồi chuyển nguyên cho `brain.on_client`.

**`observe_invalidate`** (trang → máy chủ), gửi **ngay**, không chờ ổn định, khi đang có ca mở (đã gửi candidate cho bộ ba hiện tại mà chưa nhận reset, hoặc đang có `frame_request` `observe` chờ trả lời) và xảy ra một trong:
- `reason: "changed"`: nội dung đổi **vượt cổng** (T5.86: `change_bp ≥ change_bp_min`, hoặc `change_bp ≥ small_total_bp_min` và `tile_max_bp ≥ tile_bp_min`). Đo trên lưới `grid` so với **neo** (xem T5.86 bên dưới); chưa có neo thì so với mẫu lúc gửi candidate. Khung chỉ đổi con trỏ ở dưới cổng nên không huỷ ca. Trang tăng `revision` và giữ mốc cũ. Khi ổn định lại và vẫn đủ ngưỡng thì gửi candidate với **cùng** `revision` mới này.
- `reason: "hidden"`: trang chuyển sang ẩn. Trang tăng `revision`.
- `reason: "source"`: đổi nguồn hoặc các lý do làm tăng `source_epoch`. Trang lập mốc mới.
```json
{"type": "observe_invalidate", "source_epoch": 3, "baseline_id": 5, "revision": 2, "reason": "changed", "t_ms": 1792670402100}
```
Bộ ba trong message là bộ ba **mới** (sau khi tăng). Brain huỷ ngay mọi LLM/TTS/`frame_request` của bộ ba khác.

**Xin khung:** `await ctx.request_frame("observe", timeout=2.0, source_epoch=…, baseline_id=…, revision=…)`. Tầng /ws gửi `frame_request {"id", "reason": "observe", "source_epoch", "baseline_id", "revision"}`. Trang trả:
1. **Màn hình đã đổi** so với khung gửi gần nhất: gửi `frame_meta` **ngay trước** FRAME_IN (`reason = 5`, `req_id = id`):
   ```json
   {"type": "frame_meta", "req_id": 57, "frame_seq": 42, "source_epoch": 3, "baseline_id": 5, "revision": 1,
    "change_bp": 1260, "tile_max_bp": 3100, "stable_ms": 2900, "visual_idle_ms": 2900, "visible": true}
   ```
2. **Không đổi:** `frame_unchanged` mang thẳng các trường trên, `frame_seq` là khung cache.
- Số đo lấy tại **thời điểm trả lời**, vẫn so với cùng mốc. Trang trả metadata cho mọi `frame_request`; riêng `reason: "observe"` thì bắt buộc.

**`Frame.observe`** (dict hoặc `None`) do tầng /ws gắn, **chỉ khi khớp hết**:
- `frame_meta.req_id` bằng `id` đang chờ, và `frame_meta.frame_seq` bằng `seq` của FRAME_IN đến ngay sau;
- với `frame_unchanged`: `frame_seq` bằng khung cache (luật L-26);
- `source_epoch`/`baseline_id`/`revision` của metadata bằng giá trị trong request, nếu request có ghi.

Không khớp thì `Frame.observe = None`. `frame_unchanged` không mang metadata thì cũng `Frame.observe = None`: **không** dùng lại metadata cũ của khung cache. Brain dùng `Frame.observe` để kiểm đúng ca; lệch thì huỷ.

**T5.86: neo và ba trường candidate** (brain.md mục 8, phần "T5.86 — so với đúng ảnh đã gửi model"). `frame_meta` và `frame_unchanged` mang thêm (không đổi binary):
```json
{"candidate_ref": {"seq": 7, "source_epoch": 1, "baseline_id": 2, "revision": 3},
 "candidate_change_bp": 1, "candidate_tile_max_bp": 100}
```
- **Neo** = khung trả lời `frame_request` `observe` **đầu tiên** có bộ ba khớp bộ ba hiện tại của trang, tức ảnh thực sự đưa vào LLM. `observe_candidate.frame_seq` chỉ là gợi ý, không phải neo. Request lệch bộ ba không lập neo.
  - Trả bằng FRAME_IN mới: neo vào `seq` đó. Mẫu xám của neo là mẫu của chính lần lấy mẫu sinh ra JPEG: vẽ thẳng từ video (T5.76) ngay trước khi vẽ canvas JPEG, cùng một task, không có await xen giữa. Mẫu **không** vẽ lại từ canvas JPEG, nên nếu trình duyệt đổi khung video giữa hai lần vẽ (con trỏ đang chạy) thì có sai số nhỏ về `change_bp` so với ảnh LLM nhận (review la-voice T5.86, thấp a). Lần lập neo trả `0`/`0`. Khung không gửi được thì không làm neo.
  - Trả bằng `frame_unchanged`: neo vào `seq` khung cache với mẫu xám đã lưu khi gửi thành công khung đó, không lấy mẫu hiện tại.
- Neo giữ qua recheck/`user_spoke`/khung tự gửi của cùng bộ ba. Hai số bp so mẫu hiện tại lúc trả với mẫu neo, trên lưới `grid`, không dùng `FRAME_IN.diff_bp`, không cộng dồn.
- Đổi độ phân giải mẫu thu nhỏ (rộng = videoWidth/12, kẹp 160–320 px, T5.76; ví dụ cửa sổ chia sẻ đổi cỡ) thì mẫu hiện tại khác kích thước mẫu neo: hai số bp là `10000`/`10000`, vượt cổng, trang gửi `observe_invalidate` `changed` và ca bị huỷ. Tức là đổi độ phân giải thì mất neo (review la-voice T5.86, thấp b).
- Chưa có neo, hoặc neo thuộc bộ ba khác: cả ba trường `null`.
- Reset hợp lệ, invalidate, đổi nguồn/bộ ba, tạm dừng nhìn hoặc tắt observe thì xoá neo.
- Kiểu: `candidate_ref` đúng bốn khoá `seq`, `source_epoch`, `baseline_id`, `revision`, số nguyên không âm, không nhận bool; hai bp là số nguyên 0..10000, không nhận bool. Tầng /ws gặp sai dạng thì đặt **cả ba** thành `None`, giữ các metadata còn lại. Tầng /ws không so ref với seq/bộ ba; brain làm việc đó.

**Khung tự gửi khi có neo:** trang gửi `frame_meta {"req_id": 0, "frame_seq": …, …}` (cùng các trường như trên) ngay trước FRAME_IN `req_id = 0`. Tầng /ws giữ **một** chỗ chờ, gắn vào FRAME_IN `req_id = 0` kế tiếp nếu `seq` khớp. **Bất kỳ** FRAME_IN nào cũng xoá chỗ chờ; đổi kết nối, gắn/tách trang hoặc dừng phiên cũng xoá. Không có meta đúng thì `Frame.observe = None`.

**`observe_reset`** (máy chủ → trang) sau khi brain xét xong một ca (đã nói, chọn im, lỗi hay huỷ):
```json
{"type": "observe_reset", "source_epoch": 3, "baseline_id": 5, "revision": 1, "reason": "handled"}
```
Trang lập mốc mới từ trạng thái ổn định hiện tại **chỉ khi cả ba** khớp bộ ba hiện tại. Lệch thì bỏ qua, để không xoá ca mới hơn.

**`ctx`** cho brain:
- `await ctx.set_observe(**config)` (`enabled`, `available`, `paused_reason` và các ngưỡng) → gửi `observe_config`. Gọi sau mỗi `observe_set`, khi đổi hồ sơ, khi hết hoặc có lại quỹ. Kiểu cũ `set_observe(enabled, thresholds)` vẫn nhận.
- `await ctx.request_frame("observe", timeout=2.0, source_epoch=…, baseline_id=…, revision=…)` → `Frame` có `.observe`, hoặc `None`.
- `await ctx.observe_reset(baseline_id, reason, *, source_epoch, revision)`.
- Brain nhận `observe_set`, `observe_candidate` và `observe_invalidate` qua `on_client`.

### 4.15 Ghi nhớ qua các buổi (T5.11/T5.12, v2 đã chốt với la-brain theo brain.md mục 10; mặc định tắt)
Căn cứ `docs/spec/memory.md`. Thay nháp `a2f40b7`.
- **Brain giữ kho ghi chú** (T5.11). Trang chỉ gửi yêu cầu và hiển thị.
- **Quản lý (list/get/set_enabled/draft_new/save/delete) chạy cục bộ, không gọi API**, và vẫn dùng được sau Dừng phiên. Chỉ `summarize` gọi model; `summarize` chỉ chạy khi phiên đang hoạt động, cho hồ sơ hội thoại hiện tại.
- Không có đường dẫn hay ID do trang tự đặt: ID ghi chú, `draft_id`, `epoch`, `revision`, `confirm_token` đều do brain tạo. Kho không mở qua URL.
- **Nội dung ghi chú là dữ liệu không đáng tin:** trang chỉ hiển thị bằng văn bản thuần (`textContent`), không bao giờ dùng HTML.

**Một cổng hai chiều.**
- Trang → máy chủ: `{"type": "memory_request", "request_id", "op", "profile_id"?, ...}`.
  - Tầng /ws **chỉ kiểm phong bì**: `request_id` là chuỗi 1–64 ký tự `[A-Za-z0-9_-]` do trang sinh; `op` thuộc danh sách dưới; `profile_id` (nếu có) là một trong 4 ID L-08; message ≤64 KB.
  - Phong bì hợp lệ thì tầng /ws `await brain.on_client(msg)` nguyên văn, kể cả khi phiên đã dừng.
- Máy chủ → trang: `{"type": "memory_result", "request_id", "op", "ok", "code"?, "message"?, "profile_id"?, ...}`.
  - Gửi lại cùng `request_id` thì brain trả kết quả cũ, không làm hai lần.
  - Việc do máy chủ khởi xướng (VC-14 bằng giọng nói, trạng thái đổi) dùng `memory_result` với `"request_id": null`.
- Phong bì sai: có `request_id` hợp lệ thì tầng /ws trả `memory_result {ok: false, code: "invalid"}`, không thì `notice bad_packet`.

**Chi tiết op, trường và mã lỗi: theo `docs/contracts/brain.md` mục 9 (la-brain).** Tóm tắt phần trang dùng:
- **Trạng thái:** `welcome.memory` và message đẩy `memory_state`: `{available, profiles: {id: {enabled, epoch, count}}}`. Cổng chính `[brain.policy].memory = false`; bật riêng từng hồ sơ. `available = false` thì trang ẩn mục "Ghi nhớ".
- **Nội dung:** `{title, goal, done: [{text, source}], pending: [str], next_step, uncertain: [str]}`. `source` ∈ `user_reported` | `assistant_said` | `user_confirmed`. `title` ≤8 từ/80 ký tự; `done` ≤3; `pending` ≤2; `next_step` ≤160; `uncertain` ≤2; tổng ≤1.500 ký tự.
- **`scope`** (chỉ đọc): `{kind: available_session | tail_only | manual, start_ms, end_ms, message_count, interrupted_count, missing_ack_count}`.
- **`draft`:** `{draft_id, summary_id, profile_id, content, scope, expected_epoch, expected_revision, can_save}`. Khi lưu, trang dùng đúng `expected_*` lấy từ draft, không tự thay bằng `epoch` mới.
- **`note`** đầy đủ có `revision`, `created_at`/`updated_at`/`expires_at` tính bằng **giây** Unix (trang hiển thị giờ địa phương). `list.notes` chỉ có `id, revision, title, scope, updated_at, expires_at`.

| `op` | Trang gửi | `memory_result` khi `ok` |
|---|---|---|
| `list` | — | `state {enabled, epoch}`, `notes`, `warnings` |
| `get` | `summary_id` | `note`, `draft`. Nút "Xem" gửi `discard` cho draft ngay sau khi hiện; "Sửa" mới giữ draft |
| `set_enabled` | `enabled, expected_epoch` | `state` |
| `draft_new` | `content` | `draft` (ghi tay; trang lưu ngay khi người dùng đã bấm Lưu) |
| `summarize` | `speak` (nút: `false`) | lần 1 `pending: true`; lần 2 `pending: false` + `draft`. Chỉ cho hồ sơ đang trò chuyện, khi phiên đang chạy |
| `save` | `draft_id, content, expected_epoch, expected_revision, confirmed: true` | `note`, `state`, `removed_count` |
| `discard` | `draft_id` | — |
| `delete_preview` | `summary_id` hoặc `null` (cả hồ sơ) | `confirm_token, count, titles, expected_epoch` |
| `delete` | `confirm_token, confirmed: true` | `deleted_count`, `state` |
| `recall` | `speak` (nút: `false`) | `text` (ghép tại máy, không LLM) |

- Cùng `request_id` + cùng payload: trả lại kết quả cũ. Cùng `request_id` + payload khác: `conflict`. Việc do máy chủ khởi xướng (VC-14/recall bằng giọng nói) dùng `request_id: null`.
- **Mã lỗi:** `disabled, stopped, busy, budget, conflict, not_found, expired, invalid, unsafe_content, io` (thêm `too_long` cho vượt giới hạn).

**Câu chữ trên trang** (memory.md, ui-copy):
| Tình huống | Chữ |
|---|---|
| `save ok` | "Đã lưu ghi chú cho hồ sơ {tên}." |
| `save` lỗi | "Chưa lưu được ghi chú buổi này." |
| `disabled` | "Ghi nhớ đang tắt cho hồ sơ này." |
| `delete ok` | "Đã xóa ghi chú." / "Đã xóa {n} ghi chú của hồ sơ {tên}." |
| `delete` lỗi | "Chưa xóa xong." |
| Danh sách rỗng | "Chưa có ghi chú cho hồ sơ này." |
| Nhãn nháp | "Chưa lưu" |

Các trường hợp khác (vd `budget`), trang hiện `message` của brain.

### 4.16 Giữ máy thức (T5.17, L-34)
Máy chủ giữ một tiến trình chặn (`gnome-session-inhibit`, không có thì `systemd-inhibit`) khi còn phiên bật, kể cả phiên đang chờ nối lại trong `session_ttl_s`. `[app].inhibit` = `"suspend"` (mặc định: chỉ chặn tự ngủ) | `"idle+suspend"` (chặn cả tự khoá do không dùng) | `false`.

**`keep_awake`** (máy chủ → trang), cũng có trong `welcome.keep_awake` (không có `type`):
```json
{"type": "keep_awake", "active": true, "mode": "suspend", "supported": true}
```
- `active`: tiến trình chặn đang chạy và **đã xác nhận** (còn sống sau 0,3 s). Lệnh thoát ngay (vd không có phiên GNOME) thì `false`.
- `mode`: `"suspend"` | `"idle+suspend"`; `null` khi `supported=false`.
- `supported`: `false` khi tắt trong cấu hình hoặc máy không có lệnh chặn.
- Gửi khi trạng thái đổi, và luôn gửi sau `session_start`/`session_stop` khi `supported=true` (để trang thôi chờ xác nhận). Không gửi trước `welcome`.

Trang (ui-copy mục 11): `active` → "Đang giữ máy thức trong lúc phiên bật."; phiên bật mà `active=false` → "Chưa giữ được máy thức. Máy vẫn có thể tự ngủ hoặc tự khóa."; sau Dừng phiên → "Đã dừng phiên. Đang bỏ giữ máy thức…" tới khi nhận `active=false` → "Đã dừng phiên. Đã bỏ giữ máy thức.". Không báo thành công khi chưa có `active=true`.

### 4.17 Cài đặt chạy (T5.24, GĐ4)
Mặc định là `config/config.toml`. Trang đổi qua chính `/ws` (đã kiểm Origin lúc bắt tay), **không có endpoint riêng**. Máy chủ lưu phần ghi đè ở `data/settings.json` (`[app].settings_path`): file thường, quyền 0600, ghi nguyên tử, không theo symlink. File chỉ có các khoá dưới đây; không có key hay đường dẫn key. File sai định dạng, quyền rộng hơn 600 hoặc là symlink thì bị bỏ qua (dùng mặc định), kèm `load_error`.

| Khoá | Giá trị | Mặc định lấy từ | Áp dụng |
|---|---|---|---|
| `tts_voice` | id trong `voices`, hoặc `null` (giọng mặc định của voice; L-37: "Ngọc Huyền") | voice | Ngay, qua hook `voice.apply_settings` (mục 11.1) |
| `inhibit` | `"suspend"` (b) \| `"idle+suspend"` (a) \| `false` | `[app].inhibit` | Ngay: bỏ chặn cũ, chặn lại theo chế độ mới, gửi `keep_awake` (4.16) |
| `voice_commands` | `true` \| `false` | `[brain.policy].voice_commands` | Qua hook `brain.apply_settings` (mục 11.2, la-brain `8ce5445`): `applied="now"` nghĩa là brain đã nhận; có hiệu lực **từ lượt mới**, lượt đang nói/soạn giữ nguyên |
| `light_model` | `id` trong `models`, hoặc `null` (theo config) | `[brain.policy].light_model` (L-48: mặc định Haiku 4.5) | Qua hook `brain.apply_settings` (mục 11.2): có hiệu lực từ lượt mới. Model `available=false` bị từ chối (`invalid`, "Model này chưa dùng được. Chọn model khác.") |

Tự quan sát và ghi nhớ **không** đổi ở đây: trang hiện "chờ duyệt" khi `welcome.observe.available` / `welcome.memory.available` là `false`.

**`welcome.settings`** (và `settings_result.settings`):
```json
{"revision": 3, "values": {"tts_voice": "Ngọc Huyền", "inhibit": "suspend", "voice_commands": false},
 "defaults": {"tts_voice": null, "inhibit": "suspend", "voice_commands": false},
 "overridden": ["tts_voice"], "voices": [{"id": "Ngọc Huyền", "name": "Ngọc Huyền"}, {"id": "Hải Đăng", "name": "Hải Đăng"}],
 "inhibit_supported": true, "applied": {"tts_voice": "now"}, "load_error": null}
```
- `values`: giá trị đang dùng (mặc định + ghi đè). `overridden`: các khoá đang ghi đè.
- `models` (T4.88, L-48): danh sách từ `brain.model_catalog()`, mỗi phần tử `{"id", "name", "available", "reason", "est_vnd_per_turn"}`:
  - `reason`: `"no_key"` | `"no_price"` | chuỗi khác, khi `available=false`.
  - `est_vnd_per_turn`: tiền **ước tính** mỗi lượt do brain tính từ bảng giá shop, hoặc `null`. Trang chỉ hiện số này, không tự tính.
  - `null` nếu brain chưa có hook; khi đó trang ẩn ô chọn model.
- `voices`: danh sách từ `voice.voice_catalog()` (25 giọng VieNeu, thứ tự theo bảng của gói). `id` = tên giọng có dấu, ví dụ `"Ngọc Huyền"`. `null` nếu voice chưa hỗ trợ hoặc chuỗi giọng không có VieNeu (`[]`); khi đó trang ẩn ô chọn giọng.
- `applied[khoá]`: `"now"` (đã có tác dụng ở phiên này), `"pending"` (đã lưu nhưng voice/brain chưa có hook), `"error"`.
- `revision`: tăng mỗi lần lưu, để phát hiện ghi chồng.
- `load_error`: `null` | `"unreadable"` | `"unsafe"` | `"invalid"`.

**`settings_set`** (trang → máy chủ):
```json
{"type": "settings_set", "request_id": "cd1", "expected_revision": 3, "changes": {"inhibit": "idle+suspend", "tts_voice": null}}
```
`null` hoặc giá trị bằng mặc định = bỏ ghi đè. `request_id` 1–64 ký tự, thiếu thì `notice bad_packet`.

**`settings_result`** (máy chủ → trang): `{"type": "settings_result", "request_id", "ok", "code", "message", "settings"}`. `code`: `invalid` (khoá lạ, giá trị sai, giọng không có trong danh sách), `unsupported` (đổi giọng khi `voices` là `null`), `conflict` (`expected_revision` cũ), `io_error` (không ghi được file). Đổi `inhibit` thì `keep_awake` mới được gửi **trước** `settings_result`.

- T5.57: `models` có thể có model chỉ dùng làm nguồn dự phòng (`available: false`, `reason: "fallback_only"`, tên từ cấu hình nguồn dự phòng). Trang không đưa model này vào ô chọn model lượt thường; tên của nó vẫn dùng được để hiện model của lượt vừa rồi.

### 4.18 Mức thu micro (T5.49, L-20)
**`mic_level`** (máy chủ → trang), gửi một lần sau mỗi `session_start`:
```json
{"type": "mic_level", "volume": 1.0, "muted": false, "expected": 0.5, "ok": false}
```
- Máy chủ đọc qua hook tuỳ chọn `voice.capture_level()` (la-voice 37e1da4: `wpctl get-volume @DEFAULT_AUDIO_SOURCE@`, chỉ đọc, timeout 2 s). Hook chạy ở luồng riêng, không chặn lúc bắt đầu phiên.
- Voice không có hook, hook lỗi, đọc không được, hoặc phiên đã dừng trước khi đọc xong: máy chủ không gửi gì.
- `volume` là số đã làm tròn 2 chữ số. `muted` là `true`/`false`, hoặc `null` nếu không rõ.
- `ok` khi `|volume − 0,5| ≤ 0,02` và không bị tắt tiếng; ngưỡng giống voice.
- Đây là nguồn thu **mặc định** của hệ thống. Firefox chọn micro khác thì số này không phản ánh micro trang đang dùng.
- Trang: `ok` thì ẩn dòng nhắc. Ngược lại trang hiện dòng nhắc `#muc-thu` kèm lệnh để người dùng tự chạy, giữ tới lần Bắt đầu sau:
  - mức khác 50%: `wpctl set-volume @DEFAULT_AUDIO_SOURCE@ 0.5`;
  - micro bị tắt tiếng: `wpctl set-mute @DEFAULT_AUDIO_SOURCE@ 0`.
- **Trang và máy chủ không tự đổi mức thu.**

### 4.19 Nhật ký dùng thử (T5.65, GĐ4)
Khung "Nhật ký dùng thử" trên trang: mặc định ẩn, bật trong Cài đặt (tuỳ chọn riêng của trình duyệt). Chủ dự án tự bấm; máy chủ ghi `data/logs/trial-<YYYY-MM-DD>.jsonl`.

**`welcome.trial`**: trạng thái nhật ký, hoặc `null` khi máy chủ tắt nhật ký (`[app].trial_log_dir = ""`; test mặc định tắt). Trang ẩn cả tuỳ chọn trong Cài đặt khi `null`.
```json
{"using": true, "since_ms": 1792800000000, "today": {"use_s": 3600.0, "rescues": 1, "manual_restarts": 1,
 "other_interventions": 0, "rescue_none_checked": false, "incidents": 0}}
```

**`trial_event`** (trang → máy chủ):
```json
{"type": "trial_event", "request_id": "dt…", "kind": "rescue", "rescue": "ctrl_c", "note": "treo lúc 9h"}
```
- `kind`: `use_start` (Bắt đầu dùng thật), `use_stop` (Nghỉ), `rescue` (+1 lần cứu tay), `rescue_none` (hôm nay chưa phải cứu tay, đã kiểm), `incident` (ghi sự cố).
- `rescue` khi `kind = rescue`. Nhóm `manual_restart`: `ctrl_c`, `restart_service`, `reboot`. Nhóm `other`: `reload_page`, `reopen_firefox`, `other`.
- `note`: chữ người dùng gõ trong khung, tối đa 300 ký tự (máy chủ bỏ ký tự điều khiển, gộp khoảng trắng). Bắt buộc với `incident`; với `use_start`/`use_stop` thì bỏ qua.

**`trial_result`** (máy chủ → trang): `{"type": "trial_result", "request_id", "ok", "code": null|"invalid"|"unsupported"|"write_failed", "message", "duplicate", "state"}`. `state` có dạng như `welcome.trial`.
- `ok` chỉ `true` khi dòng đã ghi thật vào file. Ghi lỗi (đầy đĩa, quyền, mất thư mục) thì `ok: false`, `code: "write_failed"`.
- Máy chủ nhớ 200 `request_id` gần nhất. Gửi lại cùng `request_id` thì nhận lại kết quả cũ với `duplicate: true` và không ghi thêm dòng. Hai lần bấm khác nhau (hai `request_id`) vẫn là hai dòng.
- Trang: không giao được tin cho socket (`guiJson` trả `false`) thì không chờ và báo mất kết nối. Đã gửi mà quá 5 s chưa có `trial_result`, hoặc có `welcome` mới khi còn yêu cầu chờ, thì mở khoá nút và báo chưa chắc đã ghi. `trial_result` đến muộn vẫn được dùng để làm mới dòng trạng thái, nhưng không báo "Đã ghi".

**Dòng trong `trial-<ngày>.jsonl`** (0600, append, ngày theo giờ máy lúc ghi; mọi khoá ở mức trên cùng):

| Khoá | Ý nghĩa |
|---|---|
| `v` | 1 |
| `at_ms` | lúc máy chủ ghi, epoch ms giờ máy chủ |
| `event` | như `kind` ở trên |
| `rescue` | chỉ khi `event = rescue` |
| `note` | chữ người dùng gõ (nếu có) |
| `session_id` | phiên máy chủ lúc bấm; dùng để ghép với `turns-*.jsonl` (T5.50) và `health-*.jsonl` (T5.56) |
| `profile` | hồ sơ việc đang dùng lúc bấm (id), `null` nếu không rõ |
| `vision` | `on`/`paused`/`off` lúc bấm |
| `session_active` | phiên đang bật hay đã dừng lúc bấm |

- Không ghi chữ hội thoại, ảnh hay âm thanh.
- Khoảng dùng thật là `use_start` → `use_stop` do người dùng bấm. Không suy từ giờ phiên bật hay log máy chủ.
- Thứ tự là thứ tự ghi (tên file theo ngày, rồi số dòng), không sắp theo `at_ms`. Đồng hồ máy lùi không làm đảo Bắt đầu/Nghỉ; khoảng có Nghỉ sớm hơn Bắt đầu tính là 0.
- Quên bấm Nghỉ: khoảng bị chặn ở mốc dừng đầu tiên sau Bắt đầu (`kind: "cut"`). Mốc dừng là `server_stop`, `session_stop`, `session_expired`, `server_start` (lần chạy trước đã hết) trong `health-*.jsonl`, và lúc một lần chạy chết hoặc mất nhịp. Trang (`welcome.trial`, `trial_result.state`) và `health_report` dùng cùng hàm `health_report.stop_marks`. Bấm Bắt đầu sau mốc đó mở khoảng mới. Khoảng là toàn cục, không gắn với `session_id`: Bắt đầu ở phiên cũ rồi phiên mới dừng vẫn chặn khoảng. Không có mốc dừng thì khoảng còn mở (`open`), tính tới lúc báo cáo.
- `day_summary.unconfirmed` liệt kê các khoảng chưa bấm Nghỉ có phần trong ngày (`kind`, `start_ms`, `end_ms`). Báo cáo in giờ bắt đầu; "đang tạm tính tới lúc báo cáo" chỉ dùng cho khoảng còn mở của hôm nay.
- Ghi chú được chuẩn hoá NFC rồi mới cắt 300 ký tự, không cắt giữa một chữ có dấu hay cụm emoji. Bỏ ký tự điều khiển, ngắt dòng U+2028/2029 và ký tự đổi hướng chữ (bidi); giữ ZWJ.
- File có sẵn với quyền lỏng hơn 0600 được chmod lại về 0600 khi ghi.
- `health_report --day D` thêm `trial`: `use_s` là hợp các khoảng cắt theo ngày, không trùng; có thêm `use_intervals`, `use_open`, số cứu tay theo loại và nhóm, `rescue_none_checked`, `incidents`, `rescue_notes`.
- Khoảng chưa bấm Nghỉ được tính tới lúc báo cáo và đánh dấu `use_open` để người đọc xác nhận lại.
- Không có lần cứu tay nào và chưa bấm "đã kiểm" thì báo cáo ghi "chưa ghi (không coi là 0)".

### 4.20 Đánh dấu thẻ G2 (T5.83; plan la-qa `bench/T5.81-PLAN.md`, chốt lead 15:13 ngày 23/10)
Chỉ để chấm buổi G2 bù. Trang chỉ hiện khung khi URL có **`?do_g2=1`**; không có thì trang như cũ (khung ẩn, không gửi `card_mark`). Máy chủ luôn nhận `card_mark`. Mã thẻ **không** chuyển cho brain, không vào prompt LLM hay khung hình; chỉ vào log lượt (`acceptance`, `server/app/README.md`) và bản chép hội thoại của trang. Mã: `server/app/card_mark.py`, `web/g2-card.js`; câu chữ ui-copy mục 25.

**`card_mark`** (trang → máy chủ):
```json
{"type": "card_mark", "request_id": "cm-mh3k2x-1a2b3c", "action": "mark", "kind": "card", "run_id": "g2-bu-20261023",
 "card_id": "R1-A", "auxiliary_id": null, "card_attempt_id": "R1-A-1"}
{"type": "card_mark", "request_id": "cm-mh3k2y-4d5e6f", "action": "mark", "kind": "auxiliary", "run_id": "g2-bu-20261023",
 "card_id": null, "auxiliary_id": "think_ky", "card_attempt_id": "think_ky-1"}
{"type": "card_mark", "request_id": "cm-mh3k2z-7a8b9c", "action": "clear"}
```
- `request_id`, `run_id`, `card_attempt_id`: chuỗi `[A-Za-z0-9_-]{1,64}`. Thiếu hoặc sai `request_id` thì máy chủ báo `notice bad_packet`, không có `card_mark_result`.
- `action`: `"mark"` (mặc định) hoặc `"clear"` (chỉ cần `request_id`).
- `kind`: `"card"` (mặc định) thì `card_id` thuộc 30 mã `R1-A`…`R3-J` của `tests/fixtures/g2/owner-turns.csv` và `auxiliary_id` null/thiếu. `"auxiliary"` thì `card_id` null/thiếu và `auxiliary_id` thuộc `cursor_y`, `cursor_x_return`, `think_ky`, `think_ki`, `cancel` (lượt phụ ngoài 30 thẻ: con trỏ sang Y, về lại X sau R1-C; Nghĩ kỹ; Nghĩ kĩ; thử Hủy).
- Trang: `run_id` lấy từ `?run_id=`, không có thì `g2-bu-<YYYYMMDD>` (giờ máy); `?run_id=` sai dạng thì không gửi. `card_attempt_id` = `<card_id|auxiliary_id>-<n>`, `n` đếm theo `run_id` trong `localStorage`, nên tải lại trang không trùng.

**`card_mark_result`** (máy chủ → trang):
```json
{"type": "card_mark_result", "request_id": "cm-mh3k2x-1a2b3c", "ok": true, "marker_id": "m_9f3c1a2b4d5e6f70", "code": null}
{"type": "card_mark_result", "request_id": "cm-mh3k2z-7a8b9c", "ok": true, "marker_id": null, "code": null}
```
- Đặt nhãn thành công: máy chủ cấp `marker_id` (chuỗi mờ, `m_` + 16 hex) và **arm** marker đó, thay marker đang arm (nếu có). Bỏ nhãn thành công: `marker_id: null`, hết arm.
- Lỗi: `ok: false`, `marker_id: null`, `code` là một trong `bad_action`, `bad_kind`, `unknown_card` (card_id ngoài 30 mã, hoặc kind auxiliary mà có card_id), `unknown_auxiliary` (auxiliary_id ngoài 5 mã, hoặc kind card mà có auxiliary_id), `bad_run_id`, `bad_attempt_id`, `session_stopped` (phiên đang dừng), `duplicate_request`. Lỗi không đổi trạng thái arm.
- Lặp `request_id` không tạo marker mới, không đổi trạng thái: cùng nội dung và trạng thái arm vẫn như ngay sau lần đầu thì máy chủ gửi lại đúng kết quả cũ; còn lại `duplicate_request`. Máy chủ nhớ 256 `request_id` gần nhất của phiên.
- Trang chỉ coi là đã xác nhận khi ACK đúng `request_id` đang chờ, `ok: true` và có `marker_id` (bỏ nhãn: `marker_id: null`). Chờ quá 3 s thì báo chưa chắc, mở lại nút; ACK muộn của đúng request đó vẫn được nhận.

**Arm dùng một lần.** Lúc `user.speech_start` cấp `(session_id, turn)`, máy chủ chụp marker đang arm vào lượt rồi **bỏ arm**: câu sau, kể cả nói chen, không thừa kế nhãn. `user.speech_start` sau của cùng lượt không ghi đè bản chụp và không tiêu marker mới. Lượt bị bỏ (STT loại) không tự trả lại marker; muốn hỏi lại phải xác nhận lần mới (`card_attempt_id` mới). Lượt do gõ chữ (`text_in`) và lượt tự quan sát không qua `user.speech_start` nên luôn UNMARKED. Máy chủ bỏ arm khi: gắn kết nối mới (`welcome`), mất kết nối, `session_start`, `session_stop`. Nhãn đã chụp của các lượt giữ nguyên qua kết nối lại (tối đa 512 lượt gần nhất của phiên).

**`card_turn`** (máy chủ → trang), gửi ngay lúc chụp, chỉ khi lượt nhận nhãn:
```json
{"type": "card_turn", "turn": 7, "acceptance": {"run_id": "g2-bu-20261023", "kind": "card", "card_id": "R1-A",
 "auxiliary_id": null, "card_attempt_id": "R1-A-1", "marker_id": "m_9f3c1a2b4d5e6f70"}}
```
`acceptance` luôn đúng 6 khoá `{run_id, kind, card_id, auxiliary_id, card_attempt_id, marker_id}`. Cùng dict này nằm ở khoá `acceptance` của dòng log lượt (`null` = UNMARKED) và của từng mục `history` lúc nối lại (mục 4.9).

**Bản chép hội thoại** (chỉ ở trang, nút "Chép hội thoại (JSON)"): ghi vào clipboard khi người dùng bấm; trình duyệt chặn thì hiện ô chữ đã chọn sẵn để Ctrl+C. Không gửi lên máy chủ, không ghi file, không thêm chữ vào log.
```json
{"schema_version": 1, "messages": [
 {"session_id": "s_8f3a…", "turn": 7, "role": "user", "text": "Lỗi này nói gì?", "acceptance": {…6 khoá…}},
 {"session_id": "s_8f3a…", "turn": 7, "role": "assistant", "text": "…", "acceptance": {…cùng dict…}}]}
```
- Mỗi lượt tối đa một mục `user` (bản `user_text` final cuối; lượt bị bỏ thì không có) và một mục `assistant` (nguyên `assistant_done.text`, không thay bằng chữ đã stream; chưa có `assistant_done` thì không có mục). `acceptance` lấy từ `card_turn`/`history` của máy chủ, không theo thẻ đang chọn.
- Sắp theo phiên (thứ tự gặp) rồi theo `turn`. Trang giữ tối đa 500 lượt trong RAM; tải lại trang thì chỉ còn `history` (20 lượt gần nhất), nên chép trước khi tải lại.
- Reader của QA: `bench/owner_content.py` (`parse_conversation`, `log_markers`).

### 4.21 Nghe thử giọng (T5.93, L-53; voice.md mục 17)
Trang gửi khi người dùng bấm **Nghe thử** trong Cài đặt:
```json
{"type": "tts_preview", "request_id": "nt1a2b3", "voice": "Ngọc Huyền", "text": "…"}
```
- `request_id`: 1–64 ký tự `[A-Za-z0-9_-]`. Sai thì máy chủ báo `notice bad_packet`, không trả kết quả.
- `voice`: id trong `voice_catalog()` (như `tts_voice` của Cài đặt), hoặc `null` = giọng hiện tại của phiên.
- `text`: **bị bỏ qua**. Máy chủ luôn đọc câu mẫu cố định của ui-copy mục 26 (“Xin chào. Đây là giọng đọc bạn đang nghe thử.”), để kênh này không thành đường đọc chữ tuỳ ý.

Máy chủ trả:
```json
{"type": "tts_preview_result", "request_id": "nt1a2b3", "ok": true, "code": null, "turn": 42}
```
- `ok: false` kèm `code`: `session_stopped` (phiên đã dừng), `unsupported` (voice chưa có T5.93), `error` (voice lỗi), hoặc mã của voice: `bad_voice`, `bad_text`, `no_local_tts`, `busy`, `rate_limited`, `tts_local_unavailable`, `no_turn`.
- Chỉ VieNeu trong máy, **0đ**: không tầng shop/Piper, không xin ngân sách, không có tin `cost`. Tối đa 1 lần mỗi 3 s; chỉ khi phiên rảnh. Không qua brain: không có `user_text`, `assistant_done`, dòng log lượt hay mục `history`.
- `ok: true` mới chỉ là đã nhận. Âm đi như lượt thường: `TTS_OUT` theo `turn`, `state` speaking rồi idle. Mọi tin điều khiển của lượt này (`tts_start`, `tts_end`, `tts_stop`, và `state` từ la-voice 544505d) có thêm `"preview": true`; lượt thường không có trường này.
- Trang: `tts_start` có `preview` → “Đang phát mẫu…”. `state` có `preview` (hoặc cùng `turn` với `tts_preview_result`) không đổi trạng thái xử lý, lượt hiện tại hay dòng trạng thái. Xoá “Đang phát mẫu…” khi `state` idle của lượt mẫu (trang đã phát xong và báo), khi `tts_stop` có `preview`, hoặc khi Player dừng lượt đó. Không xoá ở `tts_end` (máy chủ mới gửi xong đoạn, trang còn đang phát). Dùng loa thì ô Nghe ghi “Tạm nghỉ khi trợ lý nói” trong lúc phát mẫu. Không đưa lượt này vào hội thoại hay bảng tiền.
- `turn` lấy từ bộ đếm lượt chung của phiên: lượt sau của người dùng có số lớn hơn.
- Dừng: `interrupt`/Esc như lượt thường.

## 5. Kết nối lại
**Trang:**
1. Mất kết nối (`close` hoặc `error`): dừng loa ngay và xoá hàng đợi TTS, vì máy chủ không còn nghe được nói chen. Đèn báo chuyển sang "mất kết nối". Giữ nguyên chia sẻ màn hình và micro.
2. Thử lại sau 0,5 s, 1 s, 2 s, 4 s, 8 s, sau đó cứ 10 s một lần. Mỗi lần cộng ngẫu nhiên 0–20%. Không giới hạn số lần thử.
3. Gửi `hello` kèm `resume.session_id`.
4. Có `welcome` thì đặt lại thời gian chờ về 0,5 s, gửi khung với `reason = 6` nếu đang chia sẻ, rồi gửi lại AUDIO_IN.
5. **Không thử lại** khi bị đóng với mã 4000, 4001 hoặc 4003. Hiện lý do lên trang và chờ người dùng bấm "Kết nối lại".

**Máy chủ:**
- Giữ phiên 10 phút sau khi mất kết nối. Phiên gồm lịch sử, tóm tắt, hồ sơ việc, `controls` và chi phí. Khung hình **không** được giữ: xoá ngay khi mất kết nối.
- Trạng thái phiên sau khi kết nối lại theo `hello.session` của trang, vì trang biết micro có đang bật hay không. Trang tải lại luôn bắt đầu ở `stopped`, cho tới khi người dùng bấm "Bắt đầu".
- Lượt đang chạy lúc mất kết nối: huỷ, lưu `text` với `interrupted: true`. Phần đã nghe lấy theo `tts_state` cuối cùng nhận được.
- `session_id` không còn (hết 10 phút, hoặc máy chủ đã khởi động lại): trả `resumed: false` với `session_id` mới. Trang kẻ một vạch "Phiên mới" trong khung chữ.

**Mã đóng kết nối:**
| Mã | Bên đóng | Nghĩa | Trang thử lại? |
|---|---|---|---|
| 1000 | hai bên | Đóng bình thường | Không (trừ khi người dùng bấm) |
| 1001 | máy chủ | Máy chủ đang tắt | Có |
| 1009 | máy chủ | Message quá lớn | Có |
| 1011 | máy chủ | Lỗi bên trong máy chủ | Có |
| 1006 | (trình duyệt tự đặt) | Đứt kết nối, không có frame đóng | Có |
| 4000 | máy chủ | `hello` thiếu, sai hoặc sai `proto` | **Không** |
| 4001 | máy chủ | Có kết nối mới thay thế (tab khác) | **Không** |
| 4003 | máy chủ | `Origin` không hợp lệ | **Không** |
| 4008 | hai bên | Quá 15 s không có message | Có |

## 6. Ba luồng mẫu

**Một lượt bình thường**
```
trang  ── AUDIO_IN … (liên tục 50 gói/s) ────────────────────────────▶ máy chủ
máy chủ ── state user_speaking, turn 13 ─────────────────────────────▶
máy chủ ── frame_request id 57 ──────────────────────────────────────▶
trang  ── FRAME_IN reason 5, req_id 57 ──────────────────────────────▶
máy chủ ── user_text final:false (im lặng 450 ms) ───────────────────▶
máy chủ ── user_text final:true (im lặng 700 ms), state thinking ────▶
máy chủ ── assistant_text delta … ───────────────────────────────────▶
máy chủ ── state speaking, tts_start seg 0, TTS_OUT …, tts_end seg 0 ▶
trang  ── tts_state seg 0 start … end ───────────────────────────────▶
máy chủ ── assistant_done turn 13 (+timing), cost, state idle ───────▶
```

**Nói chen**
```
máy chủ ── TTS_OUT turn 13 seg 1 … (trang đang phát) ───────────────▶
trang  ── AUDIO_IN có tiếng người dùng ──────────────────────────────▶
máy chủ ── (VAD bắt đầu, ~0,2 s) tts_stop turn 13 barge_in ──────────▶
trang  ── dừng loa ≤50 ms, tts_state seg 1 stopped played_ms 640 ────▶
máy chủ ── assistant_done turn 13 interrupted:true (text = phần đã nghe)
máy chủ ── state user_speaking turn 14, frame_request … ─────────────▶
```

**Kết nối lại**
```
(máy chủ khởi động lại) ── close 1006 ──▶ trang dừng loa, đèn "mất kết nối"
trang thử lại sau 0,5 s, 1 s, 2 s … ── hello resume s_8f3a ──▶
máy chủ ── welcome resumed:false, session_id mới ──▶ trang kẻ vạch "Phiên mới"
trang  ── FRAME_IN reason 6, rồi AUDIO_IN tiếp ──▶
```

## 7. Giới hạn và nghẽn
| Thứ | Giới hạn |
|---|---|
| Message JSON | ≤64 KB |
| FRAME_IN | ≤2 MB (thực tế: JPEG 0,9 trên 26 ảnh G2 1280×720 trung bình 77,5 KiB, lớn nhất 108 KiB; T4.39) |
| AUDIO_IN | 160–4096 mẫu mỗi gói |
| TTS_OUT | ≤256 KB mỗi gói |
| `text_in.text` | ≤4 000 ký tự |

- Message vượt giới hạn: bỏ và gửi `notice too_large`. Không đóng kết nối, trừ khi frame vượt giới hạn của máy chủ WebSocket (khi đó đóng 1009).
- Trang theo dõi `ws.bufferedAmount`:
  - Trên 512 KB: bỏ FRAME_IN, chỉ giữ khung mới nhất để gửi khi hết nghẽn.
  - Trên 2 MB: đóng với mã 4008 và kết nối lại.
  - Không bao giờ bỏ riêng AUDIO_IN, vì bỏ một gói giữa câu sẽ làm hỏng VAD.

## 8. Riêng tư và an toàn
- Khung hình chỉ nằm trong RAM của máy chủ: một khung mới nhất, xoá khi tạm dừng nhìn, dừng chia sẻ hoặc mất kết nối. Không ghi khung hay âm thanh thô vào log.
- Log của máy chủ chỉ ghi `type`, kích thước, `seq` và thời điểm. Không ghi payload binary.
- Tiêu đề cửa sổ không đi qua giao thức này.
- Kiểm `Origin` là bắt buộc (mục 2).

## 9. Ai làm gì
| Phần | Người làm |
|---|---|
| Phía trang: mã hoá và giải mã, kết nối lại, phát TTS, `tts_state` | la-frontend (`web/`) |
| Phía máy chủ: endpoint `/ws`, kiểm `Origin`, phiên, định tuyến message, `frame_request` lúc bắt đầu nói | la-frontend (`server/app/`, quyết định L-02, L-03) |
| Bộ điều phối lượt nói (voice → brain → TTS) | la-brain (`server/brain/`, L-02) |
| VAD, `frame_request` khi bắt đầu nói, `tts_stop`, TTS_OUT | la-voice |
| `assistant_text`, `cost`, `profile`, `notice` budget và provider | la-brain |
| Test hợp đồng: gói mẫu và kiểm header ở cả hai đầu | la-qa |

## 10. Câu hỏi mở cho la-lead
1. ~~Ai viết endpoint `/ws`?~~ Đã chốt ở L-02: la-frontend.
2. Có giữ ô gõ chữ (`text_in`) trong MVP không? Đề xuất: có, vì rẻ và tiện khi không muốn nói. Khung `server/app/` đã hỗ trợ.
3. Giữ phiên 10 phút và gửi lại 20 lượt lịch sử có hợp không?

## 11. Giao diện trong máy chủ: tầng /ws ↔ voice ↔ brain
Phần này là yêu cầu của tầng `/ws` (`server/app/`, la-frontend) với hai module kia. Kiểu Python nằm ở `server/app/session.py` (`VoiceHooks`, `VoiceLike`, `BrainLike`).

### 11.1 Voice (`server/voice/bridge.py`, la-voice viết)
```python
def make_voice(hooks: VoiceHooks, cfg: VoiceConfig | None = None, *, tts_engine: str | None = None) -> VoiceLike
# hooks.emit(ev: dict)              sự kiện voice → /ws (/ws chuyển tiếp brain)
# hooks.send_audio(AudioOut)        AudioOut(turn, seg, rate, pcm s16le) → TTS_OUT
# hooks.send_control(msg: dict)     JSON → trang, chuyển nguyên văn
# hooks.next_turn() -> int          không bắt buộc dùng; /ws đã cấp turn ở speech_start
# tts_engine: ghi đè cfg.tts.engine (vd "fake" để chạy không tốn tiền)
```
/ws gọi voice:
| Hàm | Khi nào | Ghi chú |
|---|---|---|
| `await feed_mic(pcm16, t_ms)` | Mỗi AUDIO_IN khi phiên chạy và đang nghe | `t_ms` **đã quy về đồng hồ máy chủ** |
| `set_listening(on)` | `controls.listen`, dừng/bắt đầu phiên, mất/có kết nối | |
| `await on_client(msg)` | `tts_state` (đã quy đổi `t_ms`, kèm `t_ms_page`, `output_latency_ms`), `interrupt {reason}`, `turn_commit {by, t_ms}` (L-17, `t_ms` đã quy đổi) | Voice tự huỷ phần đang nói khi nhận `interrupt`; nhận `turn_commit` thì chốt lượt đang chờ ngay |
| `await close()` | Phiên hết hạn hoặc máy chủ tắt | |

Voice (bridge) gửi thẳng xuống trang bằng `send_control`: `state`, `tts_start`, `tts_end`, `tts_stop`, **`user_text`** (từ `user.transcript_preview`, `user.utterance`, `user.utterance_rejected`) và **`turn_pending`** (từ `user.turn_pending`, `user.speech_resume`). Voice lấy `turn` bằng `hooks.next_turn()` lúc `speech_start` và gắn `turn` vào mọi sự kiện.

/ws xử lý sự kiện của voice rồi chuyển nguyên cho brain:
| Sự kiện | /ws làm |
|---|---|
| `user.speech_start {utt_id, turn, …}` | Gửi `frame_request` (L-03). Sự kiện thiếu `turn` thì /ws cấp bằng `next_turn()` |
| `user.utterance {turn, speech_end_ms, turn_final_ms, …}` | Ghi mốc `speech_end_ms`, `turn_final_ms` của lượt (cho `ctx.turn_timing`) |
| Sự kiện khác | Chỉ chuyển tiếp |

**Cài đặt chạy (T5.24, tuỳ chọn, la-voice làm sau T4.40):**
- `voice_catalog() -> list[{"id": str, "name": str}]`: danh sách giọng VieNeu chọn được.
- `apply_settings({"tts_voice": id | None}) -> set[str]`: đổi giọng VieNeu từ câu sau, chỉ trong phiên đó; trả `{"tts_voice"}` nếu áp, `set()` nếu id lạ hoặc không có VieNeu (trang báo chưa có hiệu lực). `None` = giọng trong config (Ngọc Huyền). Không đổi giọng shop hay Piper. Đã có ở la-voice `7a389ee`.

Chưa có hai hàm này thì trang không chọn được giọng. FakeVoice đã có bản giả.

**Đã gửi chữ cho giọng shop (L-37, chốt với la-voice và la-brain):** ngay trước khi mở mỗi request TTS shop, `SpeechStream` phát qua emit của brain `{"type": "voice.notice", "code": "tts_text_sent", "turn_id", "seg", "attempt", "engine": "openai"|"gemini", "model", "tts_request_id"}`, mỗi request một lần, không kèm chữ. `voice.cost` của request đó có `text_sent: true`. Event này không đi qua `VoiceBridge._emit`; brain chuyển thành `cost.last.tts_text_sent` (mục 4.8).

### 11.2 Brain (`BrainLike`, la-brain viết adapter)
`brain_factory(ctx, voice) -> BrainLike` với `welcome_info()`, `resume_messages()`, `on_voice_event(ev)`, `on_client(msg)`, `on_disconnect()`, `close()`.

`on_client(msg)` nhận: `text_in`, `profile_set`, `interrupt`, `session_stop`, `session_start`, `tts_state` (đã quy về giờ máy chủ, giống bản chuyển cho voice; L-25), và **`{"type": "controls", "vision": "on"|"paused"|"off", "listen": "on"|"paused", "by": …}` mỗi khi nhìn hoặc nghe đổi** (kể cả lúc kết nối lại hay `session_start` làm đổi trạng thái), để brain huỷ bản soạn/attempt đang mang ảnh khi `vision` khác `on`. Không có message `vision_paused` riêng.

**Khung cache (L-13, L-17).** Khung trong `ctx` còn dùng được khi đủ ba điều: `latest_frame()` khác `None`, `controls.vision == "on"`, và `epoch` của khung bằng epoch lúc brain lấy. Tầng /ws xoá khung và tăng epoch mỗi khi tạm dừng nhìn, dừng chia sẻ, dừng phiên hay mất kết nối. Trang chỉ gửi khung khi màn hình đổi, nên một khung cũ mà vẫn hợp lệ nghĩa là màn hình chưa đổi. `last_confirmed_mono` được làm mới khi có `frame_unchanged` hợp lệ. Theo **L-26**, brain chỉ kèm khung khi `time.monotonic() − last_confirmed_mono ≤ 2,0 s`. Muốn có xác nhận mới thì gọi `await ctx.request_frame("draft"|"final", timeout=2.0)`; kết quả là khung (mới hoặc vừa xác nhận) hoặc `None`.

`ctx` (`AppSession`) cho brain:
| Hàm | Trả về |
|---|---|
| `await send(msg)` | Gửi JSON xuống trang (`assistant_text`, `assistant_done`, `cost`, `profile`, `notice`) |
| `latest_frame()` | `Frame` hoặc `None`. `Frame`: `jpeg`, `width`, `height`, `seq`, `reason`, `req_id`, `captured_ms` (đồng hồ máy chủ), `received_mono`, `last_confirmed_mono`, `epoch` |
| `await request_frame(reason, timeout)` | Khung mới, hoặc khung cache đã được `frame_unchanged` xác nhận lại, hoặc `None` |
| `await set_controls(vision=…, listen=…, by="voice")` | Lệnh nói "tạm dừng nhìn/nghe" |
| `await stop_session(by="voice")` | Lệnh nói "dừng phiên" (L-10) |
| `next_turn()` | Số lượt cho `text_in` |
| `turn_timing(turn)` | `{tts_first_byte_ms, playback_start_ms, output_latency_ms, client_stopped_ms}` của lượt, theo đồng hồ máy chủ |

**Chọn model lượt thường (T4.88, L-48, la-brain):**
- `model_catalog() -> list[{"id": str, "name": str, "available": bool, "reason": str | None, "est_vnd_per_turn": float | None}]`: các model chọn được cho lượt thường, gồm Haiku 4.5 / Sonnet 5.5 / Haiku 5.5 khi có key; thiếu giá hoặc key thì `available=false` kèm `reason`.
- `apply_settings({"light_model": id | None}) -> set[str]`: đổi model lượt thường từ lượt mới; `None` = theo config.
- Lượt "nghĩ kỹ" (`heavy_model`) không đổi ở đây. FakeBrain đã có bản giả (Haiku 5.5 giả lập `no_key`).

**Cài đặt chạy (T5.24, tuỳ chọn, la-brain):** `apply_settings({"voice_commands": bool}) -> set[str]` trên phiên brain: bật/tắt lệnh nói cho các lượt sau, trả các khoá đã áp. App gọi khi trang lưu, và khi tạo phiên mới nếu file cài đặt có ghi đè. Chưa có hàm thì `applied.voice_commands = "pending"`. FakeBrain đã có bản giả.

### 11.3 Chạy (L-24)
```bash
.venv/bin/python -m server.app --config config/config.toml          # module thật
.venv/bin/python -m server.app --config config/config.toml --fake   # voice + brain giả
```
- Mục `[app]`: `host` (chỉ được là `127.0.0.1`, khác thì máy chủ từ chối chạy), `port` (mặc định 8770), `idle_timeout_s`, `session_ttl_s`.
- Mục `[voice]`: chuyển nguyên cho `VoiceConfig.from_dict`.
- Brain thật: `server/brain/app_adapter.py:make_brain_factory(conf) -> (ctx, voice) -> BrainLike`.
- Ghi đè khi thử: `--voice fake|real`, `--brain fake|real`, `--tts fake`, `--port`.

### 11.4 Tham số URL của trang
| Tham số | Nghĩa |
|---|---|
| `aec=0` | Tắt `echoCancellation`, `noiseSuppression` và `autoGainControl` của micro. Chỉ dùng khi đo đối chứng (GĐ3, điều kiện B). Mặc định bật cả ba |
| `nguong`, `chu_ky` | Ngưỡng đổi màn hình (vd `0.02`) và chu kỳ lấy mẫu (ms) |
| `do_g2=1`, `run_id` | T5.83: hiện khung "Đánh dấu thẻ G2" (mục 4.20) cho buổi G2 bù; `run_id` là mã buổi (`[A-Za-z0-9_-]{1,64}`), không có thì `g2-bu-<YYYYMMDD>`. Không có `do_g2=1` thì khung ẩn |
| `nguon=gia`, `tu_chay=1`, `tat_loa=1`, `mic_chu_ky`, `doi_moi`, `ws=0` | Chỉ dùng cho test tự động: nguồn hình/tiếng giả, tự bắt đầu, tắt loa, không nối /ws |
