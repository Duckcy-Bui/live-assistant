# Bảng việc

Trạng thái: `todo` / `doing` / `blocked` / `review` / `done`. Giờ ghi lấy từ lệnh `date`.

## Ngày 0: dựng nền (22/10)
| ID | Việc | Người làm | Xong khi | Trạng thái |
|---|---|---|---|---|
| T0.1 | Repo git, thư mục, worktree từng agent, sinh agent vào các pane herdr | la-lead | 5 agent chạy trong workspace `live-assistant`, mỗi agent một worktree | doing |
| T0.2 | Viết `ops/watchdog.sh` cùng mẫu nhận biết hết quota, và systemd user timer chạy mỗi 10 phút (Q1–Q6) | la-qa | Chạy thử, trong `ops/watchdog.log` có dòng phân loại đủ 7 agent (đang chạy / rảnh / bị chặn / hết quota / treo). Gửi la-lead review trước khi bật timer | done (c749ebe; lead review 36 test + systemd observe, timer đã bật) |
| T0.2b | Bổ sung quota Claude weekly/opus/session, Asia/Saigon, reset tương đối Codex + test | la-qa | Commit parser/test, la-lead review/gộp vào code timer cây chính | review (dd82422; 76 test pass) |
| T0.2c | Watchdog nhận hoạt động từ status/handoff mtime, commit và agent_status, giảm treo nhầm | la-qa | Test + observe + commit | review (81b4800; 106 test QA; observe19:47:53) |
| T0.3 | Viết `ops/team-up.sh`, `ops/team.toml`, `ops/sessions.json` và `la-team.service`, để bật máy lại thì team tự chạy (Q7) | la-brain (xong T1.3 rồi mới làm) | Đọc được `team.toml`, resume đúng phiên kèm model và effort, tự xử lý hộp thoại tin cậy. la-lead thử khởi động lại máy một lần | review (la-brain; 12 test giả; chờ lead review/reboot) |
| T0.3b | team-up: (1) chờ herdr server và herdr khôi phục pane xong rồi mới hành động (poll `herdr status`/`agent list` tối đa 20 phút, danh sách ổn định 2 lần liên tiếp); (2) nếu herdr chưa chạy thì `notify-send` nhắc chủ dự án mở terminal herdr; (3) ghi log BLOCKED rõ ràng; (4) test cho các nhánh này. la-lead đã tạo `ops/herdr.env` | la-brain (sau T2.2) | herdr chưa chạy thì không lỗi ngay; có test; la-lead review rồi mới bật `la-team.service`; bài thử khởi động lại máy cần chủ dự án đồng ý giờ | review (ce8fc4e; 19 test, systemd verify PASS) |

## GĐ0: thử từng linh kiện (sáng 23/10)
| ID | Việc | Người làm | Xong khi | Trạng thái |
|---|---|---|---|---|
| T1.1 | Tạo `.venv`, cài faster-whisper + CUDA, đo trên RTX 3050. Thử VAD Silero. Đo tiếng vọng khi dùng loa và khi dùng tai nghe Bluetooth | la-voice | Báo cáo `docs/spike/voice.md`: tốc độ nhận dạng câu 5 s (mục tiêu ≤1 s), VRAM dùng, độ đúng với tiếng Việt có lẫn từ kỹ thuật tiếng Anh (mẫu do TTS tạo, sau đó thêm mẫu thật của chủ dự án) | review (thiếu đo tiếng vọng + mẫu giọng thật, cần chủ dự án) |
| T1.2 | Thử các TTS tiếng Việt mà key gọi được. Mỗi giọng xuất một file mẫu để chủ dự án nghe | la-voice | Các file trong `tests/fixtures/tts/`, kèm bảng độ trễ ra tiếng và chi phí. Tổng chi phí thử ≤2.000đ | review (chờ chủ dự án nghe, chọn giọng) |
| T1.3 | Viết khung adapter nhà cung cấp (kiểu Anthropic qua shop, kiểu OpenAI cho Gemini): streaming, đọc `usage`, quy đổi ra credit và VND, công cụ đo độ trễ | la-brain | Có `server/brain/providers.py` và bench. Đo lại Sonnet 5.5, Haiku 4.5, Gemini flash-lite có ảnh. Cách tính chi phí khớp trang usage của shop (hệ số 0,5) | done (609d41e, la-lead đã review 22/10) |
| T1.4 | Làm prototype trang Firefox: getDisplayMedia (cửa sổ + con trỏ), lấy khung hình khi màn hình đổi, micro bằng AudioWorklet ra PCM 16 kHz, phục vụ tĩnh ở 127.0.0.1 | la-frontend | Trang chạy được, có hướng dẫn mở thử, ghi số khung hình mỗi phút và kích thước JPEG. Kết quả ở `docs/spike/frontend.md` | done phần agent (`032c8f6`); thử màn hình thật gộp vào nghiệm thu GĐ2 (L-06) |
| T1.5 | Viết tiêu chí nghiệm thu GĐ2–4, bản nháp hồ sơ việc v1 (Code, Nghiên cứu NestWidget, Viết tài liệu, Chung), câu chữ tiếng Việt cho giao diện | la-po | `docs/spec/acceptance.md`, `profiles/*.md`, `docs/spec/ui-copy.md` | done (ee827a5, la-lead đã review 22/10) |
| T1.6 | Dựng khung test (pytest), cấu trúc `bench/`, quy ước số đo | la-qa | `pytest` chạy xanh với test mẫu. `bench/README.md` | done (01dca56; lead review 36 test toàn bộ khung) |

