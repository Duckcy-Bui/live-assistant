# Contract module voice (T2.1, bản nháp v1)

Người viết: la-voice. Ngày 22/10/2026. Trạng thái: **nháp, chờ la-lead gộp vào `docs/architecture.md`. Trước khi thiết kế được duyệt, API có thể đổi.**

Giao thức trên dây (frame binary, tên message JSON) theo `docs/contracts/websocket.md` của la-frontend (df90354). Nếu hai file lệch nhau thì websocket.md thắng.
Căn cứ: số đo ở `docs/spike/voice.md` và prototype micro của la-frontend (`web/pcm-worklet.js`).

## 0. Phạm vi
Module `server/voice/` lo bốn việc:
- VAD: phát hiện lúc người dùng bắt đầu và nói xong.
- STT: Whisper chạy trong máy.
- TTS: đọc từng câu, dùng plug-in để đổi nhà cung cấp.
- Nói chen: dừng giọng trợ lý khi người dùng cắt lời.

Module **không** làm các việc sau:
- Không mở WebSocket. Tầng transport (T2.3) gọi API ở mục 3 và chuyển tiếp message.
- Không gọi model ngôn ngữ, đó là việc của brain.
- Không lưu audio xuống đĩa.

```
trình duyệt ──PCM mic──▶ transport ──feed_mic()──▶ VoiceSession ──VoiceEvent──▶ orchestrator/brain
trình duyệt ◀─PCM TTS── transport ◀─send_audio()── VoiceSession ◀─SpeechStream── orchestrator/brain
```

## 1. Định dạng audio
| Luồng | Định dạng | Gói | Ghi chú |
|---|---|---|---|
| Micro, trình duyệt → server | PCM s16le, mono, **16 kHz** | 20 ms = 320 mẫu = 640 byte | Khớp `pcm-worklet.js`. Firefox bật `echoCancellation`, `noiseSuppression`, `autoGainControl`. Server nhận gói dài bao nhiêu cũng được |
| VAD bên trong | float32, 16 kHz | khối 512 mẫu (32 ms) + 64 mẫu ngữ cảnh | Silero v6 ONNX, chạy trên CPU |
| STT bên trong | float32, 16 kHz, một đoạn nói ≤30 s | — | Đoạn dài hơn 30 s thì cắt ép |
| TTS, server → trình duyệt | PCM s16le, mono, **24 kHz** | khoảng 100 ms (2400 mẫu = 4800 byte) | Cả `gpt-4o-mini-tts` (`response_format=pcm`) lẫn Gemini TTS đều trả 24 kHz, nên không cần chuyển mã. Nếu engine trả tần số khác, engine phải tự đổi về 24 kHz |

Khung binary theo websocket.md mục 3:
- Header chung 16 byte `<BBHId`: `kind`, `ver`, `flags`, `seq`, `t_ms`.
- Mic là `0x01` AUDIO_IN.
- TTS là `0x81` TTS_OUT, có thêm header riêng `<IHH`: `turn`, `seg`, `rate`.
- `0x02` là FRAME_IN (khung hình), không thuộc voice.

## 2. Hành vi đã chốt từ số đo
| Tham số | Giá trị | Lý do |
|---|---|---|
| Ngưỡng VAD bắt đầu / kết thúc | 0,5 / 0,35 | Mặc định của Silero, chạy ổn với SNR ≥10 dB |
| `min_speech_ms` | 200 | Bỏ qua tiếng lách cách ngắn. Báo bắt đầu trễ khoảng 0,2 s |
| `early_stt_ms` | 450 | Sau 450 ms im lặng thì chạy Whisper sớm. Whisper không tốn tiền, nên câu xong là có chữ ngay |
| `end_silence_ms` | 700 | Ngưỡng 500 ms cắt đôi câu có chỗ ngừng ở dấu phẩy. 700 ms thì không cắt |
| Nói tiếp trong khoảng 450–700 ms | Bỏ kết quả STT sớm, ghép tiếp vào đoạn đang nói | Tránh cắt đôi câu |
| STT | `large-v3-turbo`, float16, beam 5, `language='vi'`, `condition_on_previous_text=False`, `initial_prompt` lấy theo hồ sơ việc | ~0,5 s cho câu 5 s, 2,1 GB VRAM |
| TTS | Đọc từng câu. Có tối đa 2 câu đang tổng hợp cùng lúc (câu sau tổng hợp trong lúc câu trước đang phát) | Shop trả audio OpenAI gần như cùng một lúc sau 1,25–1,5 s, nên câu đầu càng ngắn càng tốt |

Thời gian trễ dự kiến (từ lúc nói xong đến lúc nghe được câu đầu) = 0,7 (VAD) + ~0 (STT đã chạy sớm) + thời gian brain ra câu đầu + 1,3–1,8 (TTS) + phát.

## 3. API Python (asyncio)

### 3.1 Điểm vào: `VoiceSession`
```python
# server/voice/session.py
class VoiceSession:
    def __init__(self, cfg: VoiceConfig,
                 emit: Callable[[VoiceEvent], Awaitable[None]],          # sự kiện gửi lên orchestrator/brain
                 send_audio: Callable[[AudioOut], Awaitable[None]],      # PCM TTS gửi xuống trình duyệt
                 send_control: Callable[[dict], Awaitable[None]]): ...   # message JSON gửi xuống trình duyệt (mục 4.2)

    async def feed_mic(self, pcm16: bytes, t_ms: float | None = None) -> None
        # PCM s16le 16 kHz, độ dài bất kỳ; t_ms = t_ms của gói AUDIO_IN (giờ Unix), dùng để quy mốc speech_end_ms
    def set_listening(self, on: bool) -> None             # S3 "tạm dừng nghe": bỏ hẳn audio, không đệm lại
    def set_stt_prompt(self, prompt: str | None) -> int   # danh sách từ của hồ sơ việc; trả profile_epoch mới
        # Áp dụng ở ranh giới đoạn nói: đoạn đang nói dở vẫn dùng prompt cũ; prompt mới có hiệu lực từ speech_start kế tiếp.
    def speak(self, turn_id: int) -> SpeechStream         # mở một lượt nói (mục 3.4)
    async def on_client(self, msg: dict) -> None          # nhận ack phát tiếng từ trình duyệt (mục 4.1)
    async def close(self) -> None
```
- Mỗi kết nối trình duyệt có một `VoiceSession`. Model Whisper nạp **một lần cho cả process** và dùng chung.
- Mọi hàm đều không chặn event loop:
  - Whisper chạy trong `ThreadPoolExecutor(max_workers=1)`.
  - VAD chạy ngay trong loop (~0,08 ms mỗi khối).
  - TTS gọi HTTP bất đồng bộ bằng `httpx.AsyncClient`.

### 3.2 VAD
```python
# server/voice/vad.py
@dataclass
class VadEvent:
    kind: Literal['speech_start', 'speech_pause', 'speech_resume', 'speech_end']
    t_audio_ms: int        # vị trí trong luồng mic, tính từ lúc bắt đầu phiên
    t_mono_ns: int         # time.monotonic_ns() lúc phát hiện

class StreamingVad:
    def __init__(self, cfg: VadConfig): ...
    def push(self, pcm16: bytes) -> list[VadEvent]   # tự đệm lại thành khối 512 mẫu
    def reset(self) -> None
```
Giải thích từng sự kiện:
- `speech_pause`: đã im lặng `early_stt_ms`.
- `speech_resume`: có tiếng lại sau `speech_pause` nhưng trước `speech_end`.
- `speech_end`: đã im lặng `end_silence_ms`, hoặc đoạn nói chạm 30 s.

Thời điểm thật:
- Lúc người dùng thật sự nói xong = `t_audio_ms(speech_end) − end_silence_ms`.
- Lúc thật sự bắt đầu nói = `t_audio_ms(speech_start) − min_speech_ms`.

