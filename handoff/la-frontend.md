# Bàn giao la-frontend

Cập nhật: 2026-10-23 12:43:12 +0700

## Đang làm
T5.56 xong `d557703` trên la-frontend (từ main 5b051af): health-<ngày>.jsonl + `python -m server.app.health_report`. Schema ở server/app/README.md. Test: `pytest server/app/tests/test_health_log.py` (3, TestClient không cổng). Chờ lead review/gộp.

T5.54 xong `60d7ce2` (test_turn_log_qa, parser QA không diagnostics), chờ lead gộp; la-qa đã nhận, giữ TIMES như cũ. Không làm dở việc nào.

Không làm dở việc nào. T5.44/T5.48/T5.49/T5.50/T5.51 đã gộp main (5d03f8b, lead 12:31, kèm voice 37e1da4/91ea3e2). Nhánh la-frontend = main; bản cũ ở backup/la-frontend-truoc-g2. Đang chờ G2: máy yên (không GPU/8770/API/Firefox/test nặng). Worktree .worktrees/la-frontend-g2-batch còn giữ (có symlink .venv), xoá khi lead cho.

T5.50 (lead 12:18, gấp): XONG `b9320ae` trên nhánh RIÊNG `la-frontend-t5.50` (worktree .worktrees/la-frontend-t5.50, từ main 7e3b415). Log JSONL data/logs/turns-<ngày>.jsonl; schema ở server/app/README.md. Test `pytest server/app/tests/test_turn_log.py` (4, không cổng). Chờ lead review/gộp.

T5.49 (lead 12:17): phần app/trang xong `c9610be` + `26cef6d` trên la-frontend (ngưỡng ±0,02 như voice 37e1da4; websocket.md 4.18; pytest test_mic_level 4). Còn: câu chữ la-po (nháp ở web/mic-level.js); thử với VoiceBridge thật khi máy được dùng.

T5.48 (lead 12:12): XONG phần trang/app `43d7a10`. `?do_noi_chen=1` → sau tts_stop trang gửi `tts_stop_timing` (websocket.md 4.12); máy chủ quy giờ, ghi mốc client_stop_rx_ms/client_silent_ms/client_audible_silent_ms, log `tts_stop_timing {...}`, chuyển voice.on_client. Tên chốt với la-voice + la-qa. Test: `node --test web/tests/*.test.mjs` (62), `pytest server/app/tests/test_do_noi_chen.py` (3, không cổng). Chưa thử Firefox thật (máy yên vì G2).

T5.44 (lead 11:14): cảnh báo trần tiền ngày + model đang dùng + tiền hôm nay. Code xong, WIP `9c6ea23` + ui-copy 20 `e87957a` (nhánh la-frontend).
- Trang: `#den-tran-tien` (cảnh báo cố định, câu ui-copy 16), `#den-model` (model lượt thường theo cài đặt máy chủ; lượt vừa rồi khác thì ghi thêm), tiền hôm nay đã có ở `#den-chi-phi`. Logic thuần ở `web/canh-bao-tien.js`.
- FakeBrain: gõ `giả lập gần trần` / `giả lập hết tiền` / `giả lập đặt lại tiền`; chạm trần thì câu báo 0đ vẫn có tiếng (L-47).
- Đã chạy: `node --test web/tests/*.test.mjs` 58 pass; `pytest server/app/tests/test_tran_tien.py` 1 pass.
- CHƯA chạy (la-lead 11:18: G2 đang chạy, cấm Firefox/smoke/test nặng/GPU/8770): `CUDA_VISIBLE_DEVICES= node web/tests/smoke-ws-firefox.mjs` (đã thêm 6 kiểm tra T5.44), smoke-a11y, cả bộ `pytest server/app/tests`. Bước tiếp: khi lead báo G2 xong thì chạy ba bộ đó, sửa nếu trượt, gửi hash cuối cho lead (pane w1:pH). Câu chữ la-po đã chốt ở ui-copy 20 (981c78d), đã áp.

