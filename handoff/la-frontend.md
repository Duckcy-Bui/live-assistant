# Bàn giao la-frontend

Cập nhật: 2026-10-23 15:12:26 +0700 (kiro-cli). la-lead ở pane w3:p8, tên `la-lead`; gửi tin: `herdr agent prompt la-lead|la-qa|la-brain|la-po "…"`.

## Mới nhất (2026-10-23 23:44:14 +0700) — Android, máy A06 đã rút, KHÔNG adb/API/GPU qua đêm (lead 23:32)
- **la-android** (`.worktrees/la-android`) HEAD `5a031a9`: A1 cfb7c07, A2 màn hình (a9f30f1 sửa khung=0, docs/spike/android-a2-screen.md da7da35), các pick la-voice (01ab151, 5984a55=9115775, 99f21fd=41de5be, 5a031a9=9944b3d). APK lượt máy sáng: 22.338.685 byte, sha256 f0e267e5099265fc…
- **A3 UI** (`.worktrees/la-android-a3-ui`, từ 01ab151) HEAD `abba1e4` = **APK sáng 24/10** (80106a7 + pick a4ae040; sha256 08bb84c2…, 57 tests). Gồm A3 bản 1/2, pick A2 (264a6cf/c94519d/923d61b), CongDoc + P2 (fe8172b/b69c9fc), P2 thứ hai + khoá chung (0ce41c4/2543a71, 6e39022), nhật ký LA-A3 (52f7edd), runbook `android/tools/a3-sang.md` + `tools/pin-30p.sh` (b345ea8), câu la-po ef25e03. Lượt máy: theo a3-sang.md, xin lead trước mỗi adb.
  - Chờ: la-po chốt NOI_THU + nút Thử lại; lead quyết có pick 3 commit A2 (5984a55, 99f21fd, 5a031a9) vào nhánh A3 để một APK không. la-brain: ShopMessagesClient sẽ thay TraLoiMau qua interface NguonTraLoi.
  - Chưa có: test UI Compose, chạy thật trên A06 (sáng mai), brain thật.
- **(2026-10-24 11:13:16 +0700) L-61 cáp:** app `.worktrees/la-android-a3-cap` HEAD `4aa1dfc` (từ cand 2b40693: NSC 127.0.0.1 4f237dc + pick la-voice d566f7e/faf6525 + ChonDuongNghe vào DieuPhien, nhãn đường), unit 255. PC hook `.worktrees/la-frontend-usb-stt` HEAD `31a0869` ([app.usb_stt] tắt mặc định, /health usb_stt, smoke-firefox cổng 8777). Bản cài lượt A3 = cand `2b40693` (QA ĐẠT 62fadaf).
- **(2026-10-24 10:36:43 +0700) Ứng viên A3 có mạng** `.worktrees/la-android-a3-cand` (từ main 10aac02) HEAD `2b40693` (bản cài lượt A3: + câu po, GO version 1, pick brain 771e567, RunBudget f39738e nối NguonShop): ff99743 androidTest SQLite (brain, A06 5/5 ĐẠT), màn key (55b2af0+d5e5643 gói `bimat` — luật .gitignore `*key*` cấm thư mục tên key), câu po 0d51000, androidTest Keystore (`-e suite key`), báo cáo SQLite brain, sửa R1/R2 key (5091f25), L-60 INTERNET + network_security_config. unit 212/0. Chưa cài, CHƯA gọi API. Chờ QA review rồi lead giao máy. Nhánh key riêng: `.worktrees/la-android-a3-key` HEAD 5091f25.
- **A3 nối** (`.worktrees/la-android-a3-noi`, nhánh la-android-a3-noi từ abba1e4) HEAD `0c780ce` (0c780ce rào đời phiên; ee7241e nối, 9fa999f câu la-po, 68459ee R1/R2 + runtime_error, 15bebb9 pick ab1702c, 4874a42 canh âm đầu 12 s): pick brain a56a659..bb43909 + voice 6adae6b, NguonShop (client brain) thay TraLoiMau cho câu nói; 203 tests. Không INTERNET, chưa key → key_unavailable 0đ. Chờ lead review. Tiếp theo khi có GO: INTERNET + màn key/Keystore theo go-request.
- **GO-request A3** `docs/spec/android-a3-go-request.md`: nhánh `la-frontend-a3-go` (worktree `.worktrees/la-frontend-a3-go`, từ main cb4b668) commit 7ada414. Chờ chủ dự án duyệt 4 câu sáng 24/10.
- Review la-brain a56a659 build.gradle.kts: ĐẠT (đã báo).
- Sau lượt máy, khi nối brain: pick la-voice 6adae6b (GiaoChuTraLoi, không vào APK sáng, lead 00:05); DieuPhien tách `loi:tra_loi_*` khỏi lỗi giọng đọc (sự kiện + câu la-po riêng); NguonTraLoi thêm loi/lyDo huỷ; client theo phiên, whenComplete luôn post main. la-brain client bb43909 review ĐẠT (thấp: always post; chữ toàn khoảng trắng → frontend coi rỗng; gọi start() ở worker). Câu lỗi: la-po dfe24e4 (android-ui-copy 6.2, đã bỏ NHÁP; 0đ chỉ khi settlement NOT_SENT + FINAL + vnd=0).
- Build: `cd android && export ANDROID_HOME=$HOME/Android/Sdk JAVA_HOME=$HOME/Android/jdk-21; ./gradlew --no-daemon --offline clean assembleDebug testDebugUnitTest`; quyền: `$ANDROID_HOME/build-tools/35.0.0/aapt2 dump permissions app/build/outputs/apk/debug/app-debug.apk`.
- Desktop (2026-10-24 03:16:03 +0700): lead 03:15 ĐÃ GỘP T5.86 (b6b85b5) và T5.30/L-41 (db223b3 + la-brain fbcfd74 + 1b256f1) vào main. Worktree la-frontend-t5.86c, la-frontend-g2-co2 có thể dọn khi lead cho. con trỏ chờ lead quyết (e64a308).