### 3.3 STT
```python
# server/voice/stt.py
@dataclass
class SttResult:
    text: str
    audio_ms: int
    stt_ms: int
    avg_logprob: float
    no_speech_prob: float
    compression_ratio: float
    rejected: str | None   # None nếu dùng được; ngược lại: 'empty' | 'too_short' | 'no_speech' | 'low_confidence' | 'hallucination'

class Stt:
    def __init__(self, cfg: SttConfig): ...                   # nạp model một lần
    async def transcribe(self, audio: np.ndarray, prompt: str | None) -> SttResult
```
Luật loại bỏ kết quả, để chặn ảo giác (spike gặp 1 ca Whisper bịa ra câu khác hẳn):
- Đoạn ngắn hơn 300 ms → `too_short`.
- `no_speech_prob > 0.6` và `avg_logprob < -1.0` → `no_speech`.
- `compression_ratio > 2.4`, hoặc text khớp danh sách câu ảo giác quen thuộc ("hãy đăng ký kênh", "cảm ơn các bạn đã theo dõi"…), hoặc một từ lặp liền nhau ≥4 lần ("từ, từ, từ, từ") → `hallucination`.
- `avg_logprob < -1.0` → `low_confidence`. Cần luật này vì đo trên `large-v3-turbo`, `no_speech_prob` gần như luôn bằng 0, nên luật `no_speech` ở trên hầu như không bao giờ kích hoạt.
- Chỉ giải mã ở nhiệt độ 0 (`temperatures = [0.0]`). Vòng giải mã lại ở nhiệt độ cao làm câu rác mất 2,6–3,1 s. Với nhiệt độ 0, 33 fixture chạy tối đa 630 ms.

Kết quả bị loại vẫn được ghi vào trace, nhưng **không** gửi lên brain.

### 3.4 Nói: `SpeechStream`, đọc từng câu, hủy được
```python
# server/voice/speaker.py
class SpeechStream:
    turn_id: int
    def feed(self, text_delta: str) -> None        # brain đẩy chữ theo stream
    def end(self) -> None                          # brain viết xong
    async def cancel(self, reason: str) -> None    # 'barge_in' | 'user_stop' | 'superseded' | 'error': dừng ngay
    async def done(self) -> SpeechResult           # chờ đọc xong hoặc chờ bị hủy

@dataclass
class SpeechResult:
    turn_id: int
    completed: bool
    spoken_text: str          # phần trình duyệt đã phát xong (theo ack), để brain sửa lịch sử khi bị cắt lời
    sentences_total: int
    sentences_played: int
    cost_vnd: float
```
**Cắt câu** (`SentenceSplitter`):
- Cắt ở `. ! ? … ;` và ở xuống dòng.
- Câu đầu tiên còn được cắt sớm ở dấu phẩy đầu tiên, nếu phần trước dấu phẩy đã đủ 25 ký tự, để ra tiếng sớm.
- Câu dài hơn 200 ký tự thì cắt ở dấu phẩy gần nhất.
- Không cắt ở dấu chấm nằm trong số, tên file hoặc phiên bản (`3.5`, `config.toml`, `v1.2`).

**Chuẩn hoá chữ trước khi đọc** (`textnorm.py`). Prompt của brain đã cấm markdown; bước này là lớp an toàn thêm:
- Bỏ ký hiệu markdown.
- Khối code thì thay bằng "đoạn code trên màn hình".
- URL thì chỉ đọc tên miền.
- `_` trong định danh đọc thành khoảng trắng. Spike cho thấy TTS đọc "node_modules" thành "node underscore modules".

**Luồng chạy:**
1. Mỗi câu có một `tts_request_id` duy nhất (uuid). Lần thử bằng engine dự phòng là một request khác, có id riêng.
2. **Giữ ngân sách trước khi gọi** (theo CONTRACT của brain): `await budget.reserve(tts_request_id, upper_vnd)`.
   - `upper_vnd` là mức trần ước tính theo số ký tự: `gpt-4o-mini-tts` tính 0,12 s audio/ký tự × 1,5.
   - Nếu bị từ chối: bỏ câu đó, phát `voice.error {stage:'tts', code:'budget'}`, không gọi API.
3. Câu → `TtsEngine.synth()` → các chunk PCM 24 kHz được cắt lại thành gói khoảng 100 ms → `send_audio(AudioOut)`.
4. Gửi theo đúng thứ tự câu. Có tối đa `max_inflight=2` câu đang tổng hợp cùng lúc.
5. Đối soát:
   - Xong câu: `budget.settle(tts_request_id, vnd, 'estimated')`. OpenAI TTS không trả `usage`, nên chi phí là ước tính theo bảng giá.
   - Gemini có `usageMetadata` thì dùng `'final'`.
   - Lỗi, timeout hoặc bị hủy **sau khi đã gửi request**: `budget.mark_unknown(tts_request_id)`. Không bao giờ release, vì không biết upstream có tính tiền hay không.
   - Mỗi lần đối soát phát đúng một `voice.cost`.

```python
class BudgetGate(Protocol):          # brain cài; voice chỉ gọi
    async def reserve(self, request_id: str, upper_vnd: float) -> bool: ...
    def settle(self, request_id: str, vnd: float, status: Literal['estimated', 'final']) -> None: ...
    def mark_unknown(self, request_id: str) -> None: ...
```

**Hủy (`cancel`):**
1. Hủy các task HTTP TTS đang chạy (tiền của câu đang tổng hợp dở vẫn có thể bị tính).
2. Bỏ các câu còn chờ.
3. Gửi `{"type": "tts_stop", "turn", "reason", "t_ms"}` xuống trình duyệt. Trình duyệt **xả ngay** bộ đệm phát và trả `tts_state` với `state: "stopped"` kèm `played_ms`.

### 3.5 TTS là plug-in
```python
# server/voice/tts/base.py
class TtsEngine(Protocol):
    name: str                       # 'openai' | 'gemini' | 'fake'
    sample_rate: int                # luôn 24000
    async def synth(self, text: str) -> AsyncIterator[bytes]   # PCM s16le mono, ra theo chunk
    def cost_vnd(self, text: str, audio_ms: int, usage: dict | None) -> float

def make_engine(cfg: TtsConfig) -> TtsEngine        # chọn engine theo cfg.engine; đăng ký trong tts/__init__.py
```
| Engine | Gọi | Định dạng | Chi phí | Đo được |
|---|---|---|---|---|
| `openai` (`gpt-4o-mini-tts`, `tts-1`, `tts-1-hd`) | `POST /v1/audio/speech`, gửi `response_format=pcm` và `instructions` (chỉ gpt-4o-mini-tts) | PCM 24 kHz | Tính theo bảng giá shop: ký tự (tts-1) hoặc ~1250 token audio/phút | TTFB 1,25–1,5 s, ~58đ/phút audio |
| `gemini` (`gemini-2.5-flash-preview-tts`, `gemini-3.1-flash-tts-preview`) | `POST /v1beta/models/<m>:streamGenerateContent?alt=sse`, header `x-goog-api-key`, `speechConfig.voiceConfig.prebuiltVoiceConfig.voiceName` | `inlineData` base64 PCM 24 kHz, ra theo từng đoạn | Lấy từ `usageMetadata` | TTFB 1,5–2,1 s, ~253đ/phút audio (2.5 flash) |
| `fake` | Không gọi mạng | Sinh im lặng/sóng sin, độ dài theo số ký tự, có tham số trễ giả | 0 | Dùng cho test và CI |

