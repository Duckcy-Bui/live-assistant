# Nhận dạng qua cáp USB cho app Android (L-61)

la-voice, 24/10/2026. Thiết kế trước khi code (la-lead 10:44). Chưa chạy trên máy, chưa có số đo.

## 1. Mục tiêu và phạm vi

- Theo L-61: khi điện thoại cắm laptop, âm micro đi qua cáp (`adb reverse`) tới Whisper large-v3-turbo trên PC. Không cắm thì dùng Google trên máy như hiện nay.
- Trang Android hiện rõ đường đang dùng. Nhãn theo câu PO chốt (`ac13f66`, android-ui-copy mục 3.1/4): **"Qua máy tính (cần cắm cáp)"** và **"Trên điện thoại"**. Nhãn phải theo đường nhận giọng **thật** đang chạy, không theo lựa chọn.
- Nghiệm thu A4: WER ≤ 10% chấm ở đường cáp, âm từ micro A06, bộ 30 câu / 379 từ. Đường Google ghi số riêng, không chặn. Không dùng số WER PC cũ thay cho số đo qua cáp.
- Ngoài phạm vi: mạng ngoài (Tailscale), STT qua shop, nói chen khi trợ lý đang đọc.

## 2. Tóm tắt thiết kế

```
A06: micro (AudioRecord 16 kHz) ──WS──▶ 127.0.0.1:8771 (trên điện thoại)
                                         │  adb reverse tcp:8771 tcp:8771 (cáp USB)
PC:                                      ▼
     máy chủ Live Assistant (MỘT tiến trình, một Whisper trên GPU)
       ├─ 127.0.0.1:8770  /ws, /control, trang web   (KHÔNG mở qua cáp)
       └─ 127.0.0.1:8771  /stt  (chỉ nhận dạng: VAD Silero + Whisper + L-17)
                          ◀── partial / pending / final (chữ của lượt)
```

- **Một tiến trình GPU.** `/stt` chạy trong chính tiến trình máy chủ hiện có, dùng chung model Whisper đã nạp (`stt.get_model`, một luồng nhận dạng). Không tách tiến trình riêng: tiến trình thứ hai sẽ nạp thêm một bản Whisper (khoảng 2,2 GB) trên card 6 GB đang có Whisper và VieNeu.
- **Cổng riêng 8771, không dùng 8770.** `adb reverse tcp:8770` sẽ mở cả `/ws`, `/control` và trang web cho mọi app trên điện thoại, trong khi kiểm Origin ở `/ws` không chặn được app native (app tự đặt được header). Cổng 8771 chỉ có `/stt`, nên qua cáp chỉ lộ đúng một endpoint có token.
- **Dùng lại `VoiceSession` của `server/voice`**: VAD Silero, Whisper, luật L-17 (im `end_of_turn_silence_ms`, lời chốt "xong/hết"), prompt theo hồ sơ, lọc ảo giác. Không TTS (engine rỗng), không ghi trace VAD, không log chữ hay âm.
- **Android**: client WebSocket viết thuần Kotlin (không thêm thư viện), tự phát hiện có cáp hay không, mất cáp thì rơi về Google trên máy.

## 3. Phía PC

### 3.1 Vị trí code

| Phần | File | Người làm |
|---|---|---|
| Endpoint `/stt` (ASGI), giao thức, token, giới hạn | `server/voice/usb_stt.py` (mới) | la-voice |
| Test endpoint (STT/VAD giả, không GPU) | `server/voice/tests/test_usb_stt.py` | la-voice |
| Mở cổng 8771 trong tiến trình máy chủ: `start_usb_stt(...)` trong lifespan của `create_app`, dừng khi tắt; khoá cấu hình `[usb_stt] enabled, port` | `server/app/ws.py`, `server/app/__main__.py` | la-frontend (L-02), khoảng 10 dòng |
| Script nối cáp | `android/tools/cap-noi.sh` (mới) | la-voice |