## GĐ1: thiết kế (23/10), la-lead gộp từ kết quả GĐ0
| ID | Việc | Người làm | Trạng thái |
|---|---|---|---|
| T2.1 | Interface module voice | la-voice | done-nháp (fe321df, e759ce7) |
| T2.2 | Interface module brain | la-brain | done (c4cedd2, gộp 39aaa9b) |
| T2.3 | Giao thức WebSocket | la-frontend | done-nháp (df90354, la-voice đã đối chiếu e759ce7) |
| T2.7 | Tầng `/ws` phía máy chủ ở `server/app/` (quyết định L-02) | la-frontend | doing: khung + voice/brain giả xong (`8701535`, 35 test); chờ contract brain để nối module thật |
| T2.4 | Prompt hồ sơ v1 | la-po | done (dbfe4fa, la-lead đã review và gộp) |
| T2.4b | Đổi từ vựng sản phẩm NestWidget, soạn bản trình duyệt GĐ1 một trang | la-po | done (a7a4e61, la-lead đã review và gộp) |
| T2.4c | Rút gợi ý Whisper NestWidget còn bốn tên, chờ WER giọng thật | la-po | review (34f250d; giữ ba hồ sơ khác và bộ lời chuẩn) |
| T2.5 | Kế hoạch test | la-qa | done (32fab7a, gộp 68c9fdd) |
| T2.5b | Đồng bộ QA L-11–L-14, công cụ đo trace và test GĐ2 offline | la-qa | Merge main, plan thống nhất ảnh/timing/model; test có bằng chứng, chưa thay nghiệm thu live | doing |
| T2.6 | Gộp thành `docs/architecture.md` và đưa chủ dự án **duyệt** | la-lead | done (chủ dự án duyệt 22/10, L-17..L-21) |