- Đổi engine chỉ cần sửa `config.toml`, không phải sửa code. Có thể đổi khi đang chạy, áp dụng từ lượt nói sau.
- **Dự phòng:**
  - Nếu chưa có byte đầu tiên sau `timeout_s` (mặc định 6 s), hoặc lỗi 5xx/429, thì thử lại **một lần** bằng `fallback`.
  - Nếu vẫn lỗi: phát `voice.error`, bỏ câu đó, và gửi chữ của câu xuống giao diện để người dùng vẫn đọc được.
- Key chỉ đọc qua `[tts].key_path` của config (L-42: `~/.config/shopaikey/live-assistant.key`, key riêng; không dùng key chung với AB Slides). Không bao giờ ghi key vào log hay trace.
- **Câu đệm** (GĐ3): các câu ngắn cố định như "Để mình xem…" được tổng hợp một lần rồi lưu cache trong `data/voice-cache/` (gitignore), dùng lại nhiều lần nên tốn 0đ.

## 4. Sự kiện và message

### 4.1 Trình duyệt → voice (qua transport)
| Message | Khi nào | Trường |
|---|---|---|
| binary `0x01` + PCM | Liên tục, mỗi 20 ms | — |
| `tts_state` `start` | Mẫu đầu tiên của câu ra loa | `turn`, `seg`, `t_ms` |
| `tts_state` `end` | Phát hết câu | `turn`, `seg`, `played_ms`, `t_ms` |
| `tts_state` `stopped` | Đã dừng sau `tts_stop`, hoặc bị dừng giữa chừng | `turn`, `seg`, `played_ms`, `t_ms` |
| `interrupt` | Người dùng bấm Dừng hoặc nhấn Esc | `reason` |

### 4.2 Voice → trình duyệt
| Message | Khi nào |
|---|---|
| `tts_start` / binary `0x81` TTS_OUT / `tts_end` | Audio TTS của một câu (`seg`) |
| `tts_stop {turn, reason, t_ms}` | Hủy. `reason`: `barge_in` \| `user_stop` \| `superseded` \| `error` |
| `state {state, turn, t_ms}` | Đổi trạng thái (mục 5) |
| `user_text {turn, text, final, dropped?}` | `final:false` khi có kết quả STT sớm (450 ms); `final:true` khi chốt lượt (700 ms); `dropped:true` khi kết quả bị loại |

### 4.3 Voice → orchestrator/brain (`VoiceEvent`)
| `type` | Trường | Ý nghĩa với brain |
|---|---|---|
| `user.speech_start` | `utt_id`, `t_mono_ns`, `profile_epoch` | Nếu đang ở trạng thái THINKING hoặc SPEAKING thì đây là nói chen. Voice đã tự hủy phần nói; brain nên hủy luôn request LLM đang stream |
| `user.utterance_partial` | `utt_id`, `revision`, `text`, `profile_epoch`, `t_mono_ns` | Bật mặc định từ L-17. Phát ở khoảng ngừng ≥700 ms, khi chữ khác bản trước, tối đa 4 bản mỗi lượt (L-22). Có thêm `turn`, `speech_end_ms`, `speech_end_mono_ns`. Chi tiết ở mục 10 |
| `user.transcript_preview` | `utt_id`, `revision`, `text` | Chữ STT sớm (450 ms), đã qua bộ lọc. **Chỉ để hiện tạm trên trang** (tầng /ws gửi `user_text final:false`), không gửi ra ngoài máy, không cần `speculative_stt` |
| `user.speech_resume` | `utt_id`, `revision`, `t_mono_ns` | Người dùng nói tiếp sau `speech_pause`. Brain hủy speculation của `revision` đó. Luôn phát, kể cả khi `speculative_stt = false` |
| `user.utterance` | `utt_id`, `text`, `audio_ms`, `stt_ms`, `trace_id`, `profile_epoch`, `speech_end_ms`, `speech_end_mono_ns`, `turn_final_ms`, `turn_final_mono_ns`, `from_partial_revision` | Câu người dùng đã chốt. **Chỉ phát khi có `speech_end`** và kết quả không bị loại. Mốc theo L-01: `speech_end_*` = khung có giọng cuối cùng (= lúc VAD chốt − `end_silence_ms`); `turn_final_*` = lúc VAD chốt lượt. `*_ms` là giờ Unix lấy theo `t_ms` của gói AUDIO_IN, `*_mono_ns` là đồng hồ monotonic của server. `from_partial_revision` khác null khi text final trùng partial đó (sau chuẩn hoá), tức là brain được promote speculation. T5.68 thêm trường đo (không đổi hành vi): `stt_source` (`early` = dùng lại bản STT tạm của speech_pause gần nhất; `early_short_tail` = dùng lại dù sau đó có tiếng rất ngắn, chỉ khi bật `commit_reuse_tail_voice_ms`; `full` = chạy Whisper cho cả câu lúc chốt; `given` = kết quả có sẵn, vd chốt bằng từ "xong"), `stt_wait_ms` (từ lúc chốt tới khi có kết quả STT), `stt_early_busy_at_commit` (bản tạm còn đang chạy lúc chốt), `voice_after_pause_ms` (ms có tiếng sau speech_pause gần nhất; null nếu chưa có speech_pause) |
| `user.utterance_rejected` | `utt_id`, `reason` | Chỉ để ghi log, brain không cần làm gì |
| `assistant.speech_progress` | `turn_id`, `sentence`, `text` | Một câu đã phát xong |
| `assistant.speech_done` | `SpeechResult` | Đọc hết lượt, hoặc bị cắt (`completed=false`). Khi bị cắt, brain lưu vào lịch sử chỉ phần `spoken_text` cộng chú thích "(bị ngắt)" |
| `voice.cost` | `turn_id`, `tts_request_id`, `seg`, `attempt`, `engine`, `model`, `vnd`, `cost_status` (`estimated` \| `final` \| `unknown`), `chars`, `audio_ms` | Đúng một event cho mỗi `tts_request_id`, khớp với lần `settle`/`mark_unknown`. Brain khử trùng theo `tts_request_id` |
| `voice.error` | `stage` (`stt`/`tts`/`vad`), `message` (không chứa key) | Hiện cảnh báo |

## 5. Trạng thái và nói chen
| Trạng thái | Vào khi | Ra khi |
|---|---|---|
| `idle` | Chưa có ai nói | `speech_start` → `user_speaking` |
| `user_speaking` | Người dùng đang nói | `speech_end` + kết quả hợp lệ → `thinking`; kết quả bị loại → `idle` |
| `thinking` | Chờ brain trả chữ | Câu đầu bắt đầu phát → `speaking` |
| `speaking` | Đang phát | Đọc xong → `idle` |

Tạm dừng nghe không phải một `state` riêng. Nó là `controls.listen = paused` (websocket.md mục 4.3). Khi đó voice gọi `set_listening(False)`, đặt lại VAD và bỏ câu đang nói dở.

**Nói chen:**
- Đang ở `thinking` hoặc `speaking` mà có `speech_start` thì gọi `cancel('barge_in')` cho lượt đang nói, rồi chuyển sang `user_speaking`.
- Mục tiêu GĐ3 là ≤0,5 s, tính từ lúc người dùng bắt đầu nói đến lúc loa tắt. Ước tính: VAD ~0,2 s + đường WS trên localhost + xả bộ đệm của trình duyệt (<50 ms) ≈ 0,25–0,3 s.
- **Rủi ro tiếng vọng:** nếu loa lọt vào micro thì trợ lý tự ngắt lời chính mình. Có ba lớp xử lý:
  1. Khử vọng của Firefox.
  2. Khi đang ở `speaking`, phải có tiếng liên tục ≥300 ms (thay vì 200 ms) mới tính là nói chen.
  3. `half_duplex = true`: bỏ qua VAD khi đang `speaking`, tức là tắt nói chen. Đây là phương án dự phòng nếu bài đo tiếng vọng bằng loa không đạt. Khi dùng tai nghe thì để mặc định `false`.