## Đang làm (đọc trước)
**T5.78 ĐÃ GỘP** (336528e → main 556dc56, lead 15:03).

**T5.83 (ĐANG LÀM):** nhánh `la-frontend-t5.83`, worktree `.worktrees/la-frontend-t5.83` (đã ff lên main d4bdd92, symlink .venv). Chưa commit gì.
Contract: plan la-qa `302de3f:bench/T5.81-PLAN.md` + nháp la-po `96b7cee:docs/spec/t5.83-card-mark-draft.md` + **đề xuất la-qa 15:12 mà frontend đã đồng ý (đã báo lead 15:1x, chờ lead phản đối nếu có)**:
- trang→máy chủ `card_mark {request_id, action: "mark"(mặc định)|"clear", kind: "card"(mặc định)|"auxiliary", run_id, card_id, auxiliary_id, card_attempt_id}`. kind card: card_id thuộc 30 mã R1-A..R3-J, auxiliary_id null/thiếu. kind auxiliary: card_id null/thiếu, auxiliary_id thuộc cursor_y|cursor_x_return|think_ky|think_ki|cancel. ID theo `[A-Za-z0-9_-]{1,64}` (như memory_request).
- máy chủ→trang `card_mark_result {request_id, ok, marker_id, code}`; clear ok thì marker_id null. Mã lỗi: bad_action, bad_kind, unknown_card, unknown_auxiliary, bad_run_id, bad_attempt_id, session_stopped, duplicate_request; thiếu/sai request_id → notice bad_packet.
- Lặp request_id: cùng nội dung và trạng thái arm như ngay sau request đó → gửi lại kết quả cũ; khác → duplicate_request, không đổi trạng thái.
- **Arm dùng một lần**: chụp ở `user.speech_start` (session.py `_on_voice_event`) rồi bỏ arm; speech_start sau cùng lượt không ghi đè. Bỏ arm khi attach (welcome), detach, start_session, stop_session. text_in/observe luôn null.
- Máy chủ gửi trang `card_turn {turn, acceptance}` lúc chụp (chỉ khi khác null); mục `history` lúc nối lại thêm `acceptance` (ws.py vòng resume_messages).
- Log turns: khoá `acceptance` trên MỌI dòng assistant_done/cost = {run_id, kind, card_id, auxiliary_id, card_attempt_id, marker_id} hoặc null; v giữ 1; cost muộn lấy theo turn đã chụp.
- Trang (`web/g2-card.js`, chỉ khi `?do_g2=1`): ô chọn 30 thẻ + 5 lượt phụ, nút Xác nhận thẻ, Bỏ nhãn (clear), chờ ACK; run_id từ `?run_id=` hoặc `g2-bu-YYYYMMDD`; card_attempt_id `<mã>-<n>` đếm trong localStorage theo run_id. Bản xuất: nút Lưu hội thoại (JSON) → `{schema_version:1, messages:[{session_id, turn, role, text, acceptance}]}`, user = final cuối, assistant = nguyên `assistant_done.text` (không thay bằng chữ stream). Không gửi chữ lên máy chủ.
- Việc còn: code server + pytest, code trang + unit JS, smoke-ws (?do_g2=1), websocket.md mục mới + 11.4 (do_g2, run_id), commit, gửi lead hash + số.