## GĐ3 chuẩn bị
| ID | Việc | Người làm | Trạng thái |
|---|---|---|---|
| T3.1 | Danh sách lệnh nói (`docs/spec/voice-commands.md`) | la-po | done (985add6) |
| T5.1 | Lệnh nói VC-01..VC-12 theo `docs/spec/voice-commands.md` (chuyển hồ sơ, tạm dừng/tiếp tục nghe và nhìn, nói lại, hủy câu trả lời, dừng phiên) gọi `ctx.set_controls`/`stop_session`/đổi hồ sơ với `by: "voice"`. Đặt sau cờ `[brain.policy] voice_commands = false` cho tới khi nghiệm thu G2 xong. VC-13/VC-14 (nhớ, tóm tắt) để việc sau | la-brain | done (3e881f7 gộp f4a3034; cờ voice_commands=false) |
| T5.2 | Phần trang/app cho nói chen (GĐ3, `docs/spike/full-duplex-plan.md`): (1) tuỳ chọn "Tôi đang dùng tai nghe", mặc định tắt; message mới trong `websocket.md`; AppSession gọi `voice.set_half_duplex`; (2) `tts_stop` → trang dừng phát ≤50 ms và gửi `tts_state stopped`, đo trong smoke Firefox; (3) trang sẵn sàng cho bài đo M1–M4 của la-voice. Giữ mặc định L-09 (loa = half-duplex) tới khi xong G2 | la-frontend | done (2df8553 gộp main; mặc định half-duplex khi dùng loa) |
| T5.3 | Spec "tự quan sát" GĐ3 (PLAN.md GĐ3): khi nào xin khung `observe`, ngưỡng đổi màn hình, thời gian nghỉ giữa hai lần tự lên tiếng, việc đáng lên tiếng (lỗi mới hiện, người dùng kẹt) và việc không đáng; prompt cho model nhẹ trả lời có/không cộng 1 câu; trần lần/giờ và tiền/giờ trong ≤7.000đ/giờ (C1); quyền riêng tư (chỉ khi nhìn bật, S3); tiêu chí nghiệm thu và ca test. Viết thành `docs/spec/observe-mode.md`, không code | la-po | review owner (c341a16 gộp main; Q1–Q4 mục 8 chờ chủ dự án) |
| T5.4 | Phím tắt GNOME (PLAN.md GĐ4): lệnh `bin/la-ctl listen|vision toggle|pause|resume` và `bin/la-ctl rechoose`, gọi endpoint điều khiển trên 127.0.0.1. Endpoint bắt buộc có token trong file quyền 600 dưới `~/.config/live-assistant/`, gửi bằng header riêng; từ chối mọi request có `Origin` (chặn CSRF từ trang web). Máy chủ chuyển lệnh thành `controls` như nút trên trang. "Chọn lại cửa sổ" chỉ hiện yêu cầu bấm trên trang, vì `getDisplayMedia` cần thao tác của người dùng. Có hướng dẫn gán phím trong GNOME (gsettings) nhưng không tự gán | la-frontend | done (d225bdc gộp main; chưa gán phím GNOME trên máy) |
| T5.5 | Spec "nhớ qua các buổi" (PLAN.md GĐ3, VC-13/VC-14): tóm tắt cuối buổi gồm gì; lưu ở đâu trong `data/` (chỉ trong máy), giữ bao lâu, xoá thế nào; cái gì gửi lên LLM lúc tóm tắt và lúc hỏi "lần trước dừng ở đâu"; không lưu ảnh hay âm thanh (S3); tách theo hồ sơ; trần tiền; tiêu chí nghiệm thu, ca test; câu cần chủ dự án duyệt. Viết `docs/spec/memory.md`, không code | la-po | review owner (4f8459f gộp main; Q1–Q4 mục 8 chờ chủ dự án) |
| T5.6 | Tự quan sát (`docs/spec/observe-mode.md`), phần contract và brain: (1) chốt với la-frontend các trường trang gửi kèm khung `observe` (mức đổi, vùng, độ ổn định) và cách xin khung; (2) brain: cửa observe (không gọi khi người dùng hoặc trợ lý đang nói, đang có lượt), nghỉ 60/180 s, trần 12 lần xem / 6 lần nói theo 60 phút trượt, quỹ 400đ/giờ, prompt JSON im/nói, không hedge. Cờ `observe = false` mặc định; số liệu lấy từ config để sửa theo duyệt Q1–Q4. Test offline | la-brain | doing |

