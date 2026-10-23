# server/app: tầng /ws (la-frontend sở hữu, quyết định L-02)

Máy chủ FastAPI chỉ nghe ở `127.0.0.1`. Nó phục vụ trang `web/` và endpoint `/ws` theo `docs/contracts/websocket.md`.
Giao diện với voice và brain nằm ở mục 11 của file đó.

## Chạy cho chủ dự án (T4.8)
```bash
bin/live-assistant            # khởi động máy chủ, chờ GET /ready, kiểm CSP, mở Firefox thường tới http://127.0.0.1:8770/
bin/live-assistant --fake     # thử không tốn tiền, không cần GPU
```
- Máy chủ chạy tới khi bấm Ctrl+C trong terminal đó. Log ghi ở `data/logs/server-YYYY-MM-DD.log` (đã gitignore, không có key).
- Đã có máy chủ sẵn sàng ở cổng đó thì script chỉ mở trình duyệt. Cổng bị chương trình khác chiếm thì script dừng.
- `/ready` trả 200 khi voice đã nạp và làm nóng (kể cả `degraded`). Mỗi phản hồi HTTP có CSP `default-src 'none'; script-src 'self'; connect-src 'self' ws://127.0.0.1:{port}…`: trang không tải gì từ bên ngoài.

## Chạy nền và lối tắt trên menu (GĐ4, T5.10). CHƯA cài: chờ chủ dự án duyệt GĐ4
Hai file nằm trong repo, chưa được chép vào hệ thống:
- `ops/live-assistant.service`: systemd `--user`. Chạy `bin/live-assistant --service --config config/config.toml` ở foreground (exec thẳng máy chủ), chỉ 127.0.0.1:8770, log vào `data/logs/server-YYYY-MM-DD.log`.
  - `Restart=on-failure`, nghỉ 5 s giữa các lần; tối đa 5 lần trong 5 phút.
  - Không thử lại khi lỗi cấu hình (mã 2) hoặc cổng đã bị chiếm (mã 3). Lỗi tạm như chưa có mạng để lấy bảng giá (mã 75) thì thử lại.
  - Chạy theo phiên đồ hoạ (`graphical-session.target`): thoát phiên thì dừng theo.
- `ops/live-assistant.desktop`: mục "Live Assistant" trên menu ứng dụng, gọi `bin/live-assistant --open`.
  - Máy chủ đang chạy: mở trang trong Firefox thường (thêm tab).
  - Chưa chạy, mà service đã cài: nhờ systemd khởi động, chờ `/ready`, rồi mới mở.
  - Còn lại: hiện thông báo GNOME hướng dẫn cách chạy.

Kiểm tra (không cài gì):
```bash
systemd-analyze --user verify ops/live-assistant.service    # không in gì là đạt
desktop-file-validate ops/live-assistant.desktop
```

**Cài** (chủ dự án tự chạy sau khi duyệt GĐ4):
```bash
cd ~/work/live-assistant
systemctl --user link "$PWD/ops/live-assistant.service"      # tạo liên kết, không chép
systemctl --user daemon-reload
systemctl --user enable --now live-assistant.service          # chạy ngay và tự chạy mỗi lần đăng nhập
systemctl --user status live-assistant.service                # xem trạng thái; log ở data/logs/
install -m 644 ops/live-assistant.desktop ~/.local/share/applications/live-assistant.desktop
```
Sau khi cài, mở "Live Assistant" từ menu ứng dụng là vào trang. Phím tắt GNOME (mục dưới) vẫn dùng như cũ.

**Gỡ:**
```bash
systemctl --user disable --now live-assistant.service
systemctl --user daemon-reload
rm -f ~/.local/share/applications/live-assistant.desktop
```
`disable` gỡ luôn liên kết do `link` tạo. Token phím tắt ở `~/.config/live-assistant/` vẫn giữ; muốn xoá hẳn thì xoá thư mục đó.

**Chạy tay vẫn được:** khi service đang chạy, `bin/live-assistant` chỉ mở trình duyệt. Khi service đang tắt, nó tự chạy máy chủ ở foreground như trước.