## 6. Đo độ trễ (tên mốc theo L-14)
- Mỗi lượt có một `trace_id`.
- Các mốc `*_ms` dùng giờ Unix theo đồng hồ **máy chủ**. Mốc do trang báo được quy về đồng hồ máy chủ bằng offset đo qua ping WS (L-14).
- Bên trong voice vẫn đo khoảng thời gian bằng `time.monotonic_ns()`. Hai đồng hồ không trừ chéo khi chưa quy đổi.
- Vị trí trong luồng mic được quy về `t_ms` của gói AUDIO_IN chứa mẫu đó.

| Mốc | Định nghĩa | Ai ghi |
|---|---|---|
| `speech_start_ms` | Khung có giọng đầu tiên = lúc VAD báo `speech_start` − `min_speech_ms` | voice |
| **`speech_end_ms`** | Khung có giọng cuối cùng = lúc VAD chốt − `end_silence_ms` (L-01) | voice |
| `turn_final_ms` | Lúc VAD chốt lượt | voice |
| `stt_done_ms`, `utterance_emitted_ms` | Xong Whisper, phát `user.utterance` | voice |
| `llm_first_text_ms` | Chữ đầu tiên của model | brain |
| `first_sentence_ready_ms` | Splitter có câu đầu | voice |
| `tts_request_ms`, `tts_api_first_byte_ms` | Gửi request TTS, nhận byte đầu từ API (nội bộ voice) | voice |
| **`tts_first_byte_ms`** | Máy chủ gửi gói TTS_OUT đầu tiên xuống trang (L-14) | voice |
| **`playback_start_ms`** | `tts_state start` của seg 0, đã quy về đồng hồ máy chủ | trang → ws |
| **`output_latency_ms`** | `AudioContext.outputLatency`, cộng phần đo một lần cho mỗi thiết bị bằng tiếng click (L-14) | trang / qa |
| `bargein_cancel_ms` | Voice gọi `cancel('barge_in')` | voice |
| `client_stopped_ms` | `tts_state stopped`, đã quy đổi | trang → ws |

| Chỉ số | Công thức | Mục tiêu |
|---|---|---|
| **Trễ câu đầu (nghiệm thu)** | `playback_start_ms + output_latency_ms − speech_end_ms` | GĐ2 ≤6 s; GĐ3 ≤3,5 s (lượt nhẹ), ≤5 s (lượt nặng) |
| Phần tai | `utterance_emitted_ms − speech_end_ms` | ≈0,7–0,8 s |
| Phần TTS | `tts_api_first_byte_ms − tts_request_ms` | ≤1,5 s |
| **Dừng khi nói chen** | `client_stopped_ms + output_latency_ms − speech_start_ms` | ≤0,5 s |

- Ghi mỗi lượt một dòng JSONL vào `data/traces/YYYY-MM-DD.jsonl` (gitignore).
- Mặc định **không ghi text** (`log_text = false`) và **không bao giờ ghi audio**.
- la-qa đọc các file này để làm bench.

## 7. Cấu hình (mục `[voice]` trong `config.toml`; la-brain giữ file và loader)
```toml
[voice]
half_duplex = true            # GĐ2 dùng loa: bật (spike mục 4); tai nghe: false
log_text = false
speculative_stt = true        # L-17 đã duyệt: partial ở khoảng ngừng ≥700 ms (mục 10)
end_of_turn_silence_ms = 5000 # L-17
max_turn_s = 0                # L-25: không giới hạn
commit_words = ["xong", "hết"]
max_partials_per_turn = 4     # L-22

[voice.vad]
threshold = 0.5
neg_threshold = 0.35
min_speech_ms = 200
min_speech_ms_while_speaking = 300
early_stt_ms = 450
settle_ms = 700               # L-22
end_silence_ms = 700
max_utterance_s = 30

[voice.stt]
model = "large-v3-turbo"
compute_type = "float16"      # "int8_float16" nếu cần nhường VRAM (1,1 GB)
beam_size = 5
language = "vi"
models_dir = "models"         # tính từ thư mục gốc repo
temperatures = [0.0]
avg_logprob_min = -1.0
compression_ratio_max = 2.4

[voice.tts]
engine = "openai"             # "openai" | "gemini" | "fake"; chủ dự án chọn sau khi nghe thử
model = "gpt-4o-mini-tts"
voice = "coral"
instructions = "Nói tiếng Việt giọng miền Bắc, tự nhiên, rõ ràng, tốc độ vừa phải."
timeout_s = 6
max_inflight = 2
first_clause_min_chars = 25
prefetch_segments = 1
hedge_first_s = [1.8, 3.0]    # L-29
hedge_rest_s = [3.0, 5.0]     # L-29
first_segment_max_chars = 60  # L-29
fallback = { engine = "openai", model = "tts-1", voice = "alloy" }
```
`initial_prompt` cho STT **không** nằm ở đây. Danh sách từ đó nằm trong hồ sơ việc (`profiles/*.md`, của la-po), và orchestrator truyền vào bằng `set_stt_prompt()`.

## 8. Cấu trúc thư mục và test
```
server/voice/
  __init__.py      # export VoiceSession, VoiceConfig, VoiceEvent
  session.py  vad.py  stt.py  speaker.py  textnorm.py  trace.py
  tts/__init__.py  tts/base.py  tts/openai.py  tts/gemini.py  tts/fake.py
  spike/           # script đo GĐ0, không import vào code chính
```
Test (pytest, không gọi API thật):
- **VAD:** phát lại luồng ghép từ `tests/fixtures/tts/`. Phải ra đủ 4/4 câu, có `speech_pause`/`speech_resume`, độ trễ nằm trong ngưỡng.
- **STT:** fixture TTS phải có WER ≤0,1 với giọng đọc chuẩn. File gây ảo giác phải bị `rejected`. Cần GPU, đánh dấu `@pytest.mark.gpu`.
- **Splitter / textnorm:** bảng ca kiểm tra (số thập phân, tên file, dấu phẩy câu đầu, markdown, `node_modules`).
- **Speaker + `fake` engine:** đúng thứ tự câu; `max_inflight` được tôn trọng; `cancel` ngừng gửi audio trong ≤20 ms và trả `spoken_text` đúng theo ack.
- **Engine thật:** chạy tay `pytest -m live_api`, mỗi engine đúng 1 câu ngắn (~5–20đ).

## 9. Điểm cần la-lead / module khác chốt
1. **T2.3 (la-frontend):** đã đối chiếu với websocket.md và theo bản đó. Còn một điểm cần chốt: `assistant_done.timing.speech_end_ms` phải là lúc người dùng **thật sự** nói xong (`vad_end − end_silence_ms`), không phải lúc VAD báo. Nếu lấy lúc VAD báo thì độ trễ đo được thấp hơn thật khoảng 0,7 s.
2. **T2.2 (la-brain):**
   - Brain nhận `user.utterance`, đẩy chữ vào `SpeechStream.feed()`.
   - Khi có `user.speech_start` lúc đang chạy thì hủy request LLM.
   - Khi bị cắt lời, chỉ lưu `spoken_text` vào lịch sử.
   - Brain cho dùng chung hàm đọc key và loader `config.toml`.
3. **Chủ dự án:** chọn engine và giọng (`[voice.tts]`). Kết quả đo tiếng vọng sẽ quyết định giá trị mặc định của `half_duplex`.