**T5.86 (SAU T5.83):** la-brain xong phần brain `493c865` (cha `ca57c2c`) nhánh `la-brain-observe-cursor`, contract `docs/contracts/brain.md` mục 8 trên nhánh đó. Shape đã chốt 15:01 (6 điểm, la-brain đồng ý): neo = khung trả frame_request observe đầu tiên của bộ ba (FRAME_IN mới: seq đó + mẫu xám đã vẽ JPEG; frame_unchanged: seq khung cache + mẫu xám CỦA khung cache lưu theo seq); recheck giữ neo; frame_meta req_id 0 cho FRAME_IN tự phát khi có neo, app một chỗ khớp frame_seq; invalidate changed dùng cổng 800 hoặc 100+tile 2500 so neo (chưa neo thì so mẫu candidate); OBS_META thêm candidate_ref {seq, source_epoch, baseline_id, revision} + candidate_change_bp + candidate_tile_max_bp (int 0..10000), sai dạng → cả ba None. Không đổi binary, observe=false. Sửa websocket.md 4.14 cùng commit.

**Nhánh còn chờ gộp:** `la-frontend-t5.57` HEAD `6b504a0` (T5.57 phần trang/contract: d9b393f 5c8431c 46e957e 6b504a0) — đã vào la-post-g2 và main (db8b86c). Kiểm `git cherry main la-frontend-t5.57`, nếu đã có thì bỏ worktree khi lead cho.
**Đã gộp main hôm nay:** T5.73 la-post-g2 (db8b86c), T5.76-r (…bbc9687), T5.74 (f7d3866, fe2ce75) → main 67b9cc0. Docs con trỏ g2-05 mục 5: `14c41e5` trên `la-frontend` (chỉ docs) — hỏi lead đã pick chưa.
**Worktree có thể dọn (hỏi lead, không --force):** la-frontend-t5.74, la-frontend-t5.76, la-frontend-t5.76-r, la-post-g2, la-frontend-g2-batch (mỗi cái có symlink .venv → .venv cây chính, chưa track; xoá symlink trước khi `git worktree remove`).

## Quy tắc riêng đã nhận (bắt buộc)
- Máy yên khi lead báo (buổi đo của chủ dự án): không GPU, không 8770, không Firefox/smoke, không test nặng; chỉ đọc/viết docs. Kiểm tiến trình bằng `ps -eo cmd | grep … | grep -v -E "grep|zsh -c"` (pgrep -f tự khớp lệnh của agent khác).
- GPU: mỗi lúc một tiến trình, BÁO lead và chờ "GO GPU" trước. Test voice luôn `CUDA_VISIBLE_DEVICES= pytest server/voice/tests -m 'not gpu'` (has_gpu() chỉ kiểm nvidia-smi). Hỏi lead trước khi chạy cả bộ voice.
- Không API khi chưa có GO. Firefox chỉ headless, cổng tạm (8774 ws, 8775 a11y, 8771 smoke-firefox), không 8770.
- Heredoc luôn `<<'EOF'` (có nháy) khi nội dung có backtick/$; muốn chèn biến thì truyền qua biến môi trường/tham số.
- Số test trong commit message/tin báo lấy từ lệnh chạy ngay trước (vd `N=$(node --test … | grep '^ℹ pass' | awk '{print $3}')`), không ghi tay. Đã gửi hash thì không amend, gửi đính chính.
- Gom nhánh: `git cherry-pick -x`; xung đột ở file không phải của mình → abort, báo lead + tác giả, không tự giải.
- Không merge nhánh chưa review của agent khác vào nhánh mình (L-23); thử chéo dùng worktree tạm detached.
- Test/smoke dùng config tạm phải tắt hoặc trỏ log ra thư mục tạm: `turn_log_dir`, `health_log_dir`, `trial_log_dir`.
- Không PLACEHOLDER, không bịa số; mọi "xong" kèm số pass thật.
- Gửi tin: `herdr agent prompt la-lead "…"` (lead ở w3:p8 từ 23/10 14:50, KHÔNG còn w1:pH), `herdr agent prompt la-brain|la-voice|la-qa|la-po "…"`.