Việc chờ cũ: ĐANG CHỜ (lead 00:31): khi la-voice báo xong T4.43 và GPU trống → nhắn lead TRƯỚC khi bật server → thử Cài đặt với VoiceBridge thật: voice_catalog thật (25 giọng, id có dấu), đổi giọng, áp từ câu sau (applied=now). Tới lúc đó không GPU/8770/model. Đã gộp vào main: d54b912 (bcc8070), T4.45 `0cf50b1` (95e669e).

Mới nhất (nhánh la-frontend, chờ lead gộp sau soak T5.20 ~00:50): `cd4af5d` T5.25 (câu chữ phần mình theo bảng 316fb2a; dòng la-brain/la-voice lead chuyển), `2a33474` T5.26 câu chữ ui-copy 17, `9dd3ba2` khớp hook voice 7a389ee (id giọng có dấu, [] = ẩn ô chọn; chưa thử VoiceBridge thật), `d54b912` epoch ghi nhớ lấy từ memory_result.state (T5.11 4c00717). Việc sau soak: thử Cài đặt với VoiceBridge thật + brain thật.

T5.26 (kiểm micro/loa): `32c4e71` (web/device-check.js, mục #kiem-tb, g2-05.md bước 3b); câu chữ chờ la-po. GPU/8770 đang cấm theo lead 23:43 (la-qa soak ~65 phút): chỉ test offline, pytest thì CUDA_VISIBLE_DEVICES= và bỏ test_voice_that.

T5.24 (trang Cài đặt): xong phần mình `9eb5cb8` (server/app/settings.py, web/settings.js, websocket.md 4.17; hook tuỳ chọn voice.voice_catalog/apply_settings, brain.apply_settings chờ la-voice/la-brain). `8e52b5c` câu chữ ui-copy 13–14. `5bbdc4a` tts_text_sent (cost.last) + notice tts_local_*. Test: pytest 91, unit 35, smoke-ws 88 (dùng settings_path tạm + inhibit_test_cmd), smoke-firefox 12.

Không làm dở việc nào. Mới nhất (nhánh la-frontend, sau main cc4fe83):
- `4bb92b0` ui-copy mục 8 bản d6b4647 (web/observe-copy.js).
- `02d1157` ui-copy mục 11/12; tin `keep_awake` (websocket.md 4.16; Inhibitor chỉ active khi tiến trình chặn sống sau 0,3 s, có khoá); L-36/T4.33 (bỏ "Đang nghĩ kỹ…", notice thinking_deep/llm_drain_incomplete); selector bảng tiền cho QA T5.20: `#bt-bang tr[data-session][data-turn][data-trang-thai]`, `td[data-cot]`, `window.__laTien()`.
- `0a4d2ac` T4.39 `[app].jpeg_quality` mặc định 0.9 → welcome.frame → trang; `?jpeg=0.7` đo đối chứng. Nằm ở nhánh riêng `la-frontend-t4.39` (lead gộp riêng sau khi đo cùng T4.38); `la-frontend` KHÔNG chứa commit này.
- T5.12 v2 đã trong main; chỉ còn thử nối khi la-brain có T5.11 thật.
- `2654680` websocket 4.8/4.9 theo T5.15 (credit = đồng / credit_to_vnd); `f3940e2` voice.cost muộn sau Dừng phiên vẫn tới brain; `ce2f456` T5.21 (docs/spike/g2-05.md, web/cursor-check.js, nút Kiểm con trỏ, nguồn giả `?con_tro=0`). Chờ la-po chốt câu chữ kiểm con trỏ; thử portal thật trong buổi G2.
- Ghi chú QA: emulation.setNetworkConditions offline KHÔNG cắt WS 127.0.0.1; ngắt thật bằng restart server hoặc kill -STOP >15 s rồi -CONT. Tab nền thật: browsingContext.create+activate → visibilityState hidden.
- Chờ la-po duyệt câu ngoài ui-copy: gợi ý chế độ suspend "Ngăn máy tự ngủ do không dùng; màn hình vẫn có thể tự khóa. Bấm Dừng phiên để bỏ chặn."
- Test: `.venv/bin/python -m pytest -q server/app/tests` (86; test_brain_that/test_voice_that chập chờn khi máy tải cao), `node --test web/tests/*.test.mjs` (27), `node web/tests/smoke-ws-firefox.mjs` (79, cổng 8774, inhibit=false).

Cũ hơn:
T5.12 (giao diện ghi nhớ): xong theo nháp contract `websocket.md` 4.15 (`a2f40b7`), code `bd2f84b`. Chờ la-brain (T5.11) xác nhận tên message/trường; nếu đổi thì sửa `web/memory.js`, `server/app/session.py` (`_memory_invalid`, `MEMORY_TYPES`) và FakeBrain `_mem`.

T5.10 xong (`6dfbdd2`, chưa cài: ops/live-assistant.service, ops/live-assistant.desktop, bin/live-assistant --service|--open; hướng dẫn cài/gỡ ở server/app/README.md). Chờ lead review và gộp: T5.8 `239a27b` (/control chặn symlink token, 400 cho target/action không phải chuỗi; test la-qa 48/48); T5.6 phần app/web `81a88b7` + `be24519` (tự quan sát theo websocket.md 4.14, la-brain đã xác nhận; mặc định tắt). Tất cả offline (L-31).

Trước đó:
T5.4 (phím tắt GNOME): xong phần mình, chờ review, commit `d225bdc`; thêm `63927e0` (FakeVoice.finish_control cho la-brain T5.1).
- `POST /control` (server/app/control.py): token `~/.config/live-assistant/control-token` (600/700, tạo lần đầu chạy thật), header `X-LA-Control-Token`, `hmac.compare_digest`; chặn `Origin`/`Sec-Fetch-Site` (403), `Host` khác 127.0.0.1:port (403), thiếu token 401, sai 403, chưa cấu hình 503, lệnh sai 400, không có trang/phiên dừng/chưa chia sẻ 409.
- `bin/la-ctl listen|vision toggle|pause|resume`, `bin/la-ctl rechoose`, `--notify`. Lệnh → `controls by:"shortcut"`; rechoose → `rechoose_request` (trang nhắc + làm nổi nút).
- Hướng dẫn gán phím (gsettings, thêm vào danh sách không xoá phím cũ) trong server/app/README.md. Chưa gán phím nào trên máy.

Trước đó:
T5.2 (GĐ3, nói chen): xong phần mình, chờ review, commit `2df8553`.
- Ô "Tôi đang dùng tai nghe" (mặc định tắt, không lưu qua lần tải trang) → `audio_device {headphones}`; máy chủ đặt `half_duplex = cấu_hình AND NOT tai nghe`, gọi `voice.set_half_duplex`, xác nhận bằng `audio_device {headphones, half_duplex, barge_in}`. Hợp đồng ở websocket.md mục 4.12.
- `tts_stop` → trang dừng mọi nguồn âm và luôn gửi `tts_state stopped` (chưa kịp kêu thì played_ms 0). Smoke đo được <1 ms phía JS.
- Bài đo M1–M4: `bin/live-assistant --config config/config.toml --brain fake --tts fixture --voice-set half_duplex=false --voice-set 'vad_trace_path="data/traces/duplex-A.jsonl"'` (README server/app). Test offline `server/app/tests/test_duplex_m.py`.

Trước đó:
T4.8 (giao diện theo `docs/spec/ui-copy.md` + `bin/live-assistant`). Phần của mình đã xong, chờ review. Nhánh `la-frontend`, commit `7a473ba` (T4.8 chính ở `9167032`; wiring brain thật ở `7a473ba`; đã merge main `a70e458`). T4.3 đã gộp vào main (`c754076`).

## Xong đến đâu
- **Trang**:
  - Phần "Trước khi bắt đầu": hướng dẫn, phạm vi, riêng tư với tên nơi nhận dữ liệu lấy từ `welcome.privacy`.
  - Thanh trạng thái có nhãn: Hệ thống (health), Kết nối, Nghe, Nhìn ("Đang nhìn: tên cửa sổ", tên chỉ hiện trên trang), Xử lý, Chi phí.
  - Câu chữ ui-copy cho: đếm ngược "Đang chờ bạn nói tiếp — còn N giây.", "Đã gửi câu hỏi.", "Đang nghĩ kỹ…", "Lượt này dùng model nhanh dự phòng.", soạn nền (drafting/limit), "Đang trả lời — bạn có thể nói chen." (chỉ khi `features.barge_in`), "Đã hủy câu trả lời", "Đã dừng phiên. Bật lại bằng nút hoặc phím tắt.".
  - Nút: "Hủy câu trả lời" (Esc), "Gửi ngay", "Chọn lại cửa sổ".
  - Bảng câu chữ theo `notice.code`: tts_fallback, tts_fallback_local, tts_failed, budget_*, stt_dropped, slow, no_current_frame…
  - Enter/Space chỉ gửi khi có lượt đang chờ.
- **Server**:
  - `GET /ready` (200 khi voice đã sẵn sàng, kể cả degraded; 503 khi chưa) và `GET /health`.
  - Đẩy `health` xuống trang khi đổi. `welcome` có thêm `health`, `features.barge_in` (= not half_duplex), `privacy`.
  - CSP chặt trên mọi phản hồi HTTP.
  - `voice.notice provider_fallback` → `notice tts_fallback(_local)`; `voice.error stage=tts` → `notice tts_failed`.
  - `tts_state` được chuyển cho cả brain (L-25).
  - L-26: `request_frame` trả khung khi `unchanged` hợp lệ (đã làm mới `last_confirmed_mono`), trả None khi tạm dừng nhìn.
- **bin/live-assistant**: khởi động `server.app --config config/config.toml` (hoặc `--fake`), ghi log vào `data/logs/`, chờ `/ready` (mặc định tối đa 180 s), kiểm CSP rồi mới mở Firefox thường (`--new-tab`). Đã có máy chủ thì chỉ mở trình duyệt. Ctrl+C tắt máy chủ.
- **Hợp đồng** `docs/contracts/websocket.md`: welcome (health/features/privacy), chi phí (estimated/pending/includes_*/team_*), mã notice mới, 4.11 (health, turn_info, /ready, CSP), L-26.

## Chờ người khác
- la-brain: gửi `turn_info {turn, think_hard, draft, answered_by}`, các trường cost mới, `notice no_current_frame`; commit `RuntimeFactory`/`load_config` để mình nối brain thật vào `wiring.py` (đang chờ `make_brain_factory`).
- la-voice: thêm `engine` vào `voice.notice provider_fallback` để trang chọn đúng câu Gemini hay Piper.
- la-po: câu chữ cho dòng "Hệ thống" (sẵn sàng/có hạn chế/đang khởi động/lỗi) chưa có trong ui-copy; tạm dùng "Sẵn sàng", "Chạy được, có hạn chế: …", "Đang khởi động phần nghe và đọc…", "Chưa dùng được phần nghe và đọc: …".
- Chưa làm (chưa có nguồn tín hiệu hoặc thuộc GĐ4): "Không thấy con trỏ…", "Chưa được phép gửi" (chờ thiết kế xác nhận), "Cài đặt".

## Lệnh test
```bash
cd /home/duckcy/work/live-assistant/.worktrees/la-frontend
.venv/bin/python -m pytest server/app/tests -q         # 48 test
node --test web/tests/*.test.mjs                       # 19 test
node web/tests/smoke-ws-firefox.mjs                    # 36 kiểm tra (gồm câu chữ ui-copy)
node web/tests/smoke-firefox.mjs                       # 10 kiểm tra
bin/live-assistant --fake --no-browser                 # thử script chạy
```
Không test nào gọi API thật, dùng màn hình/micro thật hay phát ra loa.