## Phím tắt GNOME (T5.4)
`bin/la-ctl` gửi lệnh tới máy chủ đang chạy. Ở trang, kết quả hiện giống như bấm nút (`controls`, `by: "shortcut"`).
```bash
bin/la-ctl listen toggle      # Tạm dừng nghe / Tiếp tục nghe   (pause | resume cũng được)
bin/la-ctl vision toggle      # Tạm dừng nhìn / Tiếp tục nhìn
bin/la-ctl rechoose           # trang nhắc bấm "Chọn lại cửa sổ" (hộp thoại chia sẻ cần bạn bấm, phím tắt không mở thay được)
bin/la-ctl --notify listen toggle   # như trên, kèm thông báo GNOME (dùng khi gán phím)
```
- **Token:** lần đầu chạy, máy chủ tạo `~/.config/live-assistant/control-token` (thư mục 700, file 600). `la-ctl` đọc file này và gửi bằng header `X-LA-Control-Token`. Không ai in token ra. File có quyền lỏng hơn 600 thì máy chủ tắt điều khiển và `la-ctl` từ chối chạy.
- **Chặn trình duyệt:** request có `Origin` hoặc `Sec-Fetch-Site` bị từ chối (403), kể cả khi token đúng; `Host` phải đúng `127.0.0.1:<port>`. Nhờ vậy trang web lạ đang mở trong Firefox không gửi lệnh vào máy chủ được.
- Phiên đã dừng (L-10) thì phím tắt không bật lại nghe được: bấm "Bắt đầu" trên trang.

### Cho chủ dự án: gán 3 phím tắt (để la-po đưa vào user-guide)
Cần làm một lần, sau khi đã chạy `bin/live-assistant` ít nhất một lần (lần chạy đó tạo token cho phím tắt).

**Cách 1: bằng Cài đặt GNOME** (GNOME 46). Làm 3 lần, mỗi lần một dòng trong bảng:
1. Mở **Cài đặt** → **Bàn phím** → **Xem và tuỳ chỉnh phím tắt** → **Phím tắt tự tạo** → bấm **+**.
2. Điền **Tên** và **Lệnh** theo bảng, bấm **Đặt phím tắt…**, nhấn tổ hợp phím, rồi bấm **Thêm**.

| Tên | Lệnh | Phím gợi ý |
|---|---|---|
| Live Assistant: nghe | `/home/duckcy/work/live-assistant/bin/la-ctl --notify listen toggle` | Super+Alt+L |
| Live Assistant: nhìn | `/home/duckcy/work/live-assistant/bin/la-ctl --notify vision toggle` | Super+Alt+V |
| Live Assistant: chọn lại cửa sổ | `/home/duckcy/work/live-assistant/bin/la-ctl --notify rechoose` | Super+Alt+R |

Nếu GNOME báo phím đã được dùng, chọn tổ hợp khác. Đừng ghi đè phím có sẵn.

**Kiểm thử:** mở Live Assistant, bấm **Bắt đầu**, rồi nhấn Super+Alt+L.
- Góc màn hình hiện thông báo "Nghe: đã tạm dừng", và trên trang dòng **Nghe** đổi thành "Đã tạm dừng nghe".
- Nhấn lại thì về "Đang nghe".

**Mỗi phím làm gì:**
- **Nghe:** tạm dừng hoặc tiếp tục nghe.
- **Nhìn:** tạm dừng hoặc tiếp tục nhìn (cần đang chia sẻ cửa sổ).
- **Chọn lại cửa sổ:** trang nhắc bạn bấm nút "Chọn lại cửa sổ". Firefox bắt buộc bạn tự bấm để chọn cửa sổ, nên phím tắt không mở hộp thoại thay được.
- Phím tắt **không** bật lại được phiên đã dừng. Muốn tiếp tục thì bấm **Bắt đầu** trên trang.

**Khi phím không chạy:** thông báo GNOME cho biết lý do.
| Thông báo | Cách xử lý |
|---|---|
| "Live Assistant chưa chạy ở 127.0.0.1:8770." | Chạy `bin/live-assistant` |
| "Chưa có token…" | Chạy Live Assistant ít nhất một lần |
| "Chưa có trang Live Assistant nào đang mở." | Mở trang trong Firefox |
| "Phiên đã dừng…" | Bấm **Bắt đầu** trên trang |

**Cách 2: bằng lệnh** (cho người quen terminal), xem đoạn dưới.