## 10. Cửa sổ 5 s và soạn sẵn (L-17, L-22), cài ở commit c9a3295
**Chốt lượt.**
- Một lượt chỉ chốt khi im lặng `end_of_turn_silence_ms` (mặc định 5000). Ngừng ngắn hơn rồi nói tiếp vẫn là cùng lượt, cùng `turn`.
- Có ba cách chốt sớm, ghi ở `user.utterance.commit_by`:
  - `key`: trang gửi `{"type": "turn_commit", "by": "key"}` khi người dùng bấm Enter hoặc Space. Tầng /ws chuyển cho `voice.on_client()`.
  - `voice_word`: "xong" / "hết" (có thể kèm "rồi") **đứng riêng ở cuối**, tức là ở đầu câu hoặc ngay sau dấu câu, ví dụ "… README. Xong." Từ này bị bỏ khỏi `text`. Còn "Hãy đọc hết." hay "Làm xong chưa?" thì **không** tính.
  - `max_len`: lượt dài quá `max_turn_s`. Mặc định là 0, tức không giới hạn (L-25); chỉ xảy ra nếu đặt giá trị > 0.
- Lượt chốt do hết 5 s thì `commit_by` là `silence`.
- `turn_final_ms` là lúc chốt, cũng là mốc tính độ trễ theo L-21. `speech_end_ms` là khung có giọng cuối cùng; khung này lấy theo VAD, không còn là lúc chốt trừ ngưỡng im lặng.

**Mốc trong mỗi khoảng ngừng:**
| Ngừng | Voice làm |
|---|---|
| 450 ms (`speech_pause`) | Chạy STT tạm. Phát `user.transcript_preview` (bridge gửi `user_text final:false`) và `user.turn_pending {turn, utt_id, revision, remaining_ms, deadline_ms}` (bridge gửi `turn_pending` xuống trang để hiện đếm ngược) |
| 700 ms (`speech_settle`) | Nếu chữ tạm khác bản partial trước (sau chuẩn hoá) và lượt chưa có quá `max_partials_per_turn` bản (4): phát `user.utterance_partial {utt_id, turn, revision, text, profile_epoch, t_mono_ns, speech_end_ms, speech_end_mono_ns}`. Voice đã tự áp cổng 700 ms, brain không cần chờ thêm |
| Nói tiếp (`speech_resume`) | Phát `user.speech_resume`; bridge gửi `turn_pending` với `remaining_ms: null` (dừng đếm ngược). Tự hủy stream soạn sẵn chưa promote |
| 5 s / gửi ngay | Phát `user.utterance`. `from_partial_revision` = revision của partial cuối **nếu** chữ chốt trùng chữ partial đó sau chuẩn hoá, ngược lại là null |

**Soạn sẵn (`speak(turn, prefetch=True, budget=None)`):**
- Khi chưa `promote()`: chỉ tổng hợp tối đa `[voice.tts].prefetch_segments` câu (mặc định 1), đệm PCM trong RAM, không gửi gì xuống trang và không đổi `state`.
- `await promote()`: gửi phần đã đệm, rồi tổng hợp tiếp; hàm trả về ngay.
- `cancel()` trước khi promote: không gửi `tts_stop`, nhưng vẫn phát `voice.cost` cho mọi request.
- `budget`: sổ riêng cho stream này, ví dụ bucket 20đ/lượt theo L-22. Không truyền thì dùng sổ chung của session.
- Mỗi session chỉ có một stream hoạt động; gọi `speak()` mới thì stream cũ bị hủy với reason `superseded`.

**Message WS mới cần la-frontend thêm vào websocket.md:**
- Trang → máy chủ: `turn_commit {by: "key"}`.
- Máy chủ → trang: `turn_pending {turn, remaining_ms, deadline_ms}`. Khi `remaining_ms` là null thì ẩn đếm ngược.

## 11. Hedge so le giữa các tầng TTS (L-29)
- Mỗi câu chạy đua giữa các tầng của chuỗi L-12 (`gpt-4o-mini-tts` → Gemini → Piper). Mỗi tầng là **một request riêng**, có `tts_request_id` riêng.
- Tầng sau bắt đầu ở các mốc sau, nếu tới lúc đó chưa có byte đầu:
  - câu 0: 1,8 s và 3,0 s (`hedge_first_s`);
  - câu ≥1: 3,0 s và 5,0 s (`hedge_rest_s`).
- Mốc tính từ lúc bắt đầu câu. Với stream soạn sẵn thì **chưa hedge cho tới khi promote**; mốc tính lại từ lúc promote.
- Nếu mọi request đang chạy đều đã lỗi (lỗi HTTP, mạng, hết `timeout_s`) thì sang tầng sau **ngay**, không chờ mốc.
- Lỗi không thử lại được (401/403), hoặc hết tiền ngày: dừng cả chuỗi.
- Request ra byte đầu trước **thắng**. Các request còn lại bị huỷ ngay:
  - nếu đã gửi: `mark_unknown` và `voice.cost {cost_status: "unknown"}`;
  - nếu chưa kịp gửi: `settle(0, "final")`.
- Lỗi sau khi đã có byte đầu thì không chuyển tầng (không ghép được hai giọng trong một câu).
- `voice.notice {code: "provider_fallback", seg, engine}`: **một lần mỗi câu**, chỉ khi tầng thắng không phải tầng đầu.
- Log: `tts hedge`, `tts huỷ bản thua` (INFO); `tts lỗi`, `tts chuyển dự phòng` (WARNING). Không có chữ, không có key.
- Câu đầu tối đa `first_segment_max_chars` = 60 ký tự. Cắt ở dấu phẩy cuối cùng trong giới hạn nếu phần trước ≥15 ký tự, nếu không thì ở ranh giới từ. Không mất chữ.

## 12. Bỏ Gemini khỏi chuỗi TTS (L-31, T4.20)
- Chuỗi mặc định và `config/config.toml`: `gpt-4o-mini-tts` → Piper. Mốc Piper: câu đầu **1,8 s theo L-32** (`hedge_first_s = [1.8]`; L-31 ban đầu là 2,5 s), câu sau 4,0 s (`hedge_rest_s = [4.0]`). Mục 11 (cuộc đua) vẫn giữ nguyên, chỉ còn 2 tầng.
- Lý do: huỷ Gemini TTS sau byte đầu bị shop tính 1.911–3.822đ mỗi lần; huỷ trước byte đầu thì 0đ (`docs/spike/voice.md` mục 10).
- Lúc khởi động, `check_tts_chain()` (được gọi trong `make_voice_factory` và `warmup`) ném `VoiceConfigError` nếu chuỗi còn `engine = "gemini"`, trừ khi đặt `[tts].allow_gemini_tts = true`.
- Code engine Gemini vẫn giữ.

## 13. Không tự dừng nghe, tự hồi phục (L-34, T5.18)
Voice **không bao giờ** tự tắt nghe. Chỉ `set_listening(False)` của tầng /ws mới tắt được (người dùng tạm dừng nghe, mất kết nối). Các lỗi đều tự hồi phục:

| Tình huống | Trước T5.18 | Bây giờ |
|---|---|---|
| Whisper lỗi (CUDA OOM, lỗi CUDA…) | Ngoại lệ bay ra `feed_mic`, lên tới vòng nhận của /ws | Bỏ lượt đó (`user.utterance_rejected {reason: 'stt_error'}`, trang nhận `user_text dropped`). Phát `voice.error {stage:'stt', code:'stt_failed', kind}` và `voice.notice {code:'stt_recovering'}`. Nạp lại model ở nền: 0 s, 5 s, rồi cứ 30 s; OOM thì lùi xuống `int8_float16`. Xong thì phát `voice.notice {code:'stt_recovered', compute_type}`. Lỗi mãi thì phát `voice.error {code:'stt_unavailable', attempt}`. Trong lúc nạp lại, mỗi lượt bị bỏ ngay, micro không bị chặn |
| Whisper treo | `feed_mic` bị chặn mãi | Hết `[voice.stt].timeout_s` (10 s) thì bỏ lượt, chuyển sang thread mới, nạp lại như trên |
| VAD lỗi | Ngoại lệ bay ra ngoài | `voice.error {stage:'vad', code:'vad_reset'}`, đặt lại VAD, nghe tiếp |
| Gửi audio xuống trang lỗi giữa câu | `done()` treo, state kẹt ở `speaking`, half-duplex câm micro mãi | Stream kết thúc với `reason='error'`, state về `idle`, micro nghe lại sau `echo_tail_ms`. Thêm chốt an toàn: stream đã xong mà state còn `speaking` thì về `idle` |
| Im lặng rất lâu | Không có giới hạn | Không có giới hạn (có test 60 s) |