## GĐ2: MVP (bắt đầu chuẩn bị 22/10; một số API có thể đổi sau khi chủ dự án duyệt GĐ1)
| ID | Việc | Người làm | Xong khi | Trạng thái |
|---|---|---|---|---|
| T4.1 | Brain runtime: provider async có cancel/aclose thật, hedge theo L-11, ledger chi phí, kèm khung mới nhất mỗi lượt theo L-13, bộ điều phối lượt (voice → brain → speaker) | la-brain | Test với provider giả: hedge, cancel, timeout 8 s/12 s, đúng tiền của loser; chạy được 1 lượt thật ≤ vài chục đồng | done (5d51b1a+c71227a gộp 126706c) |
| T4.2 | Voice session.py + trace theo L-14, nối speaker | la-voice | Test pass; trace JSONL có đủ các mốc L-14, không có text/audio | doing |
| T4.3 | server/app nối module thật: ping đồng bộ đồng hồ, trang báo `playback_start_ms` và `outputLatency`, đồng hồ chi phí trên UI, nút L-10 | la-frontend | Chạy được cả vòng với fake; có lệnh chạy app đầy đủ ở 127.0.0.1 | done (gộp fef5c1a) |
| T4.4 | Test tích hợp GĐ2 trên bản gộp; bộ đo độ trễ đầu cuối; công cụ đo `output_latency_ms` bằng click (phối hợp la-voice) | la-qa | Bộ test chạy trên main, xuất báo cáo theo G2-TEST-PLAN | done (c8f3037 gộp 64e996d) |
| T4.5 | Hướng dẫn chạy GĐ2 cho chủ dự án (1 trang) và chốt kịch bản buổi nghiệm thu theo bản thiết kế đã duyệt | la-po | `docs/spec/g2-quickstart.md` | done (e4be928, la-lead đã review và gộp) |
| T4.6 | Gộp, chạy thử đầu cuối (fake rồi API thật ít), chuẩn bị buổi nghiệm thu | la-lead | Chạy được 10 phút không lỗi trước khi mời chủ dự án | doing (bản thật chạy từ main 20:18; tự test 9 lượt 20:21–20:26, xem docs/spike/t4.6-lead-selftest-20261022.md; chờ T4.10–T4.12 rồi chạy lại 10 phút) |
| T4.10 | Sửa lỗi TTS từ tự test (`docs/spike/t4.6-lead-selftest-20261022.md`): (1) L-27: TTS bị từ chối ngân sách lúc soạn sẵn thì hoãn tới promote, không bỏ câu (D02/G02 mất câu đầu); (2) `gpt-4o-mini-tts` không trả header trong 6 s, hay rơi vào request thứ 3 trở đi: tìm nguyên nhân (keep-alive chết? shop giới hạn song song?), đo rồi đề xuất cách giảm (timeout ngắn hơn, hedge sang Piper, đổi thứ tự chuỗi L-12); (3) log WARNING mỗi lần TTS lỗi/chuyển dự phòng: engine, seg, mã lỗi, không chữ, không key; (4) kiểm vì sao Gemini TTS ra 24đ/câu | la-voice | Test tái hiện + test sửa pass; `bench/live_selftest.py` ≥8 lượt không mất câu nào, ghi số lần chuyển dự phòng | done (9a1d4e5..0c34fac gộp ec81427; 9 lượt sau sửa: 0 câu mất) |
| T4.16 | L-29: dự phòng TTS từng câu (seg 0: Gemini ở 1,8 s, Piper ở 3,0 s; seg ≥1: 3,0 s và 5,0 s; bản ra audio trước thắng, huỷ bản còn lại và vẫn tính tiền; không gửi OpenAI lần 2) + cắt câu đầu ≤60 ký tự. Trong lúc la-qa giữ GPU thì chỉ test offline | la-voice | Test hedge/huỷ/tiền pass; tự test ≥8 lượt sau khi la-qa trả GPU | done (27df27f + tự test 2722e90: Enter p50/p90 4,6/5,8 s, chờ 5 s 1,4/4,9 s, 0 câu mất) |
| T4.17 | Đối soát tiền với shop (tiêu chí G2 ±10%): thử GET chỉ-đọc với key (vd `/v1/dashboard/billing/subscription`, `/v1/dashboard/billing/usage` kiểu one-api/new-api) xem shop có trả usage của key không. Có thì viết công cụ chụp usage trước/sau một lần chạy rồi so với delta ledger, chia theo `estimated/final/unknown`. Ước lượng xem các request bị huỷ (bản thua) có bị tính tiền không. Không in key; usage chỉ ghi số | la-voice | Báo cáo + công cụ; số lệch của lần chạy 32 lượt của la-qa | doing |
| T4.19 | L-30: `VoiceSession.feed_mic` hiểu `t_ms` của AUDIO_IN là cuối gói (đầu = `t_ms − thời lượng`), theo `websocket.md` 3.2. Có test với trang thật gửi `Date.now()` lúc nhận | la-voice | Test pass; gộp trước bản chạy cuối T4.12 | done (084d86f gộp main) |
| T4.20 | **KHẨN** L-31: bỏ Gemini khỏi chuỗi TTS trong `config/config.toml`; mốc Piper câu đầu 2,5 s, câu sau 4,0 s; test không có request Gemini nào khi chạy; cảnh báo khi khởi động nếu config còn Gemini trong chuỗi. Trước đó: 1 GET usage của shop cho cả ngày 22/10, báo tổng thật so với ledger | la-voice | Test pass + số tiền thật trong ngày | todo |
| T4.11 | L-27/L-28 phía brain: schema cho `speculative_cap_vnd` ≤40, `config/config.toml` = 40, `config/SCHEMA.md`; "nghĩ kĩ" = "nghĩ kỹ" (NFC, bỏ dấu câu đầu câu) | la-brain | Test config/session pass | done (ec801af gộp 1e81a29) |
| T4.12 | Nhận `bench/live_selftest.py` (la-lead viết). Cập nhật PRE-08 và `test_brain_budget` theo L-27. Sau khi gộp T4.10/T4.11: chạy lại ≥16 lượt, báo p50/p90 từng chế độ, số lần mất câu/chuyển dự phòng, tiền | la-qa | `bench/results/…` + báo cáo | blocked (L-31: dừng chạy API thật tới khi T4.20 gộp và đối soát tiền ngày) |
| T4.13 | `bin/live-assistant`: Ctrl+C/TERM phải thoát mã 0 (hiện 143 vì `set -e` + `wait` trong trap). Đổi tên field giả `first_audio_sent_ms` trong `server/app/fakes.py` theo L-14 | la-frontend | Chạy thử Ctrl+C ra mã 0; test app pass | done (4a0009f+164dc1f gộp d9a7cae) |
| T4.14 | Cập nhật `docs/spec/g2-quickstart.md` và kịch bản buổi G2 theo bản hiện tại: chạy bằng `bin/live-assistant`, cửa sổ chờ 5 s, gửi ngay bằng "xong"/"hết"/Enter/Space, "nghĩ kỹ", cách đo L-21, giới hạn đã biết (TTS dự phòng, STT) | la-po | 2 file đã cập nhật, la-lead review | done (38f6805 gộp main) |
| T4.15 | Chấm 9 câu trả lời tự test (`bench/results/t4.6-selftest-20261022-2021.json`, `-2023.json`) theo `tests/fixtures/g2/cases.json` (must_include, critical_errors). Tách 3 loại lỗi: do STT, do mất câu đầu (B1) và do model/prompt. Sửa `profiles/` cho lỗi do prompt: câu ngắn để đọc thành tiếng, không gạch đầu dòng hay backtick, không hứa tự làm ("để tôi xem", A4), đọc số cẩn thận và nói rõ khi chưa chắc (G01 đọc 20.000 thay vì 120.000). Không gọi API | la-po | Bảng chấm + commit `profiles/`; la-qa chạy lại khi T4.12 | done (374e484 gộp main; 3/9 đạt nội dung ở bản prompt cũ) |
| T4.18 | Chấm lại câu trả lời chạy bằng prompt mới T4.15: baseline 16 lượt (`bench/results/t4.12-selftest-20261022-16.json`) và tự test L-29 8 lượt (`bench/results/t4.16-l29-selftest-20261022-2108.json`). Dùng cùng cách chấm T4.15, so với bản cũ (3/9 đạt nội dung). Tách lỗi STT/Piper, mất câu, model/prompt; đề xuất chỉnh tiếp nếu còn lỗi do prompt | la-po | Bảng chấm `docs/spec/t4.18-prompt-v2-review.md` | doing |

## GĐ4 chuẩn bị và kịch bản GĐ3
| ID | Việc | Người làm | Xong khi | Trạng thái |
|---|---|---|---|---|
| T4.7 | Hướng dẫn dùng hằng ngày, kịch bản nghiệm thu GĐ3 gộp M1–M3 | la-po | `docs/spec/user-guide.md`, `docs/spec/g3-owner-session.md` | done (3a774a1, la-lead đã review và gộp) |
| T4.9 | Mẫu nhật ký GĐ4 ba ngày và sổ tay vận hành | la-po | `docs/spec/g4-trial-log.md`, `docs/ops-runbook.md` | done (7d0f792 gộp 5068ac0) |