`usb_stt.py` cung cấp `async def start_usb_stt(voice_cfg, port=8771, token_path=...) -> Stopper`. Hàm này dựng một app Starlette nhỏ chỉ có `/stt`, chạy `uvicorn.Server(host="127.0.0.1", port=8771)` như một task trong cùng event loop, và trả hàm dừng. Mặc định **tắt** (`enabled = false`); chỉ bật khi chủ dự án dùng chế độ cáp.

### 3.2 Phiên nhận dạng

- Mỗi kết nối tạo một `VoiceSession` với `engine` rỗng (không TTS), `send_audio` không làm gì, `vad_trace_path = None`, `log_text = False`.
- `half_duplex` ở phía PC **tắt**. Điện thoại tự ngừng gửi âm khi trợ lý đang đọc (mục 5.3), nên PC không cần biết trạng thái loa.
- Chữ chỉ đi qua socket về điện thoại. Không ghi file, không log nội dung. Log chỉ có số: thời lượng âm, số lượt, mã lỗi.
- Một kết nối một lúc. Kết nối thứ hai bị đóng với mã `4409 busy`.
- Dùng chung luồng Whisper với trang PC. Nếu trang PC và điện thoại cùng nghe, các lần nhận dạng xếp hàng. Không khuyến nghị dùng cả hai cùng lúc; không chặn bằng code ở bản đầu.

## 4. Giao thức `/stt` v1

### 4.1 Bắt tay

- `GET ws://127.0.0.1:8771/stt`.
- Header bắt buộc: `X-LA-STT-Token: <token>`.
- Từ chối nếu:
  - có header `Origin` hoặc `Sec-Fetch-Site` (chặn trang web trong trình duyệt trên PC);
  - `Host` khác `127.0.0.1:8771`;
  - thiếu token hoặc token sai (so bằng `hmac.compare_digest`).
- Từ chối trước khi `accept`: trả HTTP 403, không nói lý do chi tiết, không đưa token vào log.

### 4.2 Điện thoại gửi

| Khung | Nội dung |
|---|---|
| binary | PCM s16le, 16 kHz, mono; 20–250 ms mỗi khung: 640–8000 byte, số byte chẵn (khung ngắn hơn bị từ chối) |
| `{"type":"hello","proto":1,"profile":"chung","client":"a3/<ver>"}` | khung đầu tiên, bắt buộc. `profile` chọn prompt Whisper theo hồ sơ (`profiles/manifest.toml`) |
| `{"type":"listen","on":false}` | ngừng nghe (tạm dừng, hoặc trợ lý bắt đầu đọc); bỏ đoạn đang dở như `set_listening(False)` |
| `{"type":"listen","on":true}` | nghe lại |
| `{"type":"commit"}` | chốt lượt ngay (nút Gửi), như `commit(by='key')` |
| `{"type":"profile","profile":"code"}` | đổi prompt theo hồ sơ |
| `{"type":"ping"}` | giữ kết nối khi không gửi âm (trợ lý đang đọc); gửi mỗi 10 s |
| `{"type":"bye"}` | đóng |

### 4.3 PC gửi

| Khung | Lấy từ |
|---|---|
| `{"type":"ready","proto":1,"model":"large-v3-turbo","silence_ms":5000,"commit_words":["xong","hết"]}` | sau `hello` hợp lệ |
| `{"type":"speech","turn":n}` | `user.speech_start` |
| `{"type":"partial","turn":n,"text":"…"}` | `user.transcript_preview` |
| `{"type":"pending","turn":n,"remaining_ms":…}` | `user.turn_pending`; `remaining_ms: null` khi `user.speech_resume` |
| `{"type":"final","turn":n,"text":"…","by":"silence"\|"word"\|"key","stt_ms":…}` | `user.utterance` |
| `{"type":"rejected","turn":n,"reason":"…"}` | `user.utterance_rejected` |
| `{"type":"notice","code":"stt_recovering"\|"stt_unavailable"\|"vad_reset"}` | `voice.notice` / `voice.error` |