Bridge gửi `notice` xuống trang cho các mã `stt_recovering` (warn), `stt_recovered` (info), `stt_unavailable` (error, ở lần thử 1 và 3). Câu chữ tạm thời nằm ở `bridge.STT_NOTICES`; la-po chốt bản cuối.

`voice.cost` (L-35): `{turn_id, tts_request_id, seg, attempt, engine, model, vnd, credit_usd, cost_status, chars, audio_ms[, billing_assumed]}`. Mỗi `tts_request_id` có **đúng một** event, kể cả bản Piper thua (0đ, `final`).

## 14. Giọng chính VieNeu trong máy (L-37, T4.40) và tín hiệu chữ gửi ra ngoài (T5.23)

**Chuỗi mặc định** (`VoiceConfig()` và `config/config.toml`):
- `vieneu_local` (VieNeu-TTS v3 Turbo, giọng `Ngọc Huyền`);
- `gpt-4o-mini-tts` coral của shop;
- Piper `vi_VN-vais1000-medium`.

Mục 12 (mốc Piper 1,8 s) không còn dùng.

**Worker** (`server/voice/vieneu_worker.py`):
- Tiến trình riêng, chạy bằng `worker_python` (venv riêng `~/.cache/la-voice-ttsr/venv-vieneu`), với `HF_HUB_OFFLINE=1`.
- Không import gì từ `server/`.
- Nghe trên Unix socket quyền 0600:
  - `worker_socket` rỗng thì dùng `$XDG_RUNTIME_DIR/live-assistant-vieneu-<pid>.sock`;
  - test và soak nên đặt đường dẫn riêng.
- Yêu cầu là 1 dòng JSON: `{"op":"synth","text","voice"}` hoặc `{"op":"health"}`.
- Khung trả về: `[loại 1B][độ dài 4B LE][dữ liệu]`.
  - `M` là meta. Worker chỉ gửi khung này khi đã tới lượt chạy GPU.
  - `A` là PCM s16le mono 24 kHz.
  - `E` là kết thúc; `X` là lỗi.
- Các câu chạy lần lượt.
- Client đóng kết nối thì worker dừng sinh tiếng.
- `--fake` chạy không cần GPU hoặc model. Chỉnh bằng biến môi trường `LA_FAKE_FIRST_DELAY`, `LA_FAKE_RTF`, `LA_FAKE_DIE_AFTER_REQUESTS`.

**Supervisor** (`tts/vieneu_local.py`, mỗi socket một supervisor trong tiến trình):
- `warmup()` khởi động worker và chờ ready (tối đa 180 s).
- Worker chết thì khởi động lại sau 1 s, rồi 5 s, rồi 30 s.
- Thiếu `worker_python` thì `state='failed'`, không thử lại.
- Tắt máy chủ (atexit) thì tắt worker.
- `health()['vieneu']` có `state` (stopped|starting|ready|restarting|failed), `pid`, `restarts`, `ready_ms`, `last_error`, `socket`.
- Worker không ready thì `status='degraded'`.
- `check_tts_chain` trả danh sách cảnh báo khi thiếu venv.

**Engine** `vieneu_local`:
- `cost_vnd` = 0, `cancel_billing='free'`.
- Worker chưa ready thì ném `TtsError(kind='unavailable')` ngay, và cuộc đua sang tầng sau ngay.

**Mốc hedge** (sửa mục 11):
- **seg 0:** tầng i+1 mở ở `hedge_first_s[i]` (`[1.0, 2.8]`). Mốc tính từ lúc tầng 0 *thật sự bắt đầu* câu, tức engine có `reports_start` nhận khung `M`, không tính thời gian xếp hàng. Engine khác tính từ lúc gửi request hoặc lúc promote.
- **seg ≥1:** lấy mốc muộn hơn trong hai mốc:
  - mốc như seg 0;
  - lúc câu trước dự kiến phát xong + `hedge_rest_s[i]` (`[-0.5, 1.5]`).
- Lúc phát xong ước từ `tts_state start/end` của trang (không có thì lấy lúc gửi `tts_start`) cộng thời lượng audio.
- Câu trước còn đang sinh thì chưa tính giờ.
- Kết quả: chỉ mở shop khi VieNeu đã chạy câu đó 1,0 s mà chưa có tiếng *và* câu trước còn dưới 0,5 s là phát xong.

**Tín hiệu cho trang** (tên đã chốt với la-frontend, websocket.md 4.10/11.1, commit 5bbdc4a của la-frontend):
- **`voice.notice`, `code='tts_text_sent'`:**
  - Phát *ngay trước* khi mở request tới engine có `sends_text_out` (openai, gemini), mỗi request một lần, kể cả khi tầng khác thắng sau đó.
  - Trường: `turn_id`, `seg`, `attempt`, `engine`, `model`, `tts_request_id`. Không kèm chữ.
  - `voice.cost` của request đó có thêm `text_sent: true`.
  - Phát qua `emit` của SpeechStream (brain/app chuyển xuống trang).
- **`voice.notice`, `code='tts_local_recovering'`** (worker chết, đang khởi động lại) và **`'tts_local_ready'`** (đã sẵn sàng lại; lần sẵn sàng đầu không báo):
  - Trường: `engine='vieneu_local'`, `restarts`, cùng `exit_code` hoặc `ready_ms`. Không có `turn_id`.
  - VoiceBridge chuyển xuống trang thành `notice {level: warn|info, code, message}`, cùng đường với notice STT.
  - Chữ đang là chữ tạm, la-po chốt ở ui-copy mục 13.

**Đo trên GPU** (`server/voice/spike/vieneu_path_bench.py`):
- Cách đo: 30 câu G2 qua supervisor → socket → SpeechStream, trang giả phát đúng thời gian thực. Tầng shop thay bằng engine canh cửa không gọi mạng. Tiền 0đ.
- Lần đo 23:20 dùng mốc cũ, cố định 1,0 s tính từ lúc gửi: canh cửa bị gọi 12 lần. Câu 2 xếp hàng sau câu 1 trong worker.
- Lần đo 23:33 dùng mốc seg ≥1 theo lúc phát: còn 1 lần (W09, câu trước ngắn).
- **Lần đo 23:37 (commit edcffee):**
  - Lần gọi shop: 0/30.
  - VieNeu thắng 30/30.
  - Byte đầu p50 0,112 s, p90 0,121 s, max 0,122 s.
  - Phát liền mạch: tổng thời gian − thời lượng audio ≤ 0,124 s (chính là byte đầu).
  - Worker sẵn sàng sau 6,3 s, VRAM worker 1.512 MiB.
  - Giết worker (SIGKILL) thì 7,6 s sau sẵn sàng lại; câu đầu sau đó có byte đầu 0,116 s.
  - Số liệu ở `data/tts-bench/vieneu-path-2337/rows.json` (cây chính).

## 15. Chọn giọng VieNeu lúc chạy (T5.24, websocket.md 11.1)