## Lệnh test
- Unit JS: `node --test web/tests/*.test.mjs`
- pytest app (CPU): `CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest -q server/app/tests --ignore=server/app/tests/test_voice_that.py -p no:cacheprovider` (worktree mới cần `ln -s /home/duckcy/work/live-assistant/.venv .venv`)
- brain: `CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest -q server/brain -p no:cacheprovider`
- Smoke headless: `CUDA_VISIBLE_DEVICES= node web/tests/smoke-ws-firefox.mjs` (8774), `node web/tests/smoke-a11y-firefox.mjs` (8775), `node web/tests/smoke-firefox.mjs` (8777 từ 24/10; 8771 dành cho /stt L-61)
- health/trial: `.venv/bin/python -m server.app.health_report [--day D] [--json]`

## Bối cảnh kỹ thuật hôm nay (tóm tắt)
- T5.44 cảnh báo trần tiền/mục Model; T5.48 tts_stop_timing; T5.49 mic_level; T5.50 log turns JSONL; T5.56/T5.61 health log + health_report (boot_id, heartbeat, tách ngày); T5.65 nhật ký dùng thử trial-<ngày>.jsonl; T5.76 so khung theo ô (con trỏ = đổi; lọc A→B→A 20 s cho lấy mẫu định kỳ; frame_request câu hỏi không lọc; frame_fresh/frame_age_ms trong log turns); T5.74 tts_mode; T5.78 nhắc cả màn hình. Hợp đồng: docs/contracts/websocket.md; điều tra con trỏ: docs/spike/g2-05.md mục 5.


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

## 16:28 T5.83 sửa (xong, chờ lead gộp)
- Nhánh `la-frontend-t5.83b`, worktree `.worktrees/la-frontend-t5.83b`, commit 03eca06 (nền main ed8e4d9).
- Đã làm: chặn Xác nhận thẻ khi nguồn monitor hoặc không rõ (`chanXacNhan`); sau ACK ẩn mã, ô chọn về trống; P2 la-po (Đang chờ xác nhận / Chưa rõ nhãn câu tiếp, ưu tiên mất ACK và lỗi); 2 pytest cho thấp (c).
- Đang chờ: la-po chốt các câu không mã (ui-copy 25 còn "Câu tiếp: {nhãn}"); la-qa cập nhật SHA g2-card.js trong fixture.
- Test: `node --test web/tests/*.test.mjs`; `CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest -q server/app/tests`; `node web/tests/smoke-ws-firefox.mjs` (8774); `node web/tests/smoke-a11y-firefox.mjs` (8775).
- Việc kế: T5.86, tạo nhánh mới từ main và chuyển bdd3ffe sang; cập nhật websocket.md 4.14.

## 16:49 T5.83 Wayland + T5.86 (xong, chờ lead gộp)
- T5.83 các bản sửa: 03eca06 + b83633c đã gộp main f0411b1. Sửa gấp Wayland c7f34d2 (nhánh la-frontend-t5.83c, từ main da63b99): mediaSource 'screen' coi là chưa rõ, chỉ chặn khi displaySurface monitor. la-po đã chốt câu (docs 8e11da2). Comment "nháp chờ la-po" ở NHAC_CHUA_RO trong share-warn.js giờ đã cũ, sửa ở lần chạm tới.
- T5.86: 2f9b792, nhánh la-frontend-t5.86b (worktree .worktrees/la-frontend-t5.86b), rebase lên main dd8af9a. Ghép với c7f34d2 sạch.
- T5.86 review la-voice ĐẠT; 2 thấp sửa docs 2d89e0d. Lead 16:50: gộp 2f9b792 + 2d89e0d SAU buổi bù (cùng T5.70); không sửa code lấy mẫu neo; la-brain sửa câu brain.md mục 8.
- Chờ: lead gộp c7f34d2 và 2f9b792; chủ dự án kiểm 1 phút trên Firefox thật (ô Đo đạc → Nguồn) ở đầu buổi bù.
- Worktree cũ còn giữ (hỏi lead trước khi dọn): t5.57, t5.74, t5.76, t5.76-r, t5.78, la-post-g2, g2-batch, t5.83, t5.83b, t5.86 (bdd3ffe cũ).