Mốc thời gian trong khung là đồng hồ PC, chỉ để log. Độ trễ của lượt **đo bằng đồng hồ điện thoại**: từ lúc gửi khung âm cuối của câu tới lúc nhận `final`. Không trộn đồng hồ PC và A06 (theo câu chốt của PO).

### 4.4 Giới hạn và mã đóng

- Khung binary ngoài 640–8000 byte hoặc số byte lẻ, khung text lớn hơn 4096 byte UTF-8, hoặc khung đầu không phải `hello` với `proto` là số nguyên 1: đóng `4400 bad_frame`.
- Âm vào nhanh hơn 2 lần thời gian thực, hoặc quá 1000 khung, trong 10 s: đóng `4429 too_fast` (điện thoại gửi theo nhịp micro, không phải file).
- Không có khung nào trong 30 s: đóng `4408 idle`.
- `4409 busy` (đã có kết nối khác), `4503 stt_unavailable` (Whisper chưa nạp hoặc lỗi), `1001` khi máy chủ tắt.

## 5. Phía Android

### 5.1 Lớp mới trong gói `vn.live.assistant.giong` (la-voice)

- `KetNoiCap`: client WebSocket thuần Kotlin trên `java.net.Socket` tới `127.0.0.1:8771` (RFC 6455: bắt tay, khung có mask, ping/pong, close). Không thêm thư viện.
- `PhienNgheCap`: `AudioRecord` 16 kHz mono (`VOICE_RECOGNITION`), gửi khung 40 ms. Nhận `final` thì gọi `guiLuot(Luot(text, by, 1))`. Luật L-17 do PC làm, nên không gộp đoạn ở điện thoại.
- `NguonNghe`: interface chung cho `PhienNghe` (Google) và `PhienNgheCap`: `batDau`, `dung`, `tamDung`, `tiepTuc`, `datDangDoc`, `trangThai`.
- `ChonDuongNghe`: chọn đường và rơi về (mục 5.2), báo `DuongNghe.CAP` / `DuongNghe.MAY` để trang hiện nhãn.
- Test JVM: server WS giả viết bằng Kotlin trên `ServerSocket` loopback, `HenGioGia`, micro giả. Không cần máy.

### 5.2 Phát hiện cáp và rơi về

1. Khi bắt đầu phiên: thử kết nối `127.0.0.1:8771`, chờ tối đa 500 ms, gửi `hello`, chờ `ready` tối đa 1 s.
   - Được: dùng đường cáp, nhãn "Qua máy tính (cần cắm cáp)".
   - Không được (từ chối kết nối, hết hạn, 403, `4503`): dùng Google trên máy, nhãn "Trên điện thoại".
2. Đang ở đường cáp mà mất kết nối (rút cáp, máy chủ tắt): đổi ngay sang Google. Lượt đang dở bị bỏ, và trang báo vì sao (câu do PO chốt).
3. Đang ở đường điện thoại: cứ 10 s thử lại cáp, chỉ khi không có lượt đang dở. Có cáp thì đổi sang đường cáp ở lần nghe kế tiếp.
4. Khoá `KhoaNhanDang.CHUNG` vẫn giữ trong suốt phiên, kể cả ở đường cáp. Màn A2 vẫn không chạy chồng.

### 5.3 Trợ lý đang đọc (half_duplex)

Giống `PhienNghe`: khi `datDangDoc(true)`, điện thoại gửi `listen:false` và ngừng gửi âm. Đọc xong thì chờ 300 ms (`echo_tail_ms`) rồi `listen:true` và gửi âm lại. Đường cáp không thêm nói chen.

### 5.4 Quyền và cấu hình app (la-frontend, cần lead duyệt)

- `android.permission.INTERNET`: Android bắt buộc cho mọi socket, kể cả tới 127.0.0.1. App hiện **chưa có** quyền này.
- `network_security_config`: chỉ cho cleartext tới `127.0.0.1`. Không mở cleartext cho tên miền khác.
- Không cần quyền mới cho USB: `adb reverse` do PC thiết lập.