Hai hàm trên `VoiceBridge` (đối tượng voice mà app nhận từ `voice_factory`):
- **`voice_catalog() -> list[{'id', 'name'}]`**
  - Trả 25 giọng của gói vieneu 3.8.3 (`tts.vieneu_local.VOICES`), đúng thứ tự và chính tả trong `docs/spike/vieneu-voices.md`.
  - `id` = `name` = tên đúng của gói, dùng được luôn làm `voice` trong config. Ví dụ `"Ngọc Huyền"`, không phải `"ngoc_huyen"`.
  - Bí danh (vd "Minh Quân") không có trong danh sách.
  - Chuỗi TTS không có `vieneu_local` thì trả `[]`.
- **`apply_settings({'tts_voice': id | None}) -> set[str]`**
  - Đổi giọng VieNeu **của phiên này**, lưu trên engine của phiên. `cfg.tts` dùng chung giữa các phiên nên không bị sửa.
  - Áp từ câu bắt đầu tổng hợp sau lúc gọi; câu đang đọc giữ giọng cũ.
  - `None` = giọng trong config (mặc định `Ngọc Huyền`).
  - ID không có trong danh sách, hoặc chuỗi không có VieNeu, thì không áp và không có trong tập trả về. Khoá khác bị bỏ qua.
  - Không đổi giọng shop hoặc Piper dự phòng.
  - `meta`/log của câu có `voice` thực dùng.

## 16. Tắt worker VieNeu chắc chắn (T4.43)

**Lỗi RETRY1 T5.20:**
- uvicorn ≥0.29 (đang dùng 0.54) bắt SIGTERM, tắt êm, trả lại handler cũ (SIG_DFL) rồi phát lại tín hiệu.
- Tiến trình chết theo SIG_DFL, `atexit` không chạy, nên `stop_all()` không chạy.
- Worker mồ côi (cha mới là systemd) và vẫn giữ 1.512 MiB.

**Sửa:**
- **Supervisor:**
  - `start()` cài handler SIGTERM/SIGHUP ở luồng chính. warmup chạy trước `uvicorn.run`, nên uvicorn lưu handler này làm handler gốc.
  - Handler gọi `stop_all()` rồi chuyển tiếp tín hiệu, nên mã thoát vẫn là 143.
  - `stop()`: SIGTERM, chờ ≤`STOP_GRACE_S` = 3 s, rồi SIGKILL; xoá PID file và socket.
- **Worker** (`--parent-pid`, supervisor tự truyền):
  - PR_SET_PDEATHSIG = SIGTERM.
  - Một luồng kiểm mỗi 0,5 s: PID cha đổi, hoặc socket bị xoá hay bị thay (khác inode), thì thoát.
  - Nhận SIGTERM thì xoá socket của mình rồi thoát ngay.
  - Chỉ xoá đường dẫn cũ nếu đó là Unix socket của cùng user.
  - Giọng lạ thì dùng `Ngọc Huyền`, không chết lặp.
- **PID file** `<socket>.pid` (0600, JSON `{pid, parent, socket, started}`). Trước mỗi lần mở worker, `cleanup_stale()`:
  - giết worker cũ của cùng socket;
  - giết worker mồ côi có PID file trong `$XDG_RUNTIME_DIR` mà cha đã chết;
  - xoá socket mặc định `live-assistant-vieneu-<pid>.sock` của máy chủ đã chết.
- Chỉ giết tiến trình đúng uid và có `vieneu_worker.py` (kể cả qua wrapper `exec`) với đúng `--socket`. Không đụng worker của máy chủ khác còn sống.
- `health()['vieneu']` có thêm `pidfile`. Worker chết thì log 10 dòng cuối.

**Đo trên GPU** (`server/voice/spike/worker_shutdown_bench.py`, worker thật, 23/10 00:37):
- SIGTERM máy chủ: GPU trống sau 0,48 s.
- SIGKILL máy chủ: GPU trống sau 0,23 s.
- Khởi động lại nhanh 3 lần (SIGTERM rồi mở ngay): tối đa **1** worker trên GPU.
- Số liệu ở `data/tts-bench/t4.43-shutdown-0037.json`.
- Test offline với worker `--fake`: 11 test (SIGTERM/SIGKILL ≤5 s, không bao giờ 2 worker, dọn worker cũ, không giết tiến trình lạ, không xoá file không phải socket, SIGKILL khi worker treo).

**T4.93 — tầng shop bị từ chối** (key đổi nhóm, model không có trong nhóm):
- Shop trả lỗi HTTP (401/403/400/5xx), hoặc 200 nhưng là JSON lỗi, **trước byte đầu** thì `voice.cost` ghi `vnd=0`, `cost_status='final'`, `rejected=true`, kèm `status`. Ledger không giữ giá đủ như khi huỷ giữa chừng.
- Treo hoặc huỷ sau khi đã gửi vẫn tính như cũ (`cancel_billing='full'`).
- Lỗi không thử lại được (401/403) chỉ bỏ các tầng gửi chữ ra ngoài (`sends_text_out`). VieNeu và Piper trong máy vẫn được thử, và được thử ngay khi các tầng đang chạy đều đã lỗi.
- `tts_text_sent` vẫn phát như trước, vì chữ đã rời máy.
- Thử 1 request coral thật (cần GO): `server/voice/spike/coral_probe.py --max-run-vnd 2`.

**T4.93b — giá coral với key nhóm Claude Code Max (TẠM):**
- Trong `/pricing` (a42d372c), gpt-4o-mini-tts chỉ có ở nhóm `cheap` (hệ số 1,2): 0,72 / 14,4 USD mỗi triệu token, đúng hằng số đang dùng.
- Key `live-assistant.key` đã sang `claude_code_max` (hệ số 2). Shop vẫn phục vụ coral nhưng tính khoảng 1,4 lần ước tính cũ: 1,937đ cho 1,25 s, đo 23/10 09:07.
- Giả thuyết khớp nhất là shop tính theo hệ số nhóm của key. Với hệ số 2 thì ra khoảng 19 token audio/giây; với 1,2 thì phải tới 32 token/giây, không hợp lý.
- `cost_vnd` của openai nhân `SHOP_GROUP_FACTOR = 2/1,2` và tính cả chữ `instructions` vào token chữ vào. Ước tính cho lần đo trên là 2,389đ, không thấp hơn thực tế.
- Áp dụng cho cả giá đủ khi huỷ và mức trần giữ chỗ. Chờ đối soát ở lần đo H rồi chốt.

**T5.48 — mốc trang thật sự im sau `tts_stop`** (chỉ khi trang mở với `?do_noi_chen=1`):
- App quy đổi các mốc trang sang giờ máy chủ (offset ping/pong), rồi gọi `voice.on_client({'type': 'tts_stop_timing', 'turn', 'seg', 'reason', 'rx_ms', 'stopped_sent_ms', 'silent_ms', 'audible_silent_ms', 'silent_method', 'output_latency_ms'})`.
- `SpeechStream.timing` ghi `client_stop_rx_ms`, `client_stopped_sent_ms`, `client_silent_ms`, `client_audible_silent_ms`, `client_silent_method`. Chỉ lấy giá trị đầu tiên của lượt, chỉ nhận số hữu hạn.
- Trace VAD có thêm mốc `tts_stop_timing`, chỉ chứa số, không chứa chữ.
- Tên trường chốt với la-frontend.

## 17. Nghe thử giọng (T5.93, L-53)

`await VoiceBridge.preview_voice(voice, text) -> dict` (app gọi khi nhận WS `tts_preview {voice, text}`; câu `text` cố định trong ui-copy; `voice` là id trong `voice_catalog()` hoặc `null` = giọng hiện tại của phiên):