**Gán phím bằng lệnh** (chủ dự án tự chạy; agent không tự gán). Ví dụ: Super+Alt+L nghe, Super+Alt+V nhìn, Super+Alt+R chọn lại cửa sổ. Trước khi gán, kiểm phím chưa bị dùng:
```bash
gsettings list-recursively | grep -iE "<Super><Alt>(l|v|r)'" || echo "chưa dùng"
```
Đoạn sau **thêm** 3 phím vào danh sách phím tự tạo, không xoá phím bạn đã có:
```bash
LA=/home/duckcy/work/live-assistant/bin/la-ctl
BASE=/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings
SCHEMA=org.gnome.settings-daemon.plugins.media-keys
dat_phim() {  # $1 = id, $2 = tên, $3 = lệnh, $4 = phím
  local path="$BASE/$1/"
  gsettings set "$SCHEMA.custom-keybinding:$path" name "$2"
  gsettings set "$SCHEMA.custom-keybinding:$path" command "$3"
  gsettings set "$SCHEMA.custom-keybinding:$path" binding "$4"
  python3 - "$path" <<'PY'
import ast, subprocess, sys
schema = "org.gnome.settings-daemon.plugins.media-keys"
cur = subprocess.run(["gsettings", "get", schema, "custom-keybindings"], capture_output=True, text=True).stdout.strip()
ds = [] if cur.startswith("@as") else ast.literal_eval(cur)
if sys.argv[1] not in ds:
    ds.append(sys.argv[1])
    subprocess.run(["gsettings", "set", schema, "custom-keybindings", str(ds)], check=True)
PY
}
dat_phim la-listen   "Live Assistant: nghe"          "$LA --notify listen toggle" "<Super><Alt>l"
dat_phim la-vision   "Live Assistant: nhìn"          "$LA --notify vision toggle" "<Super><Alt>v"
dat_phim la-rechoose "Live Assistant: chọn lại cửa sổ" "$LA --notify rechoose"    "<Super><Alt>r"
```
Gỡ: vào Cài đặt → Bàn phím → Phím tắt tự tạo, xoá 3 mục "Live Assistant". Hoặc đặt lại danh sách `custom-keybindings` mà không có 3 đường dẫn `la-*`.

## Bài đo M1–M4 của la-voice (T5.2, `docs/spike/full-duplex-plan.md`), 0đ
```bash
# Điều kiện A (loa + AEC Firefox) hoặc C (tai nghe): full-duplex, TTS đọc file mẫu g2, brain giả, ghi trace VAD (chỉ có số)
bin/live-assistant --config config/config.toml --brain fake --tts fixture \
  --voice-set half_duplex=false --voice-set 'vad_trace_path="data/traces/duplex-A.jsonl"'
# Điều kiện B (đối chứng, tắt AEC/NS/AGC): như trên, đổi tên trace, rồi mở trang với ?aec=0
#   http://127.0.0.1:8770/?aec=0
```
- Trợ lý đọc liên tục bằng cách gõ câu hỏi (FakeBrain trả 3 câu, `fixture` phát lần lượt các file `tests/fixtures/tts/g2`).
- M3 cần `log_text`: thêm `--voice-set log_text=true`. Câu đọc là câu mẫu.
- Không đổi mặc định: `config/config.toml` vẫn là `half_duplex = true` khi dùng loa (L-09). Ô "Tôi đang dùng tai nghe" trên trang chuyển full-duplex cho phiên đó.
- Test offline cho đường này: `server/app/tests/test_duplex_m.py` (bridge thật + `fixture` + FakeBrain + `vad_trace_path`; nói chen bằng giọng mẫu, `tts_stop` khoảng 500 ms sau khi bắt đầu nói, đã gồm `min_speech_ms_while_speaking`).

## Chạy (L-24)
```bash
cd ~/work/live-assistant          # hoặc worktree la-frontend
.venv/bin/pip install -r server/app/requirements.txt                     # lần đầu
.venv/bin/python -m server.app --config config/config.toml               # module thật (mặc định)
.venv/bin/python -m server.app --config config/config.toml --fake        # voice + brain giả: không API, không GPU
.venv/bin/python -m server.app --config config/config.toml --brain fake --tts fake   # Whisper/VAD thật, còn lại giả
```
Mở `http://127.0.0.1:8770/` trong Firefox.
- `[app]`: `host` (chỉ được là `127.0.0.1`), `port` (8770), `idle_timeout_s`, `session_ttl_s`, `control_token_path` (mặc định `~/.config/live-assistant/control-token`).
- `[app].inhibit` (L-34, T5.17): giữ máy thức trong lúc có phiên bật, dừng phiên thì bỏ.
  - `"suspend"` (**mặc định**, phương án b): chỉ chặn máy tự ngủ; màn hình vẫn tự khoá được.
  - `"idle+suspend"` (phương án a): chặn cả tự khoá màn hình do không dùng. Chủ dự án chưa chọn phương án này.
  - `false`: tắt.
  - Dùng `gnome-session-inhibit`, không có thì `systemd-inhibit`. Màn hình khoá mà GNOME ngắt chia sẻ cửa sổ thì trang nhắc bấm "Chọn lại cửa sổ"; phiên (nghe) vẫn chạy.