## 6. Bảo mật

| Rủi ro | Cách chặn |
|---|---|
| App khác trên điện thoại kết nối `127.0.0.1:8771` khi đang `adb reverse` | Token bắt buộc. Token chỉ nằm trong thư mục riêng của app (`files/stt-usb.token`); app khác không đọc được. |
| App khác dùng cáp vào `/ws`, `/control` | Chỉ reverse cổng 8771; cổng 8771 chỉ có `/stt`. |
| Trang web trên PC (trình duyệt) kết nối `/stt` | Từ chối mọi yêu cầu có `Origin` / `Sec-Fetch-Site`; trang không đặt được header token. |
| Máy khác trong mạng | Máy chủ chỉ nghe 127.0.0.1 (giữ nguyên quy tắc). |
| Lộ token | File token trên PC `~/.config/live-assistant/stt-usb.token`: thư mục 700, file 600, `O_NOFOLLOW` (như token `/control`). Không in, không log, không đưa vào đối số dòng lệnh. |
| Lộ chữ/âm | Không lưu âm, không log chữ, ở cả hai phía. Chữ chỉ đi qua socket. |
| Kết nối chiếm tài nguyên | Một kết nối, giới hạn khung và nhịp âm, hạn im 30 s (mục 4.4). |

**Giao token cho điện thoại** (`android/tools/cap-noi.sh`):

1. Kiểm đúng 1 máy `device`, máy chủ PC đang chạy và `/stt` đã bật (`GET http://127.0.0.1:8770/health`).
2. `adb reverse tcp:8771 tcp:8771`.
3. Chép token qua stdin, không qua đối số:
   `adb shell run-as vn.live.assistant sh -c 'umask 077; cat > files/stt-usb.token' < ~/.config/live-assistant/stt-usb.token`
4. In "Đã nối cáp", không in token.

`run-as` chỉ chạy với bản debug (`debuggable`). Bản phát hành cần cách khác (vd. ghép cặp bằng mã hiện trên trang PC); để sau.

Gỡ: `adb reverse --remove tcp:8771`. Rút cáp thì reverse tự mất.

## 7. Đo và nghiệm thu

1. **CPU, không máy**: test `/stt` với STT/VAD giả (bắt tay, token, Origin, giới hạn, ánh xạ sự kiện, L-17 bằng đồng hồ giả); test JVM `KetNoiCap` / `PhienNgheCap` / `ChonDuongNghe` với server WS giả.
2. **GPU một lần (có GO)**: client Python giả lập điện thoại, đẩy bộ câu tổng hợp `tests/fixtures/tts` qua `/stt` theo nhịp thời gian thực; kỳ vọng WER gần số Whisper đã đo (0,161 không prompt / 0,135 có prompt trên 32 câu).
3. **A06 qua cáp (có lượt máy)**: nút thử trên màn A2 đẩy cùng bộ câu từ file qua đường cáp, để so ngay với Google (0,3555). Sau đó chủ dự án đọc bộ nghiệm thu 30 câu / 379 từ qua micro A06 ở đường cáp: WER ≤ 10%.
4. Độ trễ đo bằng đồng hồ điện thoại (mục 4.3).
5. Thử rút cáp giữa phiên: trang đổi nhãn sang "Trên điện thoại", phiên không treo, khoá nhận dạng không kẹt.

## 8. Câu hỏi cho lead

1. Duyệt thêm quyền `INTERNET` cùng `network_security_config` chỉ cho `127.0.0.1`. Shop của brain cũng cần INTERNET, nên có thể gộp vào một lần duyệt.
2. Duyệt cổng 8771 và cách giao token qua `adb shell run-as` (chỉ bản debug).
3. la-frontend thêm hook `start_usb_stt` vào lifespan của `server/app` (mặc định tắt), và phần trang: nhãn đường, `DieuPhien` dùng `NguonNghe`.