- Chỉ VieNeu trong máy, **0đ**: dùng bản `VieneuLocalTts` riêng với giọng `voice`, **không** có tầng shop/Piper dự phòng, không xin ngân sách, không gửi `voice.cost`/`voice.notice` cho brain. Giọng đã chọn của phiên không đổi.
- Chỉ khi phiên `idle` (không đang nói, không chờ trả lời, người dùng không đang nói); tối đa 1 lần mỗi 3 s (`PREVIEW_MIN_INTERVAL_S`), tính từ lần được nhận.
- Lượt dùng số từ `hooks.next_turn()`. Audio đi như lượt thường (`TTS_OUT` theo turn); mọi tin điều khiển của lượt (`tts_start`, `tts_end`, …) có thêm `preview: true`. State đi qua `speaking` rồi về `idle` như lượt trả lời, để half_duplex vẫn chặn micro.
- Lúc chờ byte đầu, state vẫn là `idle`, micro vẫn nghe. Nếu có `speech_start` trong lúc này, voice hủy preview (`cancel('barge_in')`). Byte đến sau đó không xuống trang, state không chuyển sang `speaking` (review M1 của la-brain, main d054151).
- Tin `state` của lượt preview (`speaking`, rồi `idle`) có thêm `preview: true`. Trang không đổi trạng thái xử lý hay lượt hiện tại theo tin này, vì đây không phải câu trả lời. Tin `state` của lượt thường không có trường này.
- `set_listening(False)` (app gọi khi Dừng phiên và khi trang mất kết nối) hủy preview đang chờ hoặc đang phát (`cancel('user_stop')`). PCM của preview bị chặn ngay lúc gọi. Bridge có `cancel_preview(reason='user_stop') -> bool` để app gọi trực tiếp. Câu trả lời thường không bị ảnh hưởng.
- Trả `{'ok': True, 'turn', 'voice'}` hoặc `{'ok': False, 'code'}`, code: `bad_voice` (không có trong `voice_catalog()`), `bad_text` (rỗng hoặc > 200 ký tự), `no_local_tts`, `busy`, `rate_limited`, `tts_local_unavailable` (worker VieNeu chưa sẵn sàng; không rơi sang dịch vụ ngoài), `no_turn`.
- Dừng nghe thử: `interrupt` như lượt thường.

## 18. "Voice sẵn sàng" cho đo và A/B (T5.70, la-lead 18:31)

Viết cho runner T5.70 của la-brain (`la-brain-t5.70-runner`, mốc `7e198f8`: `t570_controller` chỉ cho GET `/ready` và `/health`). Mục này **không đổi** hành vi `/ready` cho người dùng.

**Hai mức sẵn sàng:**

| Mức | Ở đâu | Đúng khi | Dùng cho |
|---|---|---|---|
| `ready` | `GET /ready` → 200, `server/app/ws.py`; `health()['ready']` | `status` là `ready` **hoặc `degraded`** | người dùng: vẫn nói được bằng tầng sau (shop, Piper) |
| đo được | `measure_ready(GET /health)` → `(True, [])`, `server/voice/health.py` | mọi điều kiện dưới | runner đo/A-B: đường nói phải là VieNeu trong máy |

**`measure_ready(h)` đúng khi đủ cả:**
1. `h['status'] == 'ready'`, không phải `degraded`/`loading`/`cold`/`error`.
2. `models.whisper`, `models.silero`, `models.vieneu` đều `'loaded'`. Chuỗi TTS không có VieNeu (`vieneu: 'not_used'`) thì không đo.
3. Whisper đã làm nóng: `warmup.whisper_text_ok is True`. `warmup()` nạp model, chạy 2 lần câu mẫu `tests/fixtures/tts/…Kore__s0.mp3`, ghi `whisper_load_ms`, `whisper_warm_ms`, `whisper_after_warm_ms`.
4. Worker VieNeu: `vieneu.state == 'ready'` và có `pid`. Worker in dòng `{"ready": true}` sau khi nạp model và mở socket; **không** tự chạy câu nóng. Theo T5.58, câu đầu khi lạnh chỉ chậm hơn ấm ≤ 15 ms, GPU nghỉ ≥ 60 s chậm thêm ~20 ms (`docs/spike/t5.58-first-audio.md`). Runner nên cho mỗi nhánh A/B một lượt mồi không tính, hoặc ghi rõ lượt đầu là lạnh.
5. Có GPU và VRAM còn ≥ `MIN_FREE_VRAM_MIB` (500 MiB).
6. `problems` rỗng.

Trả `(False, [mã…])` với mã ổn định: `status_<status>`, `<model>_<giá trị>`, `whisper_not_warmed`, `vieneu_worker_<state>`, `vieneu_pid_invalid`, `no_gpu`, `low_vram`, `problems`, `health_invalid`. Thiếu trường hoặc sai kiểu đều tính là chưa sẵn sàng (fail-closed).

**Tín hiệu và thời gian chờ:**
- Khởi động: `make_voice_factory()` → `preload()` → `warmup()` **chặn** trước khi uvicorn nhận kết nối. Whisper và Silero nạp không có hạn riêng. Worker VieNeu được `wait_ready(180)` (`READY_TIMEOUT_S`). `bin/live-assistant` chờ `/ready` tối đa 180 s (`CHO_S`, đổi bằng `--wait`).
- Runner nên chờ `GET /ready` 200 trong ≤ 180 s, rồi đọc `GET /health` và gọi `measure_ready`. Không đạt thì chờ thêm tối đa 30 s, đọc lại mỗi 1 s: worker có thể đang `restarting`, tự dậy trong vài giây. Hết hạn thì **dừng, không đo**.
- Trong lúc đo, worker có thể chết rồi dậy lại (`tts_local_unavailable` / `tts_local_ready`, mục 14). Runner kiểm lại `measure_ready` trước mỗi cặp A/B.

**Phải fail-closed (không bắt đầu, hoặc dừng trước cặp kế tiếp):**
- `measure_ready` trả `False`, gồm `degraded` vì worker VieNeu chưa sẵn sàng. Đo lúc này thì câu nói rơi sang shop: **tốn tiền và sai số đo**.
- `GET /health` lỗi, hết hạn, hoặc JSON không phải dict.
- Chuỗi TTS có Gemini: `check_tts_chain` ném lỗi ngay khi khởi động (mục 12).
- Một lượt đo có `tts_by_engine` khác `vieneu_local` hoặc có `voice.notice tts_fallback`: lượt đó không hợp lệ. Nên dừng cả lần chạy, vì nhiều khả năng worker đã hỏng.

**Không thuộc mục này:** khoá API của brain/shop (L-42/L-43) và cổng drain của runner (`server/brain/T5.70-RUNNER.md`).

**Khớp với runner la-brain `a5bf606` (`server/brain/t570_startup.py`, `t570_entrypoint.py`):**
- `prepare_real_voice` đúng thứ tự của voice: socket riêng trong `runtime_dir`; kiểm `health._state['status'] == 'cold'` (không dùng lại process đã nạp); `preload(cfg)` chặn; `make_voice_factory(cfg, load_models=False, engine=lambda: make_engine(cfg.tts, key_provider=key_reader))`; `close()` chỉ dừng supervisor của lần khởi động này (không `stop_all()`).
- Cổng kiểm sẵn sàng phải dùng `measure_ready(voice_health())`, không chỉ `ready is True`. Ở `t570_entrypoint.py:144` (sau startup) và `:180` (sau khi server chạy), `ready is True` vẫn đúng khi `degraded` vì worker VieNeu chưa sẵn sàng. Khi đó câu nói đi shop: tốn tiền và sai số đo.
- `VoiceReady.readiness` nên lưu kết quả `measure_ready` (ok + mã lý do) cùng `status`/`models`. Không lưu `problems` nguyên văn, vì có thể chứa đường dẫn hoặc thông báo lỗi.
- Key shop của tầng dự phòng: `OpenAiTts` gọi `key_provider()` ở mỗi request và chỉ đặt vào header `Authorization`. Lỗi `TtsError` chỉ ghi model, mã HTTP và loại lỗi. `PinnedKey` ném mã lỗi (`key_file_invalid`, `key_changed`…), không có nội dung key.