- Tắt (T4.45): `bin/live-assistant` chạy máy chủ trong nhóm tiến trình riêng (`setsid`). Ctrl+C, TERM, hoặc máy chủ tự thoát: gửi TERM cho cả nhóm (máy chủ, worker VieNeu, tiến trình chặn ngủ), chờ `LA_STOP_WAIT` giây (mặc định 10) rồi KILL phần còn lại, nên không để worker mồ côi giữ GPU. Chạy bằng systemd (`--service`) thì `KillMode=control-group` dọn cả cgroup, `TimeoutStopSec=20`.
- `[app].settings_path` (T5.24): file cài đặt chạy, mặc định `data/settings.json` (quyền 0600). Trang đổi giọng đọc, chế độ giữ máy thức và lệnh nói ở mục "Cài đặt"; config.toml vẫn là mặc định, "Về mặc định" xoá phần ghi đè. Hợp đồng: websocket.md mục 4.17.
- `[app].inhibit_test_cmd` (chỉ để test): danh sách lệnh giả thay `gnome-session-inhibit`/`systemd-inhibit`, để smoke đổi chế độ giữ máy thức mà không chặn ngủ máy thật.
- `[app].max_edge` (T4.73): cạnh dài tối đa của khung gửi lên, số nguyên 640–1456, mặc định `1280`; trang lấy từ `welcome.frame.max_edge`, URL `?canh_dai=` để đo đối chứng. 1456 vừa khít mức Standard của Haiku 4.5: ảnh 16:9 1456×819 = 1560 token (⌈w/28⌉×⌈h/28⌉), so với 1280×720 = 1196 token (khoảng +1,2đ mỗi ảnh). Chưa bật; xem docs/spike/t4.62-viewer-kich-thuoc.md.
- `[app].jpeg_quality` (T4.39): chất lượng JPEG của khung gửi lên, 0.5–1.0, mặc định `0.9`; trang lấy từ `welcome.frame.jpeg_quality`. Token ảnh tính theo số điểm ảnh, không theo độ nén, nên nén mạnh hơn không rẻ hơn mà chỉ làm chữ mờ. URL `?jpeg=0.7` để đo đối chứng.
- `[voice]` và `[tts]`: đọc bằng `VoiceConfig.from_toml`, gồm cả `end_of_turn_silence_ms` (L-17) và `half_duplex` (nếu `true` thì trang không hứa "bạn có thể nói chen").
- `[app].privacy_llm`, `[app].privacy_tts`: tên nơi nhận dữ liệu hiện ở màn hình đầu (ui-copy mục 1). Không ghi thì máy chủ tự suy ra từ cấu hình.
- Voice thật cần venv có `faster-whisper` cùng thư viện CUDA (`nvidia-cublas-cu12`, `nvidia-cudnn-cu12`). Thiếu thì máy chủ báo lỗi rõ ràng và gợi ý dùng `--voice fake`.
- Brain thật: `RuntimeFactory.load(config)` của la-brain, chạy một lần lúc khởi động (nạp config + bảng giá công khai, không dùng key). Lỗi cấu hình hay không tải được bảng giá thì máy chủ dừng, báo rõ lý do, không mở phiên trả tiền.

## Test
```bash
.venv/bin/python -m pytest server/app/tests -q     # 79 test, ~40 s: server uvicorn thật + client websockets
node --test web/tests/*.test.mjs                   # 22 unit test JS (codec khớp Python, đồng hồ, backoff, khung, resampler)
node web/tests/smoke-ws-firefox.mjs                # Firefox 153 headless ↔ /ws ↔ voice/brain giả, 61 kiểm tra (gồm câu chữ ui-copy, tai nghe, dừng loa, phím tắt, tự quan sát, ghi nhớ), ~70 s
node web/tests/smoke-firefox.mjs                   # prototype T1.4 (không /ws), 10 kiểm tra
```
`server/app/tests/test_voice_that.py` chạy **voice thật qua `server/voice/bridge.py`**: VAD Silero thật trên fixture giọng TTS, STT theo kịch bản, TTS giả, không cần GPU. Test tự bỏ qua nếu thiếu `faster-whisper` hoặc `ffmpeg`. Không test nào gọi API thật, dùng màn hình/micro thật hay phát ra loa.