## 18:25 T5.91 UI L-53 (nhánh la-ui, chờ review/gộp)
- Worktree .worktrees/la-ui, HEAD 2fd0b6e. Mốc: M0 be4c1fb (docs), M1 e9e2e95 (token/font), M2 ccdc493 (bố cục), nối T5.92/T5.93 6686b5e, a11y race 7a2e745, T5.94 32804bb, M3 27345d1 (dải trạng thái + review), sửa review M3 + T5.97 e761dcb, eba5d29 → 2fd0b6e.
- Đã pick của la-voice: T5.93 2f373ae aa2d4dc dc3a237 544505d 23556fb; T5.92 eaa29b0 3845652 0d921f7 3357d52 9124e5a 19842c2 6e8f7ae; T5.94/97 5933a1b 8cc5f9a cd03211 71a8909 889795b b49b699 495c41a eba5d29.
- Còn: hook T5.96 của la-qa (bench/ui_redesign_a11y.mjs: scanUiRedesign, checkMainTab) vào smoke-a11y, chờ lead nói làm trước hay sau gộp. Spike PiP "luôn nổi trên" cần chủ dự án xem trên màn hình thật.
- Test: node --test web/tests/*.test.mjs; CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest -q server/app/tests; pytest server/voice/tests/test_voice_preview.py -m 'not gpu'; node web/tests/smoke-ws-firefox.mjs (8774) / smoke-a11y-firefox.mjs (8775) / smoke-mini-firefox.mjs (8779). Kiểm 8770 trống trước mỗi lần.
- T5.86 (2f9b792 + 2d89e0d, nhánh la-frontend-t5.86b) vẫn chờ gộp sau buổi bù.

## 2026-10-23T19:15:32+07:00 — la-qa làm thay cho la-frontend, chỉ CPU nhỏ
- TheoPO19:02, làm ởla-ui-2/worktree.worktrees/la-ui-2, baseline425bec0029f29c88bf09b01c317340d2c562718f. WIP5filefrontend/indexrỗng/.venvsymlink../../.venv snapshotQA.scratch/frontend-takeover-20261023-1906;patchSHA52bf8fcaf2dfe6e5f2a07af1b33243929d78d5a03b7e35a3ff4e2e9df964e9b9/manifest103c6fbb83ac4b81cc168f806bd47f350e04faa98c12045d0a12d7437a688d5c. Khôngreset/stash/clean/xóa;sourceWIPkhôngclaimQA.
- C03retrycommit9dc88cbee048e27f3eb947d30683c7c93877838e:6unit50,89ms,20failkhôngcònhứađangthử,successgiữpause/partialstreamcleanup/stopkhôngretrytiếp/resetperincident. ChỉhunkC03vàtestcommit;normalizedWIP5filegiữynguyênlúcđó(SHA0ac74508d29b3eeb03a41bc5fa0528cf94902f3c297249240b93e7c7def98b98). C03miniBLOCKED:POkhôngcóquyềnchốt nghe=chua_san_sang,chờlead,khôngsửaenum/khôngdùngtam_dungche.
- Đãkiểm/hoànthiệnWIPtheonhómvàcommitghiđúngnguồngốc: c50e8b7a7e41ce58f4eea560ce7c24e2dd3019f3(C05/C08/C13,7unit59,68ms);cbcf70f821af1e77af670e40780eff1f41cf5d4f(C06/C07,5unit53,27ms,miniđọchồsơđãACKkhôngôchọnpending);671bec33d0496ccc9dcd3851e3a063022d8b675c(C10,30unit121,01ms). C10WIPuppercase-single-letter gâyfail A.B.→A.B.,đãbỏheuristicđó/sửathậttestcũ+3unitmới.122326ef5d61f5702011b226eb54c9baef739ad1(C09,3unit49,13ms,dịchlýdo/khôngrawerror/giữđónglúcnạp). Cáccommitđềucó làm thay cho la-frontend.
- C12WIPcòn2hunkapp:ACKdùngmỗi barge_in cóthểbáonhầmtai-nghe/loa;đãhỏiPOchữchoheadphonestrue+bargefalsevàloafull-duplex,chưachốtkhôngđưacâumới. C11WIPcost-table+indexcònchưacommitđangviếtunitnhỏ. C04đãcótrongbaseline(4e08bce),sẽkiểmđúngsốgiâythamchiếuchứkhôngnhậnlàQAviết.
- TiếpC11/C12(khiPOchốtcâu)→báocáođốichiếu10P3/WIPnguồn/SHA/handoff. CUDA_VISIBLE_DEVICESrỗng,khôngGPU/API/key/worker/877x/Firefox/smoke/testnặng;khônggộpmain. HạnCỨNGdừngsửatrước20:45,frontendtrởlại20:50;POđãnhậnbàn giaoC03. Lệnhtestnode --test đúngcácfiletestliênquannghinhật ký,mọicaDOM/timer/providergiả.

## 2026-10-23T19:20:23+07:00 — BÀN GIAO CHỐT, QA ĐÃ DỪNG SỬA la-ui-2
- TheoPO19:02, la-qa làm thay cho la-frontend. HEAD thật gitrevparse7127183c06e547fbaad6ac755ab115fe7ec57849;codeHEAD246c18b6a4620bf98641b17dc3a3b9daed68f5f4;baseline425bec0029f29c88bf09b01c317340d2c562718f. Báocáo bench/UI-COPY-LA-UI-2-TAKEOVER.md+results/UI-COPY-LA-UI-2-TAKEOVER.json ởworktree.worktrees/la-ui-2.
- Nhómcommitriêng(cómessages làm thay cho la-frontend):9dc88cb(C03retry20/finallybỏhứathử);c50e8b7(C05/C08/C13WIP);cbcf70f(C06/C07WIP+minihồsơACK);671bec3(C10viếttắt,loạihồi quyA.B. củaWIP);122326e(C09Nhậtkýdịch/đónglúcnạp);d8367ae(C11chúthíchdựphòngWIP);246c18b(C12đủ4tổhợpACKtheoPOedc50ab61a0ddfcc9a46e5c7bbc7805d9ed68822);7127183báocáo. C04đãcóởbaseline,QA chỉtest1,khôngnhậnlàmới.
- C03MINIVẪNBLOCKEDchờlead: ngheallowlistchỉdang_nghe|tam_dung,cầnchốtgiátrịmới. POxácnhậnkhôngcóquyềnduyệtcontract,QAkhôngđổienum/khônggántam_dungđểchethiếumicro. Khôngđánh dấuC03toànbộđóng. Bướctiếpleadquyết→frontendnối producer/allowlist/title/statusunit. Khôngtựpickproposal.
- WIPgốcfrontend5fileđãđượcđốichiếu,kiểm/hoànthiệnvàđưavàocommittheonhómvớiattributionrõ;khôngcòncodeunstaged. Snapshotnguyênbyte/diffindexrỗng/metadata.venv tạiQA.scratch/frontend-takeover-20261023-1906,patchSHA52bf8fcaf2dfe6e5f2a07af1b33243929d78d5a03b7e35a3ff4e2e9df964e9b9/manifestSHA103c6fbb83ac4b81cc168f806bd47f350e04faa98c12045d0a12d7437a688d5c. .venvsymlink../../.venvgiữnguyênuntrackedduynhất;khôngreset/stash/clean/xóa/khôngclaimWIPgốclàQAviết.
-73PASSqua8nhómfocused(nhómdocbáocáoliệtkêđủ):mic6/50,89ms;basics+mic-level7/59,68ms;sourceprofile+sharewarn5/53,27ms;mini30/121,01ms;minilog3/49,13ms;cost+gioihan16/26,78s;ACK5/50,24ms;so-giay1/51,48ms. Caexisting3000dòngmất26,73sCPUđãghi/khônglặplại. Khôngchạytoànweb/pytest/Firefox/smoke/GPU/API/keythật/worker/cổng877xhaycổngkhác,khôngâmthật. Lệnh CUDA_VISIBLE_DEVICES= node --test web/tests/<filetrongbảng>.test.mjs;VM/DOM/timergiả.Bướcsmoke/render/a11yUNRUNchờleadgrant.
- CHỐTCODE19:17:11/BÁOCÁO19:19:19,QAđãdừngsửatrướchạn20:45. Khônggộpmain/duyệtthiếtkế/GO. Frontendtrởlại20:50đọcmụcnàytrướckhilàmtiếp;khôngtrùngngườisửa. POđượcnhậnfullhash/hạnchế/điểmchặn;chờđiềuphốimới.

## 21:27 la-ui-2 (chờ gộp)
- Worktree .worktrees/la-ui-2, HEAD 9b55397 (từ main 4504b7c). Commit: micro eb90733, mini mẫu c8bc0c8+425bec0, la-qa làm thay 9dc88cb..246c18b + báo cáo 7127183, review sửa aee36bb, C03 mini 9b55397 (pick 149bc26).
- Chờ: la-voice review aee36bb/9b55397; la-po chốt câu ô Nhìn khi nguồn là tab trình duyệt (app.js capNhatNut, hiện "Tab trình duyệt: {tên}") → áp vào commit riêng, chạy node + smoke-ws, gửi hash.
- Test: node --test web/tests/*.test.mjs; node web/tests/smoke-{ws,a11y,mini}-firefox.mjs (8774/8775/8779), kiểm 8770 trống trước.

## 2026-10-24T00:42:23+07:00 — T6.3: la-qa làm thay cho la-frontend, bàn giao chỉ đọc/docs

Theo PO điều phối dự phòng 00:32: lead/voice/frontend hết quota tới02:10; PO không merge/duyệt/GO. Commit báo cáo **8529605571d8d8e7c423b301e3c1ed13d1a3cee0**, nhánh la-qa, file `bench/ANDROID-A3-INTEGRATION-HANDOFF.md`. Không checkout hoặc sửa worktree/code frontend, không test/build mới hay thiết bị. Các mục lịch sử phía trên giữ nguyên.

### APK sáng giữ nguyên

- Pin UI/APK: `abba1e4dcfa2881ae953460dc34a9df2c79d0d5a`, nhánh la-android-a3-ui. Frontend status00:03 ghi57test/lint0, APK chưa cài/khôngINTERNET; đây là số bàn giao cũ, QA không chạy lại hôm nay. SHA được nguồn điều phối ghi tiền tố `08bb84c2…`; cần đủ SHA256 và đối chiếu tệp trước cài, không suy phần còn thiếu.
- Đã nối nhận dạng trên máy/PhienNghe, CongDoc giọng offline, capture RAM, khung nổi và thông báo cùng PhienChung. `PhienChung.kt:63` vẫn tạo `TraLoiMau`, chưa ShopMessagesClient. Source giong ở abba1e4 khớp a4ae040. **Bridge6adae6b vẫn ngoài APK sáng** theo lead00:05, không tự đổi APK để thêm model.
- Runbook trong pin: `android/tools/a3-sang.md` + pin-30p.sh. Theo bàn giao voice/lead23:32 (status/lead-checks.md:593, status/la-voice.md:338), `truc-tiep-20261023-233019.jsonl` đã được kéo về23:31 trước khi rút máy; báo cáo9115775 đã chấm s1. Sáng voice xác nhận bản lưu và giữ dữ liệu app, không gỡ app/cài đè trước khi xác nhận. Đây là mốc tài liệu, chưa khẳng định backup đủ; QA không đọc dữ liệu riêng/adb để kiểm lại. Không chạy adb qua đêm.

### Các bản riêng đã sẵn sàng ở mức JVM

- Brain đủ chuỗi `a56a659`→`8104bc4`→`0f0a948`→`f6054e6`→**`bb43909a05c26e6a5fd81b8dcc54868971412003`**. Bản cuối đã đóng3P2; QA report baseline98f2eb94d58712f621f868762935b73e3e368753 + e5187553f3dab699f8f905a86d3f99d971b176af,125JVM PASS (không chạy lặp ở lần bàn giao này). Không dừng ở bản0f/f605.
- Voice bridge `6adae6b729976e1a35d86a1e1550b1ec67143223`; QA37fa87d8b8be8ca322acb56ce41b06d6f99f0924, full45JVM +1probe riêng. Chưa HTTP→Android Handler/loa thật. Tất cả source/JVM không phải nghiệm thu Android.
- Client giữ completed/reason, HTTP lỗi=http_error+httpStatus, StartRejected.code.wire, SendPhase/reserved/status; budgetReason hiệnUNKNOWN, không suy ngày/giờ/GO. Public future là bản sao; forced unknown chốt đủ reserve một lần, EOF muộn không settle lại; shutdown vẫn đợi cả settlement và transport thật.

### GO-request và câu chữ đúng bản240 — chưa được cấp GO

- `7ada414dd7bf6c8267a366d1e6446b1bfbc2ef0a`, nhánh la-frontend-a3-go, `docs/spec/android-a3-go-request.md`. Đây là bản **giữ max_tokens240 như PC** theo đính chính lead00:12; đề nghị160 ở648df21 đã bị thay, không chờ commit160.
- Chủ dự án còn phải duyệt INTERNET/đường dữ liệu, tự nhập key+Keystore, trần/quy trình usage và lượt thử; **5lượt/300đ chỉ là đề xuất**, chưa GO/cap runtime. Giữ5000đ/ngày và7000đ/giờ độc lập; trần team20000đ cần lead kiểm/cửa sổ PC HOLD.
- Ui-copy `dfe24e4a304b66699cc7d89e55c946280fda4ddd`, mục6.2. Câu0đ chỉ khi settlement NOT_SENT+FINAL+vnd0; null không phải0. `loi:tra_loi_*` phải tách khỏi lỗi TTS, điều khiển Hủy/Dừng không biến thành lỗi shop, không tự gửi lại.

### Việc còn chờ frontend/lead khi trở lại

1. Lead review/gộp chuỗi đúng bản cuối; không merge cả nhánhQA có lịch sửWIP. Chưa có quyền thay APK sáng/cấp GO từ bàn giao này.
2. Sau duyệt phù hợp, nối client thật vào NguonTraLoi, bridge main-thread/onEnd/onError/lý do huỷ, loại sự kiện lượt cũ; hiện DieuPhien gom mọi `loi:` vào lỗi giọng.
3. Nối khung hiện tại/tuổi/xác nhận/thiếu hình/dừng hoặc tạm dừng nhìn vào request, giữ ảnh RAM; đang capture/khung nổi không chứng minh model nhận ảnh.
4. Nối SQLite bền vững và kiểm instrumentation mở lại sau kill/reboot; gate quỹ mỗi GO, ledger/ID/lượt/usage/unknown/export và đối soát Android. JVM RAMstore chưa thay kiểm SQLite thật.
5. Dừng chặn request mới nhưng giữ dịch vụ phiên tới khi client thực dọn xong. PhienService hiện dừng theo trạng thái phiên/mic, chưa hook shutdown. GO-request ghi “tối đa90s” cần owner đối chiếu lại:90s épunknown không bảo đảm transport mắc đã thoát; không giả sạch bằng timer.
6. Màn key/Keystore, INTERNET/network_security_config/dataExtractionRules và câu riêng tư bản có model đều CHƯA NỐI, không tự thêm quyền khi owner/lead chưa duyệt. Refresh proposal còn dẫn0f/NHÁP và ui-copy còn ghi2P2 chờ để khớp bb43909/QA; không sửa câu/design qua handoff này.
7. APK ghép mới cần pin/đủSHA/quyền, slotA06+GO riêng. amDauMs hiện là callbackengine, không phải tiếng loa/A4; số mẫu0đ hoặc testsource không đóng nghiệm thu.

Các exec test QA trước đã kết thúc; không còn session tool chạy dở. Không dừng tiến trình người khác. Lần làm thay này chỉ đọc Git/ghi docs/điều phối, không API/GET/GPU/adb/cổng/test/build/thiết bị.

## 2026-10-24T00:45:16+07:00 — Đính chính mốc A2, la-qa làm thay cho la-frontend và dừng phần làm thay

- Theo PO00:44, commit docs riêng **b6a3a5d926defc6cca722b52999d427339c01354**, cha8529605571d8d8e7c423b301e3c1ed13d1a3cee0; không amend. Report mục1/cổng slot và đoạn Runbook mới ở mục00:42 đã sửa: theo bàn giao voice/lead23:32, truc-tiep-20261023-233019.jsonl đã kéo về23:31 trước rút máy; sáng voice xác nhận bản lưu/giữ dữ liệu app, không gỡ app/cài đè trước xác nhận. Không khẳng định backup đầy đủ.
- Chỉ đọc status/lead-checks.md:593 và status/la-voice.md:338, không đọc dữ liệu riêng hoặc dùng adb để xác minh lại. Giữ phát hiện SHA tiền tố, shutdown90s và proposal/design nguyên trạng. Không test/build/API/GET/GPU/thiết bị/cổng. QA đã dừng phần làm thay sau khi gửi hash.