## Các file
| File | Việc |
|---|---|
| `protocol.py` | Mã hoá và giải mã frame binary (`<BBHId`, `<HHHBBI`, `<IHH`), giới hạn, mã đóng kết nối |
| `ws.py` | `create_app()`, `Hub`: kiểm `Origin`, bắt tay `hello`/`welcome`, vòng nhận, 4001/4003/4008, giữ phiên 10 phút, ping/pong có `server_rx_ms`/`server_tx_ms` |
| `session.py` | `AppSession`: `controls`, phiên (L-10), `ClockSync` (quy giờ trang về giờ máy chủ, L-14), `Frame` (epoch, `last_confirmed_mono`, L-13), `turn_timing`, `frame_request`; `Conn` có một hàng đợi gửi, ghi mốc `tts_first_byte_ms` |
| `wiring.py` | Chọn voice/brain thật hay giả |
| `control.py` | `POST /control` cho phím tắt (T5.4): token file 600, chặn `Origin`/`Sec-Fetch-Site`, kiểm `Host`, `hmac.compare_digest` |
| `fakes.py` | `FakeVoice` (cư xử như bridge: VAD theo năng lượng, cửa sổ chốt lượt L-17, `turn_commit`, TTS sóng sin 24 kHz), `FakeBrain` |
| `__main__.py` | `python -m server.app` (L-24) |

## Mốc thời gian (L-14, đồng hồ máy chủ)
- Mọi `t_ms` từ trang (AUDIO_IN, FRAME_IN, `tts_state`) được quy về giờ máy chủ bằng offset đo qua ping trước khi chuyển cho voice/brain.
- `ctx.turn_timing(turn)` trả về: `speech_end_ms`, `turn_final_ms` (từ `user.utterance`), `tts_first_byte_ms` (lúc ghi gói TTS_OUT đầu xuống socket), `playback_start_ms` (`tts_state start` seg 0), `output_latency_ms`, `client_stopped_ms`.
- Số đo khi chạy test với voice giả: nói chen thì tầng /ws gửi `tts_stop` sau 2–5 ms (chưa tính thời gian VAD). Qua bridge với VAD thật và TTS giả: `playback_start − turn_final` khoảng 290 ms.

## Log từng lượt cho QA (T5.50)
Mỗi tin `assistant_done` và `cost` brain gửi trang thì tầng /ws ghi thêm **một dòng JSON** vào `data/logs/turns-<YYYY-MM-DD>.jsonl`:
- ngày theo giờ máy lúc ghi; file quyền 0600, thư mục 0700; chỉ append;
- đổi thư mục bằng `[app].turn_log_dir`, đặt `""` để tắt; test mặc định không ghi.

Ghi sau khi đã giao tin cho trang (`AppSession.send`), kể cả lúc trang đang mất kết nối. Ghi lỗi thì chỉ có một dòng cảnh báo trong log máy chủ; tin gửi trang không đổi.

**Không ghi** chữ của người dùng hay trợ lý (`text`, `assistant_text`, `user_text`), không ghi ảnh. `assistant_done` chỉ lấy các khoá liệt kê dưới đây.

Mọi khoá ở mức trên cùng, không lồng trong `event`:

| Khoá | Có ở | Ý nghĩa |
|---|---|---|
| `v` | mọi dòng | phiên bản schema, hiện là `1` |
| `at_ms` | mọi dòng | lúc ghi dòng, epoch ms đồng hồ máy chủ (`time.time()*1000`) |
| `session_id` | mọi dòng | id phiên máy chủ (`welcome.session_id`) |
| `type` | mọi dòng | `assistant_done` hoặc `cost` |
| `turn` | mọi dòng | `assistant_done.turn`; với `cost` là `cost.last.turn`, `null` nếu tin cost không có `last` |
| `model`, `with_frame`, `interrupted`, `reason`, `answered_by`, `sentences_total`, `sentences_played`, `deferred`, `failed_segs` | `assistant_done` | chép từ tin; khoá tin không có thì `null` |
| `timing` | `assistant_done` | nguyên `assistant_done.timing` của brain (`speech_end_ms`, `turn_final_ms`, `stt_done_ms`, `llm_first_text_ms`, `playback_start_ms`, …) |
| `cost` | `cost` | nguyên tin `cost` (websocket.md mục 4.8: `session`, `today`, `day_cap`, `last`, `credit_to_vnd`, …), bỏ `type` và `rows` |
| `cost_rows_n` | `cost` có `rows` | số dòng `rows` (chỉ tin cost lúc nối lại có `rows`; các dòng này đã ghi ở lượt của chúng) |
| `acceptance` | mọi dòng | T5.83: nhãn thẻ G2 máy chủ đã chụp vào lượt lúc `user.speech_start` (websocket.md mục 4.20), đúng 6 khoá `{run_id, kind, card_id, auxiliary_id, card_attempt_id, marker_id}`, hoặc `null` = UNMARKED. Dòng `cost` muộn lấy cùng bản chụp của lượt; dòng có `turn` null luôn `null`. `v` vẫn là `1` |
| `turn_timing` | khi `turn` là số | `ctx.turn_timing(turn)` của tầng /ws lúc ghi: `speech_end_ms`, `turn_final_ms`, `tts_first_byte_ms`, `playback_start_ms`, `output_latency_ms`, `client_stopped_ms`, và các `client_*` của T5.48 nếu có. Mốc đến sau lúc ghi thì nằm ở dòng `cost` muộn hơn của cùng lượt. T5.76, riêng dòng `assistant_done`: `frame_fresh` (`true` = trang gửi khung mới, `false` = trang xác nhận khung cũ bằng `frame_unchanged`) và `frame_age_ms` (lúc trả lời − lúc trang chụp khung `captured_ms`; thiếu thì lúc máy chủ nhận). Lấy từ lần trả lời cho LẦN XIN `frame_request` lý do `user_spoke` CUỐI CÙNG của đúng lượt (bản final, hoặc bản soạn được promote); lần xin cuối hết giờ (brain không có ảnh) thì `null`. Mỗi lần xin được gắn lượt lúc xin: tham số `turn` của `ctx.request_frame`, không có thì lượt mới nhất (lượt được cấp lúc `user.speech_start`). Không có thì `null` |

Một lượt thường có một dòng `assistant_done` và nhiều dòng `cost`:
- brain gửi cost chưa xong, rồi cập nhật đè khi tiền TTS về muộn;
- nhiều dòng cost trong lượt là cập nhật của cùng một lượt, không phải lượt mới. Upsert theo (`session_id`, `turn`) và lấy dòng cost cuối.

Số NaN/inf thay bằng `null`.

## Log sức khoẻ cho dùng nhiều ngày (T5.56, GĐ4)
Tầng /ws ghi sự kiện vào `data/logs/health-<YYYY-MM-DD>.jsonl`, cùng cách ghi với `turns` (`server/app/jsonl_log.py`):
- quyền 0600, chỉ append;
- đổi thư mục bằng `[app].health_log_dir`, đặt `""` để tắt; test mặc định không ghi.

Mỗi dòng có `{"v": 1, "at_ms", "event", "pid", "run_id", …}`. Không ghi chữ hội thoại, ảnh hay nội dung lỗi.
- `run_id` (T5.61): định danh một lần chạy máy chủ (12 ký tự hex). pid có thể dùng lại sau khi khởi động lại máy.

| `event` | Trường thêm | Khi nào |
|---|---|---|
| `server_start` | `commit`, `port`, `boot_id` (`/proc/sys/kernel/random/boot_id`, null nếu đọc không được), `heartbeat_s` | lifespan khởi động |
| `heartbeat` | `uptime_s`, `sessions_active`, `ws_connected` | mỗi `[app]`/`AppConfig.health_heartbeat_s` (mặc định 60 s; thực tế 60–65 s vì theo vòng poll_health 5 s) |
| `server_stop` | `uptime_s` | lifespan dừng sạch. Thiếu dòng này trước `server_start` kế tiếp là khởi động lại không sạch |
| `ws_connect` | `session_id`, `session_active`, `reason: "resume_expired"` nếu trang xin nối lại phiên đã hết hạn | kết nối mới |
| `ws_reconnect` | `session_id`, `session_active` | nối lại đúng phiên cũ (`hello.resume`) |
| `ws_disconnect` | `session_id`, `reason` (`client`, `idle`, `replaced`, `shutdown`, `error`), `code`, `connected_s` | mất kết nối |
| `session_start` | `session_id`, `by` (`button`, `hotkey`, `hello`) | phiên chuyển sang bật |
| `session_stop` | `session_id`, `by` (gồm `voice`, `page_reload`), `active_s` | phiên dừng |
| `session_resume` | `session_id` | nối lại khi phiên vẫn đang bật |
| `session_expired` | `session_id`, `was_active`, `active_s` | phiên mất kết nối quá `session_ttl_s` bị dọn |
| `inhibit_on` / `inhibit_off` | `mode` | tiến trình giữ máy thức bật/tắt thật |
| `budget_80` / `budget_100` | `session_id` | notice của brain; mỗi mức một lần mỗi ngày cho mỗi phiên |
| `app_error` | `where` (`message`, `health_poll`), `error` (tên class), `session_id` nếu có | lỗi không bắt được ở tầng app |

Tổng hợp theo ngày (chỉ đọc):
```bash
.venv/bin/python -m server.app.health_report                       # hôm nay
.venv/bin/python -m server.app.health_report --day 2026-10-23 --day 2026-10-24 --json
```
Báo cáo (T5.61) đọc **mọi** file `health-*.jsonl` trong thư mục, dựng một dòng thời gian, rồi cắt theo 00:00 giờ máy:
- phiên và lần chạy qua nửa đêm được tách đúng phần của mỗi ngày, không cộng trùng;
- lần chạy không có `server_stop` được so với `server_start` đầu tiên sau sự kiện cuối của nó: cùng `boot_id` là `crash` (tiến trình chết), khác là `reboot` (máy khởi động lại/mất điện), thiếu `boot_id` (log cũ) là `unclean`. Lúc chết ước tính bằng sự kiện cuối, sai số tối đa một nhịp. Không suy theo cổng: máy chủ chạy song song còn heartbeat thì không bị cắt;
- `still_running` chỉ đếm lần chạy có sự kiện cuối cách lúc báo cáo ≤ 2 nhịp; quá thì `stale_runs` (không coi là còn sống);
- `heartbeat_gaps`: hai sự kiện liên tiếp của cùng lần chạy cách nhau > 2 nhịp (máy ngủ, treo);
- dòng sai kiểu (`v` không phải số nguyên 1, `at_ms` không hữu hạn, …) bị bỏ và đếm ở `bad_lines`; trường định danh sai kiểu thành null.

Các số trong báo cáo:
- số lần khởi động, dừng sạch, khởi động lại không sạch (tách tiến trình chết / máy khởi động lại), giờ máy chủ chạy;
- số kết nối mới, nối lại, và lý do mất kết nối;
- số phiên và tổng giờ phiên BẬT trong ngày (không phải giờ dùng thật; phiên của lần chạy đã chết tính tới sự kiện cuối, đánh dấu `cut`);
- lỗi app theo chỗ và loại, giữ máy thức, mức tiền.

Vòng `poll_health` giờ bắt lỗi từng vòng: ghi `app_error` rồi chạy tiếp, không dừng hẳn.

## Nhật ký dùng thử (T5.65, GĐ4)
Chủ dự án tự bấm trong khung "Nhật ký dùng thử" (bật ở Cài đặt): Bắt đầu dùng thật / Nghỉ, +1 lần cứu tay theo loại, hôm nay chưa phải cứu tay (đã kiểm), ghi sự cố.
- Máy chủ ghi `data/logs/trial-<YYYY-MM-DD>.jsonl` (0600, append; `[app].trial_log_dir`, `""` để tắt).
- Mỗi dòng có thêm `profile`, `vision` và `session_active` lúc bấm, kèm `session_id` để ghép với turns/health.
- Chỉ lưu chữ người dùng gõ trong khung, không lưu chữ hội thoại.
- `health_report --day D` thêm dòng "dùng thật (người dùng ghi)": phút dùng thật không trùng, số lần cứu tay (khởi động lại tay / can thiệp khác), "0, đã kiểm" hoặc "chưa ghi (không coi là 0)", số sự cố.
- Schema: websocket.md mục 4.19.
