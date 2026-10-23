# Bàn giao la-brain

Cập nhật: 2026-10-22T19:00:01+07:00
- T1.3 đã có adapter Anthropic/OpenAI SSE, usage/cost, config và bench trong worktree nhánh la-brain.
- 10 unit test PASS. 3 lượt ảnh mẫu lúc 18:57–18:58, TTFT Sonnet 15,272 s; Haiku 2,824 s; Gemini 1,889 s; tổng ước tính 17,668625đ / ngân sách 1.000đ. Không gọi thêm.
- Bằng chứng: `server/brain/bench-20261022.json`. Giá lấy /pricing theo nhóm claude_code, gemini; adjustment=1. Hệ số cũ 0,5 là metadata. Chủ dự án chưa đối soát usage.
- T0.3 đã chuẩn bị theo L-07: schema sessions_version=1 (tên trường chính xác schema_version), agents object, pane, launch_args, enabled; la-verify false, không chạm w1:pN.
- Chưa bật service/timer, chưa restart agent hoặc reboot. Chỉ đọc trạng thái herdr của team.
- T0.3: 12 test giả PASS, dry-run PASS. Tiếp: T2.2 contract + bench TTFT 8 lượt/model ≤300đ theo lead; loader L-08.
- Test: `python3 -m unittest discover -s server/brain -p 'test_*.py' -v`.

Cập nhật 2026-10-22T19:10:31+07:00: đã commit T0.3 trên nhánh; chưa apply/cài unit. Test ops: `python3 -m unittest discover -s ops -p test_team_up.py -v`.

Cập nhật 2026-10-22T19:16:31+07:00: T0.3 156d3d0 đã được lead review/gộp. T2.2 contract nháp + loader L08 (16 test PASS) đang làm; bench 8/model có nhiều timeout 30 s, không xoá lỗi. Lead mới đổi thiết kế sang HEDGE và speculative STT; đang sửa contract, chưa triển khai runtime. Sau T2.2 làm T0.3b chờ Herdr tối đa 20 phút (TASKS đã giao). Chưa bật unit, chưa restart/reboot.

Cập nhật 2026-10-22T19:21:26+07:00: T2.2 commit c4cedd2 sẵn review. 16 test PASS; số đo/report: server/brain/TTFT-REPORT.md và ttft-*.json. Haiku4.5 8/8, p50 2.805/p90 3.357s; Sonnet và Gemini lỗi4/8; Haiku5.5 lỗi503 model_unavailable, dừng sau1. Tổng estimated+reserve166.3727đ, phần estimated62.2037đ và unknown reserved104.169đ; chờ usage. Đề nghị L11: Haiku4.5 mặc định, hedge cùngmodel3.9s; Sonnet explicit nghĩ kỹ hedgeHaiku5s; không hedgeGemini; chưa runtime. Đang làm T0.3b chờ Herdr20phút, ổn định2lần, notify/log/test; chưa bật service.

Cập nhật 2026-10-22T19:25:19+07:00: T0.3b ce8fc4e xong source/test (19 PASS), systemd verify PASS. Đã merge main. Chưa bật la-team.service, chưa apply/reboot/notify thật. Tiếp đồng bộ L-13/L-14 và code GĐ2 offline theo chỉ đạo mới.

Cập nhật 2026-10-22T19:42:18+07:00: đang T4.1. Có AsyncProvider HTTPX cancellation, BrainEngine hedge tối đa2, ledger SQLite + TurnBudgetGate L22; 11 test offline đã pass, chưa live API. Đang nối BrainSession speculation/promote theo voice c9a3295/8f2880b, cổng700ms đã do voice thực hiện. Tiếp: test session + commit gửi QA, 1 smoke thật ≤vài chục đồng. Lệnh: server/brain/.venv/bin/python -m unittest discover -s server/brain -p "test_*.py" -v.

Cập nhật 2026-10-22T19:58:46+07:00: T4.1 có BrainSession L17/L22 + RuntimeFactory + loader/schema L24; 42 test offline PASS. WIP6eaad44 đã gửi QA và giữ nguyên theo L23. Smoke1 POST thật Haiku4.5, fixture, không TTS: TTFT3.453s/tổng4.003s/cost3.04525đ estimated, runtime-smoke-20261022.json. Tổng brain tới nay187.086575đ estimated+unknown reserved (chưa usage reconcile). Chưa nghiệm thu mic→loa/G2. Tiếp: commit bản session/config gửi lead/QA, xử lý cache freshness5s với frontend, kiểm thử tích hợp trên main mới. Test: server/brain/.venv/bin/python -m unittest discover -s server/brain -p "test_*.py" -v. Không bật/start service hay reboot.

Cập nhật 2026-10-22T20:05:43+07:00: T4.1 review: 9bfb0d9 thêm BrainSession/runtime/config/schema/45test; commit kế tiếp L26 xác nhận ảnh mỗi draft +3test =48 PASS. API ctx.request_frame(reason,timeout)->Frame|None, unchanged phải cập nhật last_confirmed_mono. Voice b2ac9dd/5a175b5 API tương thích, max_turn_s0. L25 giữ deadline khipromote +watchdog12s từfinal chưaaudio. Đã gửi lead/QA, tiếp hỗ trợ tích hợp trên main, sửa phát hiện review; không tựgộp main hay bật service.

Cập nhật 2026-10-22T20:13:01+07:00: merge main40efb13 vào la-brain. 5d51b1a thêm app_adapter.make_brain_factory(conf), schema parse_config(dict,path), test qua wiring thật và nới L25 timing (50brainPASS). Commit kế tiếp sửaảnh1280px +test, startup-20261022.json. Chạy /home/duckcy/work/live-assistant/.venv/bin/python -m server.app --config config/config.toml từ worktree: voice/brainreal, HTTP200, WS welcome4profiles/pong;0LLM0TTS, đãCtrl-C tiến trình của mình. Tiếp: hỗtrợ QA/lead integration, không sửa server/app. Test: venvchung python -m unittest discover -s server/brain -p "test_*.py" -q.

Cập nhật 2026-10-22T20:42:19+07:00: T4.11 xong source/test, commit ec801af trên main nền fe36c3a. L27: config/schema/defaults SessionPolicy/TurnBudgetGate/BudgetLedger40đ, ngày20000đ. L28: is_deep_thought dùng hai từ đầu sau normalize, nhận nghĩ kĩ/kỹ kể cả NFD/dấu câu, không sửa Vĩ kĩ. Theo QA forward sentences_total/sentences_played/deferred/failed_segs, thiếu thìnull.57test brainPASS;13test tích hợpPASS,3ca cap20 cũ giao QA T4.12. Tái tính C01 request98815466 reserve17.7896875đ đúng3739inputbound+160maxoutput, cost7.26375đ estimated, tỷlệ2.4491; ghi T4.11-NOTES.md. Không API thật. Tiếp: lead review/gộp rồi QA test T4.10+T4.11; không tự merge nhánh voice. Lệnh: /home/duckcy/work/live-assistant/.venv/bin/python -m unittest discover -s server/brain -p "test_*.py" -q.

Cập nhật 2026-10-22T20:57:04.628887+07:00: T5.1 đang làm sau main4431a86. Parser VC01..12, cờ voice_commands mặc định false; đang nối runtime và test offline. Lead đã chốt VC09 one-shot và VC12 chỉ chữ sau stop. Voice d65ae19 có finish_control + was_speaking, chờ main gộp. Chưa gọi API. Tiếp: test trạng thái/chi phí/reentrant ctx callback, commit gửi review.

Cập nhật 2026-10-22T21:12:09.256522+07:00: T5.1 commit 3e881f7 trên nền main97c815c, sẵn review. Parser VC01–12 và runtime ctx controls/stop/profile by=voice; cờ voice_commands=false, VC13/14 chưa làm. One-shot nghĩ kỹ theo chốt lead 20:45; stop chỉ chữ sau hiệu lực. Test 82 brain + 17 integration PASS, có AppSession/VoiceBridge/SpeechStream thật và provider/TTS giả, không API. Metadata assistant_done thêm seg_status/unplayed_segs/reason, giữ counts/deferred/failed_segs, thiếu null; cancel_reason đến lần speech.cancel đầu do brain gọi. Chi tiết server/brain/T5.1-NOTES.md. Tiếp: lead review/gộp, QA nghiệm thu GĐ3; giữ cờ tắt trước G2. Đã nhờ frontend thêm FakeVoice.finish_control; voice thật d65ae19 đã trong nền, metadata mới tương thích 170f789. Lệnh: /home/duckcy/work/live-assistant/.venv/bin/python -m unittest discover -s server/brain -p "test_*.py" -q.

Cập nhật 2026-10-22T21:26:12.868368+07:00: T5.6 đang làm trên 3e881f7 (T5.1 lead đã review). Có WIP ObservePolicy/Observer/JSON parser và ledger cửa sổ trượt trong worktree, chưa commit/test đủ. Contract frontend d794a40 đã đọc, yêu cầu invalidate ngay khi ảnh đổi/ẩn, reset kèm source/baseline/revision và opt-in observe_set; chờ họ xác nhận. Cờ observe=false, L31 tuyệt đối không API thật. Tiếp: test fake clock/counters/reserve/unknown/nhiều phiên/restart và hủy quan sát nhường user; cập nhật brain.md rồi commit review.

Cập nhật 2026-10-22T21:38:32.291303+07:00: WIP T5.6 92eff69 đã commit đúng nhịp, CHƯA review/gộp. 109 test đã qua trước khi thêm ca real SpeechStream; ca mới phát hiện dấu ; chia một câu thành 2 TTS, đã xin voice feed_sentence API (chờ). Contract frontend d794a40 + các chỉnh invalidate/reset/opt-in đã gửi, chờ xác nhận. Có ObserveAccounting ledger bền vững và 27 test mới clock/counters/unknown; config observe=false. Bước tiếp: nhận API/contract, sửa test SpeechStream, test tích hợp và cập nhật brain.md. Không API thật theo L31.

Cập nhật 2026-10-22T21:51:35.153346+07:00: T5.6 đã merge main cdda7c7 (frontend be24519, voice c46e13b + giá TTS mới). 116 test brain PASS, có AppSession/VoiceBridge/SpeechStream thật với HTTP/TTS/frame/ACK giả, 1 câu quan sát = 1 đoạn TTS; metadata sai revision chặn LLM. Contract đã xác nhận trực tiếp với frontend. Đang chạy test tích hợp và rà cuối trước commit review; observe=false, không API theo L31. Test: /home/duckcy/work/live-assistant/.venv/bin/python -m unittest discover -s server/brain -p "test_*.py" -q.

Cập nhật 2026-10-22T21:53:45.327179+07:00: T5.6 commit ac1d133 sẵn review, bao gồm 92eff69 và đã merge main cdda7c7. 116 test brain +23 integration/WebSocket PASS offline. Contract frontend be24519 đã chốt, SpeechStream.feed_sentence c46e13b bảo đảm một đoạn TTS. Observer/ObservePolicy + ledger cửa sổ trượt bền vững, unknown không release, metadata/hash, cờ observe=false. Chi tiết server/brain/T5.6-NOTES.md; QA inject clock qua BudgetLedger, provider qua BrainEngine, Observer(autowake=False) + tick. Bước tiếp: lead review/gộp rồi QA test bản gộp; OBS-B/D/E chưa chạy, không có quyền API mới theo L31. Test: /home/duckcy/work/live-assistant/.venv/bin/python -m unittest discover -s server/brain -p "test_*.py" -q; pytest tests/integration server/app/tests/test_brain_that.py::test_brain_that_voice_gia_go_chu server/app/tests/test_observe.py -q (temp trong server/brain).

Cập nhật 2026-10-22T22:05:08.522278+07:00: T4.25 commit68ff299 review: cancel/timeout LLM settle estimated input message_start, thiếu dùng request bound; output usage cuối hoặc UTF8/3. Trace metadata usage/basis/bytes không text.123brainPASS;22integrationPASS/1kỳ vọngunknowncũ QA đã nhận. Artifact server/brain/t4.25-recost-20261022.json, notes T4.25-NOTES.md: projected655,800652đ (+8,51%) khi cả4cancel thiếuusage, không coi là nghiệmthu. KhôngAPI/khôngsửaledgerthật. T5.11 đã đọc spec, merge main617c27a; chưa code/chưa tạo data/memory. Tiếp chốt contract frontend và làm store/controller/config/test bằng thư mục tạm; memory=false.

Cập nhật 2026-10-22T22:20:25.763050+07:00: T4.25 68ff299 đã gộp main và QA sửa expectation test. Đã merge main fd679d0. T5.11 WIP chưa commit: MemoryStore/schema/policy/controller, ledger memory_groups, config memory=false, nối VC13/14; chưa test mới, 123ca cũ chỉ fail2expect parser VC13/14 chưa hỗ trợ (sẽ cập nhật). Contract UI v2 ở brain.md mục9 worktree đã gửi frontend. Kho chỉ tạo khi mastertrue, test sắp dùng tmp; chưa đụng data/memory thật. Tiếp: test store atomic/symlink/retention/epoch, quota concurrent và runtime/ACK/sources; chốt UI. Lead22:19 giao xen observe rate_limit +retry_at_ms, đang làm. Lệnhtest venvchung unittest discover server/brain test_*.py.

### 2026-10-22 22:28:00 +0700 — WIP T5.11 đã lưu bền
- Nhánh `la-brain-wip-t5.11`, commit `4b550f6`; chưa review, chưa có bộ test memory mới. Không merge WIP. Đã xoá đúng stash 2d9393b8 của mình sau commit, quay về `la-brain` (`0b274f5`).
- Ưu tiên T5.15: cost.last theo lượt, cộng dồn event TTS đến muộn, hour_rate thật; offline/HOLD API. Bước tiếp: chốt shape với frontend, cài tracker và test.

### 2026-10-22 22:35:36 +0700 — ưu tiên T4.33
- T5.15 WIP `fa7eb0f` nhánh `la-brain-wip-t5.15`: tracker/ledger mới, chưa tích hợp hay test. Không stash.
- T4.33: tạm heavy=Haiku, không huỷ HTTP LLM đã gửi; detach/drain rồi settle usage cuối, vẫn tối đa2 HTTP/session. Không header có deadline và unknown trần; input+cache0 fallback request_bound. Test offline bằng SSE giả.

### 2026-10-22 22:48:12 +0700 — T4.33 đang kiểm cuối
- Engine pump độc lập/drain, heavy=Haiku, header8s/idlebyte30s/drain90s/max4 cấu hình được. Caller cancel không đóng HTTP; provider đóng sau drain; usage0 fallback có basis. WARNING + notice không nội dung.
- 127 brain +98 subtest đã PASS trước bổ sungschema/cap6/heartbeat. Broadcheck phát hiện5 integration QA cũ assert close ngay; đã báo la-qa. Đang chạy lại toànbrain+app fake sau sửa tương thích port và race fixture TTS. Không API/không sửa ledger thật.
- T5.11 WIP4b550f6 ở la-brain-wip-t5.11; T5.15 WIPfa7eb0f ở la-brain-wip-t5.15, không stash. Tiếp theo commit T4.33 gửilead/QA, rồi T5.15.

### 2026-10-22 22:50:17 +0700 — bàn giao T4.33
- Commit `f2a1fec` sạch, không amend; lead/QA đã nhận. Bằng chứng/lệnh test: server/brain/T4.33-NOTES.md;137 test+103subtest PASS. Còn5 integration QA cũ phải cập nhật L36, không phải proof shop.
- Bước tiếp: lấy WIP `fa7eb0f` của T5.15 vào la-brain rồi tích hợp CostTracker theo lượt/late drain/voice.cost; chốt shape đã gửi frontend22:30. T5.11 tiếp tục pause. HOLD API.

### 2026-10-22 22:55:20 +0700 — T4.33 hash cuối
- `7b2f550` nhánh `la-brain-t4.33-followup` parent `f2a1fec`, không lẫnWIPcost; lead/QA đãnhận. Reason idle_30s/drain_90s/pool_full; notice1/60s; SSEhỏng/message_stop vẫn đọcEOF. 133brain+104subtest,11QA,7appfake PASS.
- Đã quay la-brain và merge followup trên WIPcost3be2c4c, tiếp T5.15. Lead chỉ merge nhánhfollowup cho tới khi costxong.

### 2026-10-22 23:11:42 +0700 — bàn giao T5.15
- Hash đầy đủ: `d283102ff708e7ce34fd8793482ae76319ee7ae8`, nhánh `la-brain` sạch, đã merge main `9a3b0e0` (merge `3621bf5`). Không chứa WIP memory. Lead/QA/frontend đã nhận hash cụ thể. Gộp toàn hash này; không chỉ cherry-pick 7d4dc89 vì tracker/ledger có ở commit trước 3be2c4c.
- `cost.last` theo turn, model thật/hedge/tokens, LLM/TTS theo engine, tiền draft bị bỏ là phần con, tổng VND/credit và estimated/unknown. TTS và drain muộn cập nhật lượt cũ; rows khi resume. session qua nửa đêm, hour_rate cửa sổ 3600s toàn ledger. Không ghi nội dung vào ledger.
- Contract docs/contracts/brain.md mục9; NOTES server/brain/T5.15-NOTES.md. Test: .venv chung chạy pytest server/brain tests/integration server/app/tests/test_brain_that.py::test_brain_that_voice_gia_go_chu server/app/tests/test_observe.py, TMPDIR/--basetemp trong server/brain. 181 test+104subtest PASS; sau bổ sung ca VoiceBridge thật và observe mapping, focused30 test+15subtest PASS. Không API/GPU/key/ledger thật.
- Hai test observe theo lead22:59 dùng ManualTimers cho deadline engine (frame/cooldown vốn FakeClock), callback đổi ảnh đặt trước tạo task; test hedge đợi Event đủ2HTTP thay sleep70ms.
- Phụ thuộc frontend `2654680` đồng bộ UI/contract, `f3940e2` cho riêng voice.cost đi qua AppSession sau Stop; nếu chưa gộp, ledger vẫn có tiền nhưng event engine/upsert TTS muộn có thể bị bỏ. Lead đã được nhắc gộp cả hai.
- T4.33 `f2a1fec` + `7b2f550` đã main; HOLD L-36 vẫn hiệu lực. Không chạy thử API dù một request.
- T5.11 vẫn PAUSED theo lead22:22: nhánh `la-brain-wip-t5.11`, commit `4b550f6`, chưa review/test memory mới. Không stash. Nhánh `la-brain-wip-t5.15`/fa7eb0f chỉ checkpoint cũ, bản hoàn chỉnh ở d283102.
- Bước tiếp: chờ review/QA T5.15, xử lý lỗi offline nếu có; chỉ trở lại T5.11 khi được điều phối lại.

### 2026-10-22T23:23:31.662348+07:00 — L-37 test cấu hình, tiếp T5.11
- Đã merge main aa9f578. Commit riêng sạch `d4a2a7004e0e9c3f7f84bec518652cc78c1825db`, chỉ test_config.py đối chiếu chuỗi TTS với TOML, không cố định coral ở đầu. Lead đã nhận hash; 11 test +21 subtest PASS (`pytest -q server/brain/test_config.py`, TMPDIR/basetemp trong server/brain). Không API.
- T5.11 được lead23:16 cho tiếp tục từ `la-brain-wip-t5.11`/`4b550f6`; chưa lấy WIP vào nhánh hiện tại. Bước tiếp: khôi phục WIP, giữ cost/drain mới, bổ sung test memory với thư mục tạm; memory=false, không đụng data thật.

### 2026-10-22T23:33:13.824421+07:00 — T5.11 đang kiểm; hai patch xen riêng
- WIP memory 4b550f6 đã cherry-pick thành1a475e1, giữ cost/drain L36, contract memory chuyển mục10. Nhánh chưa sạch để gộp; không merge đầu nhánh lúc này.
- Hai commit riêng đã gửi lead CHERRY-PICK: 2ecff9b (cost.last/rows.tts_text_sent,9test PASS) và8ce5445 (apply_settings dict/keyword, policy riêng từng phiên, áp từ lượt mới;26test+70subtest PASS).
- Memory:36test store/quỹ/controller mới PASS; toànbrain178test+112subtest PASS trước hook. Đang thêm AppSession/VoiceBridge/HTTP giả +test race/ACK và schema/doc; dữ liệu chỉ trong thư mục tạm server/brain. HOLD API; memory=false; không đụng data thật.
- Test: venvchung pytest server/brain/test_memory_*.py (TMPDIR/--basetemp trong server/brain).

### 2026-10-22T23:47:18.170941+07:00 — T5.11 kiểm cuối; T5.25 câu chữ xen
- Memory hoàn thiện1ea7a8b, followup2cf3e9d, đã merge main c2ff5de có VieNeu. Chưa gửi hash final vì đang kiểm rộng. Không GPU/server8770/API, CUDA_VISIBLE_DEVICES=; QA giữ GPU soak từ23:43.
- Bản trước PASS225test+121subtest; runtime/store mới37PASS. Sau merge, hai ca test_cancel_cost cũ lệ thuộc20ms bộc lộ khi CPU bận: đã dùng ManualTimers cho firsttext/total. Thử áp ManualTimers cho hedge không đúng vì hedge vẫn dùng wait_for thật, gây vòng đợi test; đã SIGINT đúng pytest riêng PID916050 sau xác minh cwd/argv. Không đụng tiến trình khác. Đã sửa ca hedge: lượt kế tắt hedge rõ theo scope, không chờ timer giả cho hedge. Tiếp chạy lại kiểm CPU offline.
- Lead23:45 giao câu chữ T5.25 theo316fb2a: sửa6dòng brain, commit riêng và gửi hash; đang làm trước kết thúc memory.

### 2026-10-22T23:50:34.463511+07:00 — bàn giao T5.11
- Hash cuối sạch `4c0071704969a635e4b534be3bf29fa6edf7891e`, nhánh la-brain. Đã merge main `c2ff5de` có VieNeu. **Đây là bản T5.11 đã hoàn thiện để review toàn nhánh**, gồm WIP4b550f6 đã khôi phục thành1a475e1 và các commit hoàn thiện sau; không chỉ cherry-pick4c00717 vì phần chính nằm ở1a475e1/1ea7a8b.
- MemoryStore/controller/quỹ/schema/VC13–14: nháp RAM, xác nhận mới lưu, quản lý/xóa cục bộ, epoch chống task/cache cũ hồi sinh;30ngày/20bản,dirs0700/files0600, không ảnh/audio/raw transcript/key. VC13 khôngLLM, VC14 khôngảnh; nguồn userfinal +ACKassistant cùngprofile; TTS/drain muộn cập nhật cost.
- Cờ memory=false, không tạo kho thật. Chưa có duyệt Q1–Q4, chưa MEM-A/C/live/shop. Nhánh gửi một ghi chú cũ cho LLM phân tích thêm chưa có thao tác trong UIv2, đã báo lead; không tự gửi kho vào context.
- Bằng chứng cuối: **235test+121subtest PASS**,19,00s, gồm45test memory mới. Notes `server/brain/T5.11-NOTES.md`; contract `docs/contracts/brain.md` mục10. Lệnh: CUDA_VISIBLE_DEVICES= venvchung pytest -q server/brain tests/integration server/app/tests/test_brain_that.py::test_brain_that_voice_gia_go_chu server/app/tests/test_memory.py server/app/tests/test_settings.py, TMPDIR/basetemp trong server/brain.
- Test old drain: firsttext/total dùng ManualTimers; ca hedge tắt hedge ở lượt kế để kiểm riêng khả năng mở lượt khi drain, tránh CPU bận tạo thêm attempt. Lần thử timer giả cho hedge trước đó đã ngắt đúng pytest của mình; bản cuối không còn vòng chờ đó.
- Patch xen riêng đã báo lead: `d4a2a70` testconfig L37;`2ecff9b` tts_text_sent;`8ce5445` settings hook (frontend đã kiểm chéo971b2d6);`f5b0940` câu chữ T5.25 (45test+76subtestPASS), cũng nằm trong HEAD cuối. Không áp/gộp vào main từ phía brain.
- QA giữ GPU từ23:43 khoảng65phút; brain khôngGPU,không8770,khôngpreload,khôngAPI. Bước tiếp: lead review/gộp SAU soak, QA test Store tạm qua RuntimeFactory(memory_store=...), giữ HOLD.

### 2026-10-22T23:58:38+07:00 — OBS/MEM fake-clock sau review
- Commit sạch `6a3395e1ac61579815af532a8cb5b59cb7ddaf76` trên `4c00717`; chỉ 3 file test và T5.11-NOTES.md, không đổi runtime. Lead đã review T5.11 và dự kiến gộp toàn hash sau soak; có thể gộp thêm followup này.
- 8 ca mới: TTS muộn giữ cửa sổ riêng sau khi hold nhóm hết hạn/mở lại SQLite; nửa đêm giữ quỹ giờ; wall rollback/reboot giữ hold bảo thủ; sửa xác nhận gia hạn ghi chú 30 ngày nhưng đọc không gia hạn; clock rollback không đổi file/epoch; ảnh/nhãn OBS chống lặp qua SQLite restart và hết đúng 3600 s, không kéo dài khi bị chặn.
- Bằng chứng: focused 39 PASS; toàn brain 199 test +121 subtest PASS,19,71 s. Lệnh: CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q server/brain; TMPDIR/--basetemp đặt trong thư mục tạm server/brain. Không API/GPU/Whisper/VieNeu/8770/data thật.
- Bước tiếp: chờ lead gộp sau soak và QA kiểm độc lập; HOLD API/GPU vẫn còn, không tự khởi động service/server. Không còn WIP của lượt bổ sung test này.

### 2026-10-23T00:11:17+07:00 — T4.41 hoàn tất offline, GIỮ CHƯA GỘP
- Commit riêng `09369bbb0984acb83c61dd0463a90849fdcb0fd0` trên6a3395e; nhánh sạch. **Lead chỉ gộp tới6a3395e cho T5.11 sau soak; KHÔNG merge HEAD la-brain lúc này**, vì T4.41 cần giữ lại để đo cùng prompt v4.
- Cờ brain.policy.frame_change_hint=false, schema boolean; bật mới thêm dòng “Ảnh hiện tại khác ảnh lượt trước”/“Ảnh giống lượt trước”. So epoch/seq của khung được xác nhận với lượt hỏi LLM chốt trước cùng hồ sơ. Không có metadata/ACK/ảnh thì không đoán; draft bỏ không làm mốc; promote mới cập nhật; stop/disconnect xóa. Không thêm ảnh/history/transcript.
- 8 test runtime metadata + test config; focused21test+30subtest PASS. Kiểm rộng252test+121subtest PASS,19,08s: CUDA_VISIBLE_DEVICES= venvchung python -m pytest -q server/brain tests/integration server/app/tests/test_brain_that.py::test_brain_that_voice_gia_go_chu server/app/tests/test_memory.py server/app/tests/test_settings.py; TMPDIR/basetemp tạm trong server/brain. Notes server/brain/T4.41-NOTES.md.
- Không API/GPU/8770/data thật; chưa đo cải thiện G05/C05. Bước tiếp: chờ lead review và lịch đo khi mở API; không tự bật cờ hay chạy server/service.

### 2026-10-23T00:26:38+07:00 — T4.42 plan/prototype, GIỮ CHƯA GỘP
- Commit riêng `82cdf762c92f922faf5fd7ee828034b31f60def5` trên T4.41/09369bb. **Chỉ merge tới6a3395e cho T5.11 sau soak; không merge HEAD**. Cả T4.41 và T4.42 chờ lead cho gộp/đo. Nhánh sạch.
- Plan server/brain/T4.42-PLAN.md: không khẳng định nguyên nhân phí, phải chủ dự án đối chiếu shop + lead GO mới. Đo đúng1 request/lần, fallback tắt, không TTS shop/retry, chờ EOF + usage trước lượt kế; thử2requestfallback phải GO riêng. Không tự dùng grant cũ.
- Prototype config brain.policy: sonnet_enabled=false; sonnet_model=claude-sonnet-5-5; sonnet_fallback=false; sonnet_fallback_after_s=5; sonnet_turn_cap_vnd=100 (đề xuất chưa duyệt). Bật mới override model nghĩ kỹ; bỏ speculation Sonnet, chỉ gửi final. UI thinking_deep. Haiku không chạy từ đầu, N tính từ primary bắt đầu gửi sau reserve; lỗi rỗng cũng không mở sớm. Tối đa2attempt, Sonnet thua/stop/timeout vẫn drain theo L36.
- TurnBudgetGate.total_cap_vnd giữ bucket chung primary/fallback/TTS sau promote, kể cả reserved/unknown; không bảo đảm phí shop khác dự toán. RuntimeFactory chỉ yêu cầu giá Sonnet khi bật. Không đổi flow thường khi cờ false.
- Bằng chứng: 10 ca mới HTTP SSE giả/ManualTimers + kiểm rộng262test+127subtest PASS,24,51s. CUDA_VISIBLE_DEVICES= venvchung pytest -q server/brain tests/integration server/app/tests/test_brain_that.py::test_brain_that_voice_gia_go_chu server/app/tests/test_memory.py server/app/tests/test_settings.py; TMPDIR/basetemp tạm trong server/brain. Không API/GPU/8770/key/data thật.
- QA T4.44 báo VC14 masterfalse: memory_summary giữ phiên; memory_summary_stop thông báo chữ rồi dừng, không parseVC12. Đã xác nhận khớp ý định runtime, không sửa code.
- Bước tiếp: lead review plan/cap và quyết định thời điểm gộp/đo; HOLD API/GPU còn hiệu lực. Không còn WIP lượt này.

### 2026-10-23T00:33:17+07:00 — cập nhật quyết định và nguồn chênh lệch shop
- Đã đọc cây chính docs/decisions.md L-38/L-39/L-40: ngưỡng/quỹ/nghiệm thu observe và memory được chủ dự án duyệt; thay thế ghi chú “chờ duyệt Q1–Q8” trước đây. Mặc định vẫn tắt, người dùng tự bật; L-40 app.inhibit=suspend, không tự sửa phần app. Duyệt thiết kế không đồng nghĩa đã nghiệm thu OBS/MEM.
- Theo tin lead00:32 (brain chưa tự xem ảnh shop): usage lúc22:25 có nhiều gemini-2.5-flash không stream, khoảng2,6k input/tới1,9k output,15–58đ/request cùng key; lead xác nhận Live Assistant không gọi model này. Đây là bằng chứng nghi chương trình khác dùng key, chưa đủ phân bổ toàn bộ6.840đ; không quy cho phí hủy Sonnet.
- HOLD mọi API vẫn còn tới khi chủ dự án xác nhận hoặc có key riêng và lead mở lại. Không đọc/đổi key, không sửa ledger hay bật Sonnet. T4.42/82cdf76 giữ chưa gộp; cap100đ còn đề xuất. T4.41/09369bb cũng chưa gộp. Head82cdf76 sạch, không thay code/cờ trong lượt cập nhật này. Chờ hash T4.43 nếu cần review chỉ đọc; khôngGPU/8770 trong soak.

### 2026-10-23T00:36:41+07:00 — comment config L-41
- Commit riêng `d3248d67872b057bf7bb75fb1dc0c73d042955d7`, chỉ2comment config/config.toml. Memory đã duyệt L-39, observe đã duyệt L-38; bật cờ tổng ngay sau nghiệm thu G2 theo L-41. Giá trị cả2vẫnfalse. TOML parse trước/sau bằng nhau PASS; không cần chạy lại suite cho comment.
- Lead cherry-pick RIÊNG hash này nếu cần gộp: parent có T4.41/09369bb và T4.42/82cdf76 chưa được gộp. Không merge HEAD la-brain. Không API/GPU/8770. Nhánh sạch; tiếp chờ review T4.43 khi có hash.

### 2026-10-23T00:59:14+07:00 — T4.46 đang kiểm đường tiền
- Harness mới trong server/brain/test_money_pipeline.py: AppSession/VoiceBridge/SpeechStream/BrainEngine/AsyncProvider/SQLite thật, TTS và HTTP SSE giả.6lượt normal/hedge/drain/discard/unknown; VieNeu0/OpenAI/Piper0. Tổng16,01761đ, unknown7,5đ; backendPASS, duplicatevoice.cost không đếm2lần.
- money_table_node.mjs import nguyên cost-table.js pin cd4af5d, DOM port tối thiểu; rows/replay/CSV/custom-rate PASS. Firefox riêng profile trong dự án không khởi được (already-running + userns EPERM; không đụng processQA). La-frontend đã replay25tin vào Firefox thật qua trang ws=0/cổng8783 CPU-only,6dòng/CSV16,01761 khớp; đang xin artifact bền trong dự án.
- Đang viết báo cáo các khác biệt do làm tròn voice.cost/ô bảng và giới hạn CSVthiếusession_id. Chưa sửa runtime/web. WIP chưacommit, chưa đủ30phút. KhôngAPI/GPU/model/8770; soakvẫngiữ.
- L-42 mới: key chungABSlides; requestsGemini22:25 xác nhậncủaABSlides, phầnlớn6840đkhôngcủaLA, nghi phíhủySonnetgầnnhưsai nhưngchưađolại. HOLDđếnkhichủdựánchọnkeyriênghoặcchungđốisoáttay; giữdrain. BáocáoG2-03 phải so theo từngrequest/model/timestamp, khôngdùngdelta toànkey làmtiềnLA.

### 2026-10-23T01:07:11+07:00 — T4.46 hoàn tất, chờ review
- Commit riêng `88a9d0f7a84c44e95a4c588654278369c515c515`; nhánh sạch. Lead **cherry-pick riêng**, không merge HEAD vì parent chứa T4.41/09369bb và T4.42/82cdf76 đang giữ. Chỉ thêm5file server/brain, không đổi runtime/web.
- Test real AppSession/VoiceBridge/SpeechStream/Brain/AsyncProvider/SQLite với HTTP SSE/TTS/ACK giả;6lượt thường/hedge/drain/discard/LLMunknown/TTSunknownsauStop. Ledger→cost.last/rows→moduleweb→CSV khớp16,01761đ, unknown7,5đ; trùng event không cộng2lần, rows resume đúng, đổi tỷgiá2000 đúng, token/model đúng.
- Artifact fixture SHA256 df8ff3314591181c368dd89a66e23766a841e0dc56e4c92917b6b378f105b383. Web pin cd4af5d/blobfd68f82; frontend Firefox thật commit0a5e583 trong web/tests/artifacts/t4.46. Đã đọc Git artifact và đối chiếu CSV Firefox=Node từng trường, fixture byte-identical. Không cần chạy lại Firefox.
- Báo cáo server/brain/T4.46-REPORT.md: voice.cost làm tròn lệch0,00089đ cho2requestshop fixture; ôUI lượt4 1+0,6≠1,5 do làm tròn; tổngcreditô0,0050≠tổngphiên0,0049. CSV thiếu session_id/phien, tỷgiá hiện tại áp lại dòng cũ. Không sửa frontend; đề nghị lead chốt cải thiện xuất/chú thích. G2-03 vẫn chưa nghiệm thu; L42 phải đối soát usage riêngLA, không dùngdelta key chung.
- Kiểm rộng CUDA_VISIBLE_DEVICES= pytest server/brain tests/integration +app fake/memory/settings:263test+127subtest PASS19,96s, temp trongserver/brain. Sau bổ sung assert token/model/status, `CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m unittest server.brain.test_money_pipeline -q` PASS. Test tự chạy Node, khôngHTTPthật/key/GPU/model/8770/data thật.
- Bước tiếp: lead review/cherry-pick sau soak, gộp riêng artifact frontend0a5e583; xử lý phát hiện nếu có. Không tự bậtAPI/Sonnet/cờ tính năng hay sửa main. Không WIP/stash còn lại.

### 2026-10-23T01:12:04+07:00 — kiểm tiếp CSV T4.48
- Commit riêng `50cd8a9`, parent88a9d0f; cherry-pick sau88a9d0f, không merge HEAD có T4.41/42 đang giữ. Chỉ test/harness/report brain.
- Pipeline real runtime giả chạy cả web pin cd4af5d (CSV cũ) và a52be6f (CSV mới): session_id/turn thay luot, bỏ comment# cuối, kiểm tỷ giá từng dòng; tổng16,01761đ và token/model đúng. Tin chỉ đổi tổng không đổi dòng cũ, upsert lượt thì đổi hệ số, phiên mới giữ dòng cũ ở2000 và dòng mới3250;7cặp session/turn không trùng. PASS0,454s.
- Artifact T4.46 fixture/Node/Firefox0a5e583 giữ nguyên; bằng chứng web mới là Node, không gắn nhãn Firefox mới. Report thêm mục T4.48: rows nhận lại sau server đổi tỷ giá vẫn dùng tỷ giá tin resume, chưa phải lịch sử backend.
- Test: CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m unittest server.brain.test_money_pipeline -q. Không API/GPU/model/8770. Nhánh sạch; bước tiếp lead review/cherry-pick sau soak, frontend giữ quyền schema/câu chữ.

### 2026-10-23T01:47:46+07:00 — T4.47 key riêng, sẵn gộp
- Nhánh hiện tại **la-brain-t4.47**, commit sạch `434ac2502cec52fd51fa5dd0afaa8d114141177d` từ main dcddcb7 (sau a906929/2f6102a). Không chứa T4.41/T4.42 chưa duyệt. Nhánh la-brain giữ nguyên50cd8a9; chưa merge/rebase/amend nó.
- `server.brain.credentials.SHOP_KEY_PATH` = đường dẫn ~/.config/shopaikey/live-assistant.key, chỉ một giá trị được schema chấp nhận. Đổi config.toml cả brain/tts +SCHEMA. Phát hiện AsyncProvider và provider sync vẫn đọc cứng key cũ nên đã chuyển cả2 sang hằng số chung; nếu chỉ sửa config thì runtime vẫn dùng key ABSlides.
- Test offline xác nhận brain/tts/nested path từ chối key cũ/pathkhác; parse không đọc file; mock Path.read_text kiểm đúng đường dẫn ở2provider, dừng trướcHTTP. Toàn brain202test+129subtest PASS16,67s; sau đổi tên module từkey_paths sangcredentials để tránh ignore *key*,16test config/adapter PASS0,158s. CUDA_VISIBLE_DEVICES=, temp trongserver/brain.
- Lệnh test: CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m unittest server.brain.test_config server.brain.test_app_adapter -q. Không đọc key thật, không stat/copy/đổi key cũ hay key mới; khôngAPI/GPU/8770. Không tự gỡHOLD; lead giữ quyền probe/GO, voice tự sửa defaults trong phần sở hữu.
- Bước tiếp: lead review/gộp nhánh sạch/hash này, phối hợp commitvoice; chạy thật chỉ theo lead. Đã báo phát hiệnproviderkeycứng trướccommit.

### 2026-10-23T01:59:20+07:00 — T4.41 ứng viên B, sạch trên main mới
- Commit `83193f5febd0fb10a440eb9f70d2393d5611ead2`, nhánh hiện tại **la-brain-t4.41-candidate-b**, parent chính xác2b12ddc. Lấy riêng09369bb bằng cherry-pick --no-commit rồi giảiSCHEMA, không rebase/amend lịch sử cũ, KHÔNG gồm T4.42/82cdf76.
- Config frame_change_hint=true theo lead01:57; code default khi thiếu khoá vẫnfalse. Giữ key riêng Live Assistant và mọi thay đổi main; docs/schema/test kỳ vọng config đã bật cho ứng viênB. Không đổi promptv4/JPEG, phần này lead dựng ứng viên.
- 23test frame/config PASS; kiểm rộng256test+129subtest PASS20,67s: CUDA_VISIBLE_DEVICES= venvchung pytest -q server/brain tests/integration server/app/tests/test_brain_that.py::test_brain_that_voice_gia_go_chu server/app/tests/test_memory.py server/app/tests/test_settings.py (temp trongserver/brain). Không plan/policy sonnet_ T4.42, không API/key/GPU/8770/data thật.
- L43 theo lead01:58: API mở bằng key riêng nhưng GO riêng cho mỗi lần chạy, mỗi lúc1slot; hiệnQA giữ slotA8–10phút. Không tự dùng grant mới này gọi API, không đổi code main. Chỉ cập nhật file điều phối theo quy tắc.
- Bước tiếp lead nhận hash dựng ứng viênB khi slotcho phép; chưa chạy/đánh giá chất lượngG05/C05. Nhánh sạch, không WIP. la-brain/50cd8a9 và T4.42 cũ giữ nguyên, không gộp đầu nhánh đó.

### 2026-10-23T02:38:16+07:00 — T4.51/L44 +T4.52 đang kiểm cuối
- Nhánh la-brain-t4.51 từ main5811957; chưacommit, chưa30phút. Không chứa T4.41/42 ứngviên. Engine đổi deadline12s khi chọn chữ đầu thành sent_mono(winner)+total_after_text_timeout_s30; schema >=total_turn và<=30. Output timeout chỉdetach/drain, usage khôngđổi. L25 watchdog12s từfinal vẫnđộc lập; promote khôngreset.
- Timers thêmmonotonic/reschedule context; ManualTimers và provider timeout_factory hỗtrợheader/byteidle giả, sessionwatchdog dùngengine timer. 8ca mới test_after_text_deadline.py: G05A9,7/12,5;N01draft2,94/promote4,067/EOF12,8;idle;12chưachữ;30cap;mốchedge;L25khôngaudio;promotekhôngreset. 67test+50subtest5fileliênquan PASS3,62s trước broad. Harness ban đầu bịchờ SQLite worker bằng500yield quángắn, đãsửa guard chờI/O vàcleanup; không phải failruntime.
- T4.52: test_runtime dùngManualTimers+releaseEvent; test_session cốđịnh monotonic_ns cho450ms, engineManual+Event, bỏtuổiảnh khỏiL22, chờtaskfinal thayguard3s. Chưa chứngminh lặptải tới lúc ghi này.
- Lead02:34 trảslotB; đang pytest server tests -m 'not gpu and not live_api', CUDA_VISIBLE_DEVICES=, TMPDIR/basetemp trongserver/brain (execsession31767). Chưafail. Sau đó kiểm lặp2ca dướiCPUload cục bộ, kiểm lại timerfixture mới bổsung cancellationcounter. Không API/key/GPU/8770; chỉtestloopback cổngtạm fake. Tiếp ghi sốcuối, commitreview gửi lead/QA.

### 2026-10-23T02:41:32+07:00 — T4.51/T4.52 gửi review; tiếp T4.60/T4.61
- Commit sạch f60bca698da56c394e9f2ca9f7d6b922c21c7189 nhánh la-brain-t4.51, parent5811957; không T4.41/42. Lead/QA đã nhận. Notes server/brain/T4.51-NOTES.md: G05A/N01, L25chưaaudio, trần30từwinnerrequest, khôngresetpromote, drain/costgiữnguyên.
- Test broad1012+137subtestPASS149,79s,4GPUdeselected; sau chỉnhfakecounter vàđợiwatchdog notice,focused61+15subtestPASS4,67s. 2caflaky50vòng/ca dưới1CPUworker/affinityCPU0,100PASS11,296s;workerđãdừng. KhôngAPI/GPU/8770.
- Lead02:40 giaoT4.60offline: claude_group mặcđịnh +model→group,preflightreject modelthiếutrongnhómđãkhai. Haiku5.5 cóclaude_code_max(in1/out5),claude_max_2,claude_discount;KHÔNGclaude_code theo bảngleadđọc pricing_version a42d372ccf0b5dd13ecf71203521f9d2 trước02:40 (giờ03:0xtrướcsaiđãrút). KhôngtựfetchAPI/pricing.
- T4.61 cùnglượt: header_ms từsend→responseheaders, attempt_endtrace allowlist, khôngnộidung. Bước tiếpxemruntimegroup/trace/provider, thêmconfig/test;commitriêngkhônglẫnT4.51. ProbeT4.60 phần2 đúng1request ảnhfixture,max_tokens60,cap20đ,usagebefore/after,503stop;CHƯA GO nênchưagọi.

### 2026-10-23T02:55:03+07:00 — T4.60 offline/T4.61 đang kiểm
- Trên f60bca6, WIP chưa commit. cost.model_groups mapHaiku5.5→claude_code_max; claude_group vẫndefault. Runtime pure resolve_model_rates vàpreflight trướcledger/provider; chỉactive primary/hedge, failmissing/duplicate/invalid giá, khôngdònhómkhác. Policy vẫnHaiku4.5. Tracegroup theo model vàpricingversion.
- AsyncProvider phát StreamEvent headers với elapsed_s, monotonic injectable;engine ghiheader_ms vàoattempt_end, OperationalTrace allowlist. Nullkhôngheader/portfakekhôngbáo;0headerngay;503/drainvẫncósố. Không rawheaders/nộidung.
- Focused58test+61subtestPASS2,08s. New test_model_groups.py vàtest_header_timing.py. Testnoheader lộwait_drained quaykín khi gather(taskdone) trả ngay trước callbackgỡpending;fixawaitsleep0 saugather, testpass. Diagnostic/testtimeout trướcfix tạo5tmpdirledger của mình trongserver/brain, sẽdọnđúngcácdirđónếu khôngđangchạy. Khôngđụngfilesngườikhác.
- Tiếp docs/schema/contract, kiểmbrain+integration rồicommitriêng gửi lead/QA. T4.60probechờGO, khôngAPI/key/GPU/8770. L43mỗi1slot; chưa cóGOprobemodel5.5.

### 2026-10-23T03:00:15+07:00 — T4.60 phần offline/T4.61 sẵn review
- Commit sạch `9538a1e72047af68453086a99d96aa74132f6520` trên nhánh `la-brain-t4.51`, parent `f60bca6` (T4.51/T4.52 đang review); không chứa T4.42. Worktree sạch, không WIP/stash.
- `[cost.model_groups]` khai Haiku 5.5 → claude_code_max; model không override dùng claude_group. Pure `resolve_model_rates` kiểm giá/model/nhóm duy nhất trước tạo ledger/provider; không tìm nhóm khác. Mapping chưa dùng không bắt buộc có giá. Policy vẫn Haiku 4.5, nhóm giá không chứng minh quyền gọi/kênh thật.
- `attempt_end.header_ms` từ trước mở stream tới response header; null nếu chưa có header, 0 hợp lệ; cả lỗi HTTP và drain đều giữ số. AsyncProvider inject monotonic, event headers nội bộ; không ghi raw headers/nội dung/key. Trace group theo model.
- Ca no-header phát hiện wait_drained có thể quay kín khi gather task đã done trước callback gỡ pending; thêm yield sleep(0), không đổi drain/cost. 5 thư mục tạm chẩn đoán của mình đã kiểm và dọn đúng file, không đụng dữ liệu thật.
- Test: focused 58 + 61 subtest PASS 2,08 s; kiểm rộng 267 + 154 subtest PASS 27,38 s. `CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q server/brain tests/integration server/app/tests/test_brain_that.py server/app/tests/test_memory.py server/app/tests/test_settings.py`; đặt TMPDIR/basetemp trong server/brain. Notes: server/brain/T4.60-T4.61-NOTES.md.
- Bước tiếp: lead review/gộp hash theo thứ tự sau f60bca6; QA test bản sạch. T4.60 phần 2 CHƯA GO: đúng 1 streaming request ảnh fixture/max_tokens 60/cap 20đ, usage trước/sau; 503 dừng không retry. Chưa gọi API/pricing/usage, chưa đọc key, không GPU/model/8770.

### 2026-10-23T03:05:56+07:00 — T4.60 probe đã dừng; đồng hồ loop.time sẵn review
- Nhánh la-brain-t4.51 đã fast-forward a36de7c. Probe commit `c1c06b47a05a4edacdadece92aefda9897060a72`; sửa đồng hồ commit RIÊNG `b867b3dd3aaca9c7551a34c194b4cf8c0b181856`. Worktree sạch. Lead chưa gộp khi soak.
- GO lead03:01 đã dùng đúng1POST lúc03:03:30, Haiku5.5, docs-02 JPEG90/1280x720, câu hỏi đúng, profile viet-tai-lieu của D02 và system thật main009c526, max_tokens60; không history/STT prompt/đáp án mẫu. Có1GET pricing và2GET shop_usage trước/sau. Chỉ key riêng, không key cũ/GPU/TTS/8770.
- HTTP503 sau330,465ms header; không chữ/usage, TTFTnull. Shop usage12,6442cent cả trước/sau (delta0đ). Ledger request aa5e6c97-355b-4e2d-a8ca-72e735ec2f87 unknown18,7403125đ bằng reservation<=20; không coi là tiền shop đã thu, không tự release. Lệch phần trăm null, không chia0. Snapshot sau ngay lập tức có thể chưa phản ánh cập nhật trễ; không poll thêm. Không khẳng định nguyên nhân503/kênh.
- Bằng chứng `server/brain/T4.60-PROBE.md`, `t4.60-probe-20261023.json`, `probe_t460.py` có fence kết quả tạo exclusive +hook chặn POST thứ2. KHÔNG xoá fence/chạy lại. Slot API đã trả lead, cần GO mới cho mọi lần tiếp theo. Haiku4.5 vẫn mặc định.
- b867b3d: Timers.monotonic dùng asyncio.get_running_loop().time(), cùng đồng hồ asyncio.timeout.reschedule; fake timers không đổi. Regression test loop clock lệch epoch10000s; 24test PASS1,71s: CUDA_VISIBLE_DEVICES= venvchung pytest -q server/brain/test_after_text_deadline.py server/brain/test_runtime.py server/brain/test_header_timing.py, TMPDIR/basetemp trongserver/brain. Không chạy cả server vì chỉ2file, đang soak.
- Bước tiếp: lead review hai hash riêng và quyết định model/đối soát; không API thêm, không tự gộp main. Đã gửi báo cáo503 ngay khi nhận, không retry/đổi model.

### 2026-10-23T03:10:07+07:00 — T4.69 chuẩn bị xong, chờ lead
- Nhánh hiện tại **la-brain-t4.69**, commit sạch `e187a6b747af2af94228d79653f92f198c709282`, nền main1a1acd1. Không chứa probe c1c06b4 hoặc loop.time b867b3d (hai hash đó còn ở la-brain-t4.51). Không gộp main khi Soak4.
- Credentials allowlist: SHOP_KEY_PATH live-assistant.key giữ nguyên; BRAIN_KEY_PATH live-assistant-brain.key chỉ ở brain.key_path. Schema chấp nhận ~ hoặc absolute tương đương, từ chối key cũ/pathkhác; TTS và nested key_path chỉ key hiện tại. Loader không mở/stat key. RuntimeFactory truyền chọn lựa vào AsyncProvider, sync provider cũng nhận key_path; thiếu/rỗng/lỗi không fallback.
- Config/config.toml không đổi; chưa tạo/đọc key mới, chưa bật Haiku5.5, không API/GPU/8770. Lưu ý usage mặc định của voice chọn key TTS; nếu tách key thì probe LLM phải chụp đúng key brain, không lấy delta TTS thay thế. Chi tiết server/brain/T4.69-NOTES.md.
- Test liên quan35+84subtest PASS0,94s; toànbrain236+194subtest PASS11,82s. Test mới đổi tên từ test_key_selection.py sang test_credentials.py vì ignore *key*, không force-add tệp key; nội dung không đổi. Lệnh: CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m unittest server.brain.test_credentials -q. Mọi Path.read_text key đều mock, HTTP MockTransport; temp trongserver/brain.
- Bước tiếp: lead review/hash, giữ nhánh chưa gộp/chưa bật theo T4.69. Không có GO API tiếp theo. C1c06b4/b867b3d đã gửi trước, lead nhận và sẽ gộp sau soak. Worktree sạch.

### 2026-10-23T03:25:50+07:00 — T4.75 sẵn review, vẫn giữ riêng
- Nhánh hiện tại **la-brain-t4.75**, commit sạch `0f3291c82b11dce134cd417d83eb08fa674fe19d`, parent main400fc86. Chưa gộp/chưa bật; không đổi main trong Soak4.
- Config thêm [brain.model_requests."claude-haiku-5-5"] thinking={type="disabled"}. Không đổi policy/modelHaiku4.5 hoặc body4.5. Bảng strict<=64model: chỉ thinking disabled và output_config.effort low/medium/high; sampling/khoá lạ/adaptive bị từ chối. Haiku5.5 thiếu disabled chặn loader/request_body trước key/HTTP. Optional effort không gửi mặc định.
- RuntimeFactory chuyển bảng vào AsyncProvider, body chọn theo model thực tế; provider sync truyền model_requests qua request_body. Fake factory giữ chữ ký cũ. Parser không cần sửa: tests sync/async bỏ thinking/signature/redacted, chỉ text tới người dùng/trace, giữ đủ usage. Clock giả thinking2s/text5s=>TTFT5s, thinking không chọn winner.
- Bằng chứng server/brain/T4.75-NOTES.md và test_request_policy.py. Focused50+83subtest PASS0,86s; toànbrain237+176subtest PASS11,43s. Lệnh CUDA_VISIBLE_DEVICES= venvchung pytest -q server/brain, TMPDIR/basetemp trongserver/brain. Không key thật/API/pricing/usage/GPU/8770.
- T4.69 vẫn ở la-brain-t4.69/e187a6b; probe c1c06b4 và loop.time b867b3d ở la-brain-t4.51. Khi gộp T4.69+T4.75, giữ cả key_path và model_requests ở constructor AsyncProvider +partial provider_factory, không bỏ một bên. Đã ghi notes/báo lead. Không tự gộp nhánh chuẩn bị.
- Bước tiếp lead review/sắp thứ tự gộp sau soak. Probe mới cần GO và truyền model_requests từconfig; không chạy lại probe cũ đã503/fence. Worktree sạch, không WIP/stash.

### 2026-10-23T04:44:18+07:00 — T4.78 script sẵn review, chưa GO chạy thật
- Nhánh hiện tại **la-brain-t4.78**, commit sạch `b4fe690ef53c5089c688b7663a2d13c9246a84f7`, nền main88c46b9 (v5). Chỉ3file mới server/brain: bench_t478.py, test_bench_t478.py, T4.78-PLAN.md. Không sửa runtime/config/main.
- Plan mặc định offline đọc system/profile/cases/config thật MAIN, C03/D02/G01/D01 ×A1280x720/B1456x819 Lanczos JPEG90 ×3,24request dự kiến; AB/BA/AB xen kẽ, mỗi lượt history rỗng/no frame hint, câu nguyên văn, không STT/đáp án vào request. Model Haiku4.5, max_tokens theo config hiện160. Pin hashes PNG/JPEG/system/config/cases/runner +mainrevision.
- Live chỉ --run với --go-ref + --expected-plan khớp. Fence cố định MAIN/server/brain/runtime-data/t4.78.started.json exclusive/fsync trước network, không được xoá/chạy lại. Kết quả t4.78-result.json cạnhscript. POST tuần tự không hedge/retry; một pricing GET, usage trước/sau đúng keybrain, không mặc địnhkeyTTS.
- Quỹ run300đ qua bucket chung ledger thật; trần ngày cũng áp; unknown/reserved vẫn tính, hếtquỹ không mởrequestkế. Lỗi/503/thiếuusage dừng, không bù đủ24. Direct provider đọcEOF, active30s chuyển drain90s không hủy sớm; idle30s hoặc drain90s đóng/unknown +WARNING. Reserve ảnh1456 chỉ công thứcbench, không nới jpeg_dimensions runtime.
- Artifact giữ nguyên câu trả lời fixture, HTTP/header/TTFT/elapsed/usage/tiền/quick_check+summary8cặp. Must_include NFC/casefold/whitespace giữ dấu, chỉ kiểmchuỗi khôngnghiệmthu; D02/G01 must_include không kiểm trực tiếp mẫu/Sổtay, phải chấmmanualnguyênvăn.
- 13test+2subtest PASS4,06s, syntax/diffcheckPASS. Lệnh CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q server/brain/test_bench_t478.py, TMPDIR/basetemp trongserver/brain. Test provider/parser thật+HTTP/key/usage giả+ledgertạm;24body/delta97,5đ khớp;cap300/ngày;503/missingusage;fence/GO/hash;drainEOF vàtrần bằngtínhiệugiả.
- Chưa tạo fence thật/đọc key/gọi API/pricing/usage/GPU/8770; CHƯA có GO, đợi T4.56 và GO riêng. Bước tiếp lead reviewhashscript; lập lại plan/hash trước run vìmaincóthểđổi. Worktree sạch, không WIP/stash.

### 2026-10-23T05:12:19+07:00 — T4.78 đã chạy và bàn giao kết quả
- Nhánh hiện tại la-brain-t4.78, commit báo cáo `213c704d67a2a58496caf27cf7ad33f1f03170fc`, parent scriptreview b4fe690. Worktree sạch. Script/test/PLAN giữ nguyên byte so với b4fe690, không thay khi chạy.
- GO riêng la-lead05:06, chạy đúng --go-ref 'la-lead 05:06 T4.78' --expected-plan d06f93e8e425c9d6571b1ad8430318e2c09971ec9ca4a5d3b99319990fa811b9. Plan/prompt/profile v5 từmain eb25b0675b7bbbd79b4689b331700e2f53f75800. Lượt05:06:34.234→05:07:57.914+07; date xác nhận tiến trình exit0 05:07:57+07, đã báo TRẢ SLOT API leadngay sau. KhôngGPU/8770.
- Đúng24POST/24HTTP200, đủ3 mỗi4case×2variant, khôngretry/hedge/lỗi/unknown. 1GETpricing và2GETusage keybrainriênglive-assistant.key. Ledger205,942750đ estimated/shopdelta200,551đ; lệch+5,39175đ (+2,6885%), trần300đ. Snapshotshopngaycuốilượt, chưađốisoátrequestUIshop, khôngGETthêm. Fence MAIN/server/brain/runtime-data/t4.78.started.json giữ nguyên, cấmxoá/chạy lại.
- InputB tăng361token ởmọi12cặp. A input25950/out782/cost97,045đ; B input30282/out645/cost108,89775đ. TTFT p50/p90/max A2,318/2,856/2,871s, B2,382/3,024/3,032s (p90nearest-rank). Không phải mic→loa/G2toànvòng.
- T4.78-REPORT.md +T4.78-ANSWERS.md (24câu nguyênvăn, kiểm từngký tự vớiJSON), t4.78-result.json/t4.78-plan-20261023.json/t4.78-analysis-20261023.json. Allsource/artifacthash/24ID/matrix/tiềntừngusageDecimal/unknown0 kiểmPASS offline.
- Quan sát sơ bộ đểla-pochấm: D02 A dùngmàu/mầu3lần, B dùngmẫu3lần nhưngcả6vẫn'lựa chọn' thay'lượt'. G01 phủnhậnnhãn ởR21(A),R13(B). Quickmustinclude G01cả6passchuỗi khôngchứngminhđúng; C03/D01 cầnchấmsố/ý/điềukiện. Không kếtluậnphóngảnhđạt haytựđổiconfig.
- Bước tiếp leadreview/gộp vàgiao la-pođọc T4.78-ANSWERS.md. Không cóGO chạytiếp, khôngAPIthêm. Dùngscriptplanmodechỉkhicần, không--run. Không cầntestlại mã khôngđổi; kiểmartifactđãPASS.

### 2026-10-23T05:34:52+07:00 — T4.84 sẵn review
- Nhánh la-brain-t4.84, commit sạch `d5ae816f2ad2cd54756f9dda71c1decc6c71636b`, nền main6551d85. Không gồm các nhánh thử nghiệm khác; chưa gộp main.
- Ledger.reserve_with_reason lấy reserved/duplicate/budget/speculative_cap trong transaction; public reserve vẫn bool. TurnBudgetGate.reserve_hedge chỉ hoãn do bucket40, chờ promote rồi reserve lại ngày cùng id. TrackedGate giữ mapping tiền. TTS reserve không đổi.
- Engine dừng attempt chưa gửi khi cancel/winner/deadline, không đưa vào nhóm drain và không gửi muộn. HTTP đã gửi giữ L36; giữ hai attempt, hedge3,9, deadline L44/L25. TTFT từ lúc gửi sau admission.
- 73 test liên quan PASS: test_deferred_hedge10, runtime/session/after_text_deadline41, cancel_cost/drain_notice13, cost_tracker9. N03 timer giả 0/3,9/4,07/8,021/8,2 thành công; daycap/race/cancel/winner/deadline cũng qua. Notes server/brain/T4.84-NOTES.md và contract brain.md có chi tiết.
- Lệnh: CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m unittest server.brain.test_deferred_hedge -q. Chỉ test lẻ khi E đang chạy, không cả server, API, key thật, GPU, port8770.
- Đã dùng Herdr gửi lead hash và nhờ la-voice review chéo. Tiếp nhận review, sửa bằng commit nối tiếp nếu có; lead tự gộp/đo thật khi có GO. Không WIP/stash.

### 2026-10-23T05:37:25+07:00 — T4.84 review chéo ĐẠT
- La-voice báo d5ae816 ĐẠT, không lỗi chặn; xác nhận admission transaction, Event/promote race, cùng id không trùng reservation, giới hạn ngày và tương thích budget TTS. Theo báo cáo reviewer (không phải lượt chạy mới của la-brain): 73 test brain, 35 test speaker/bridge, 34 test integration PASS, CUDA_VISIBLE_DEVICES=, worktree tạm đã gỡ.
- Hai góp ý không chặn, chưa triển khai: (a) huỷ hedge chưa gửi đúng lúc thread SQLite commit reservation thứ hai vẫn giữ unknown ở mức trần; có thể cân nhắc settle 0 final nếu chứng minh chưa gửi HTTP; (b) hành vi có từ trước: ngày hết thì reserve khoản 0đ cũng bị từ chối, nên VieNeu/Piper/local_reply không phát được. Chờ lead quyết định việc riêng và phạm vi thay đổi, không tự nới chính sách.
- Commit d5ae816 giữ nguyên, worktree la-brain-t4.84 sạch; không test lặp/API/GPU/8770. Tiếp: lead review/gộp và cấp GO riêng nếu cần đo thật. Test tái hiện: CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m unittest server.brain.test_deferred_hedge -q.

### 2026-10-23T05:54:00+07:00 — T4.85 sẵn review
- Nhánh sạch la-brain-t4.85, commit `a6ec83df1307a14841fb87d77bafc7c413e5515c`, nền main4d1b9fa; 9 file thuộc brain/contract, chưa gộp main.
- L47: ledger chỉ bỏ kiểm hạn mức tiền cho khoản đúng0; id trùng/số tiền lỗi vẫn chặn, khoản dương giữ admission. Observe/memory request0 bỏ trần tiền nhưng giữ nhóm/rate. local_reply bỏ chốt snapshot blocked để Speaker thực sự thử giọng0; deep_next hết tiền không đặt cờ nghĩ kỹ nhưng có thể đọc câu báo.
- BudgetLedger.reserve_hedge và TurnBudgetGate.reserve_hedge dùng unsent_on_cancel: cancellation khi admission chưa trả chứng minh chưa HTTP; callback sau SQLite settle0final nếu reserved, không xóa dòng. TTS/primary reserve thường giữ unknown; HTTP đã gửi giữdrainL36.
- 9 test mới: zero/day/hour/bucket/invalid/id/group; thread barrier trước/sau SQL commit; session+TrackedGate cost.last final0 với chỉ1HTTP; AppSession+VoiceBridge+Speaker thật và localTTS giả vieneu_local/Piper phátPCM khi ngày hết, khôngLLM. 51 related PASS2,210s; toànbrain+app360PASS+163subtest79,74s. Notes server/brain/T4.85-NOTES.md.
- Phần2 bỏ theo lead05:49: bản nguyênmain351PASS+156subtest93,26s; riêngdeferred+voice_that11PASS. Lead cũng351PASS; lỗi trước trùng reviewvoice chạy song song, không có traceback, chưa kết luận nguyên nhân và không sửa test/app.
- Test: CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q server/brain server/app --basetemp=server/brain/.test-t485-after. Thư mục basetemp do mình tạo đã dọn sau test; logs .test-t485-before.log/.test-t485-after.log giữ nội bộ ignored.
- Đã gửi hash lead và nhờla-voice review, nói rõla-brain đã dừngtest đểkhôngchồngsuite. Tiếp nhận review/sửa commit nối tiếp nếu cần; khôngAPI/key/GPU/8770, khôngGO mới. Không WIP/stash.

### 2026-10-23T06:01:24+07:00 — T4.85 brain đạt; chờ sửa chuỗi TTS phía voice
- La-voice review a6ec83d: phần brain ĐẠT. Theo báo cáo reviewer: 83 test liên quan OK; memory_budget + memory_runtime OK. Không phải lượt test mới của la-brain.
- Giới hạn bằng chứng: test local_reply của brain dùng từng engine giả vieneu_local/Piper riêng lẻ, chưa chứng minh cả chuỗi VieNeu → shop → Piper. Không coi mục tiêu L47 toàn vòng đã hoàn tất.
- Reviewer tìm lỗi server/voice/speaker.py::_attempt: shop bị budget_denied đặt race.stop và seg.error=budget dù VieNeu0đ còn chạy; VieNeu chậm vẫn có audio nhưng báo lỗi sai; VieNeu chết thì Piper0đ không được thử, không có câu phát. Shop không bị gọi, trần tiền vẫn an toàn.
- La-voice sở hữu và đang sửa: bỏ tầng không đủ ngân sách, thử tầng sau; chỉ báo budget nếu không tầng nào phát được. Đề nghị gộp bản sửa voice cùng hoặc trước a6ec83d. Chờ hash voice và lead điều phối kiểm tích hợp, tránh hai suite voice chạy song song.
- Giữ nguyên a6ec83d trên la-brain-t4.85, worktree sạch. Không API/GPU/8770 hay test mới. Lệnh brain khi cần: CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m unittest server.brain.test_zero_budget -q.

### 2026-10-23T06:08:40+07:00 — Đã có hash voice bổ sung L47
- Cặp cần gộp: voice `8c533b10725ec6de56bf2d5bb49b899aaec338d1` cùng hoặc trước brain `a6ec83df1307a14841fb87d77bafc7c413e5515c`. Đã đọc diff speaker.py; từ chối ngân sách ghi riêng từng attempt, không race.stop; chỉ báo budget khi mọi tầng đã thử đều bị từ chối và không có winner.
- Theo báo cáo la-voice: 3 ca mới VieNeu chậm không báo lỗi sai, VieNeu chết → Piper phát, mọi tầng trả tiền → budget đúng1lần. Voice263PASS; app96PASS/1fail test_voice_that; ca đó riêngpass và nềnmain638c085 cũngfail. Đây là báo cáo owner, không phải lượt test mới của la-brain; chưa chạy bản ghép hai hash.
- Không kết luận đã xử lý lỗi app chập chờn. Lead điều phối gộp/test tích hợp, tránh suite voice chạy song song; quyền quyết định gộp vẫn của lead. Main lúc đọc dd82433, chưa có cặp này. Worktree la-brain-t4.85 sạch, không đổi code hoặc chạy API/GPU/8770.

### T4.88/T4.89 — đang làm sau reboot (giờ ghi bên dưới)
- Nhánh la-brain-t4.88 từ main e8b634b; chưa gộp main, không API/GPU/8770. T4.88 hook catalog stat-only 3 model, model→key riêng đúng L-48; policy primary/hedge chụp theo lượt, không đổi heavy hoặc lượt cũ.
- Đã thêm góp ý 07:50: Haiku5.5 hậu tố ngày kế thừa thinking disabled; lỗi đọc key thành key_unavailable, 0đ final trước HTTP, không hedge và notice rõ. TTS giữ key hiện tại. Test chỉ mock key/HTTP, ledger tạm.
- 26 test +72 subtest đầu PASS; thêm race hedge timer giả, catalog suite 11 +10 subtest PASS. Đang chạy CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest -q server/brain server/app (venv ở gốc main); chưa có kết quả toàn bộ.
- Tiếp theo: hoàn tất review/test, gửi hash sạch T4.88 cho lead và frontend (test app owner 87af5f1). Sau đó dựng candidate T4.89 từ la-cand-haiku55 + main mới, Sonnet between_tools/effort≤high, chưa probe khi chưa GO riêng.
2026-10-23T07:56:25+07:00

### 2026-10-23T07:57:32+07:00 — T4.88 bàn giao
- Hash sạch aba0c22b5db4c772b7ec757290a36703b305e940 trên la-brain-t4.88; full brain/app384+235subPASS73,98s; bổ sung race/alias suite24+72subPASS0,68s. Lead/frontend đã nhận hash, frontend sẽ test87af5f1. Không sửa main/code app/web.
- Tiếp T4.89 nhánh ứng viên từ la-cand-haiku55, đưa main mới và T4.88 vào, Sonnet between_tools. Không probe trước GO riêng.

### 2026-10-23T08:04:31+07:00 — T4.88/T4.89 bàn giao sau reboot
- T4.88 sạch: la-brain-t4.88 HEAD409cc37ddd9ca49f838864795e2433cb7e5bb5b9 trên aba0c22. Voice review đạt, đã sửa fallback cố địnhSHOP cho model ngoài bảng theo lead07:59; test25+72subPASS. Frontend ghép87af5f1 đang kiểm owner. Không gộp main.
- CWD hiện nhánh la-brain-t4.89, HEAD14feb653f25496c5a4194e7718871b3622e452b7. Từ la-cand-haiku55/8b428d0, merge main mới28878bb và T4.88. Code ứng viên gồm checkpoint6dc19f4 và final8d5ceeb, cần review toàn hash14feb, không cherry riêng cuối. Không có82cdf76/T4.42; không stash/WIP chưa commit.
- Sonnet light+hedge, key thường; between_tools+effortmedium, giá nhómclaude_code; heavy giữH4.5, Haiku5.5disabled. Bản main không bị đổi. PLAN server/brain/T4.89-PLAN.md có đề xuất1POST/30đ/max60/docs-02JPEG90/khônghedge/fence/usage theo key; CHƯA GO, CHƯA API.
- Test CUDA_VISIBLE_DEVICES=: request/parser22+59subPASS0,63s; config/key/groups50+133subPASS1,25s; full brain/app390+262subPASS/1FAIL105,32s (launcher thiếu dòng forced-kill, exit0 và hết worker). Ca launcher riêngPASS2,78s, owner frontend đã nhận; không tự sửa app. Main mới sau test chỉ ops/TASKS (T4.90), không đổi code brain/app.
- Bước tiếp: lead review ứng viên/cấp GO1request riêng; không tự probe hoặc mở32ca. Không dùng GPU/8770, không đọc key thật. Lệnh test request: CUDA_VISIBLE_DEVICES= TMPDIR=$PWD/server/brain/runtime-data/test-t489 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q --basetemp=server/brain/runtime-data/test-t489/pytest-next server/brain/test_sonnet_request.py server/brain/test_model_catalog.py.

### 2026-10-23T08:13:16+07:00 — probe Sonnet5.5 đã commit, GO hai model kế
- HEAD e3b0b70064f5cb74ee0de29e414a7fe9a46bf9b7 trên la-brain-t4.89; xem T4.89-PROBE.md/artifactJSON. Fence thật runtime-data/t4.89.started.json phải giữ. Không chạy lại. Đúng1POST đã tiêu, shop8,164đ, ledger39,349375unknown, khôngtext/drain90. Lead08:11 coi kênhkhôngdùngđược.
- GO mới08:11: đúng2POST nối tiếp Sonnet5 disabled và Sonnet4.6 khôngthinking, D02/JPEG90/system/profile main/max60,50đ/request, fence riêng/usage trước-sau mỗi. Cần testoffline và preflightreserve; khôngnới cap nếu giá cache làm vượt50. Chưa gọi hai requestmới. Không server/GPU/STT/TTS/hedge/retry.

### 2026-10-23T08:23:24+07:00 — hai probe đã commit, ứng viên F đã bàn giao
- Báo cáo5.5: e3b0b70064f5cb74ee0de29e414a7fe9a46bf9b7. Báo cáo5/4.6: aff88cd4b2ed9367d6a0ddaac6666bb1fa9beafb, nhánh la-brain-t4.89. Đúng3POST tổng ba GO, khôngretry:5.5no-text/drain90,5header_timeout8s,4.6HTTP200/TTFT7,336s/đúngD02. Delta shop riêng8,164+8,164+12,246đ; usage giảm0,39đ ở hai khoảng giữa, nên không cộng delta riêng thành số billing cuối. Ledger5.5/5unknown39,349375mỗi;4.6estimated27,0855. Fence cả3 ở main/server/brain/runtime-data, TUYỆT ĐỐI khôngxóa/chạy lại. SlotAPI trả08:15:59, khôngcóGOcho brainchạy thêm.
- CWD hiện nhánh sạch la-brain-cand-f, HEADd386ea33485cec14980f70ff28fdad5db44ed76f, parentmain21efd25 (47043d3 T488gộp). CandidateFkhôngmang configSonnet5/5.5củanhánhtrước. Light/lighthedge4.6,keythường,no thinking,heavyH4.5; configcapsoạn60, schema≤60, code defaultvẫn40, ngày20000. Thêm4.6catalog đểresetUIhoạtđộng. Khôngsửaapp/web/maincode.
- Test full391+235subPASS74,50s, config49+133subPASS1,02s, F3PASS0,34s. Lệnh CUDA_VISIBLE_DEVICES= TMPDIR=$PWD/server/brain/runtime-data/test-t489 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q --basetemp=server/brain/runtime-data/test-t489/pytest-f-full server/brain server/app. Tất cảfake/offline, temptrongproject.
- Đãgửi lead vàla-qa hashF; đọc server/brain/T4.89b-CANDIDATE-F.md. Caveat: D02max160reserve52,67925+TTSshop10,5>60 nênshopTTS cóthểhoãn,local0đvẫnqua; settingsđãlưucóthểghiđèdefault4.6,QAkiểmactualtrace. Bước tiếp leadreview/GOchoQA32ca, khôngtựchạy API/GPU/8770. KhôngWIP/stash; khônggộpmain.

### 2026-10-23T08:39:38+07:00 — Cập nhật ghi chú launcher T4.91
- CWD ở nhánh la-brain-t4.91-notes, HEAD 10b4bb58c1470736f82c256235ee1845ef965df2, từ nhánh báo cáo la-brain-t4.89/aff88cd. Chỉ sửa server/brain/T4.89-PLAN.md; ứng viên F d386ea3 giữ nguyên.
- Đã xác minh b01fd4f thuộc main 9e5264c và đọc báo cáo owner docs/spike/t4.91-test-launcher-chap-chon.md: trùng nhãn worker giữa hai suite, đã sửa nhãn UUID và SIGINT mặc định; launcher không đổi. Bằng chứng owner: cặp song song cũ fail 6/6, mới pass 6/6, app 100 pass. Không nhận đó là test do brain chạy.
- PLAN giữ kết quả lịch sử 390 pass + 262 subtests / 1 fail và isolated pass; ghi rõ lỗi test đã xử lý trên main, không biến lần cũ thành pass. git diff --check đạt, worktree sạch; không chạy lại test/API/GPU/8770 vì chỉ đổi tài liệu.
- Main chưa có T4.89-PLAN.md: commit này cập nhật nhánh báo cáo, lead tích hợp khi nhận báo cáo; không gộp toàn nhánh ứng viên Sonnet vào main. Bước tiếp chờ lead. Kiểm tài liệu: git show 10b4bb5 -- server/brain/T4.89-PLAN.md.

### 2026-10-23T08:41:12+07:00 — Gói bằng chứng Sonnet sạch để lead gộp
- Nhánh hiện tại la-brain-t4.89-evidence; HEAD b4d914ba80c6ca81ef606f3957f07185dfe29d82, parent main 24d03f605fc736851218ed24a55f061ca93f8bd7. Chỉ 7 file trong server/brain: T4.89-PROBE.md, T4.89-NEXT-PROBES.md, T4.89-PLAN.md (giữ sửa T4.91 ở 10b4bb5), T4.89b-CANDIDATE-F.md, ba JSON probe 5.5/5/4.6.
- Đầu cả4tài liệu nêu kết luận sau F: 5.5/5 không ra chữ; 4.6 có8/10request không header8s theo báo cáo QA c78aa18 đã gộp24d03f6. F d386ea3 giữ làm tham chiếu, không gộp. Các cấu hình/lệnh/test trong tài liệu là lịch sử, không phải GO mới; nhánh không mang config/request_policy/runner/test.
- Kiểm: cả3JSON parse được và byte-identical với nguồn10b4bb5; đúng allowlist7file; git diff --cached --check đạt trước commit, worktree sạch sau commit. Không chạy test ứng dụng, API, GPU hoặc8770. Lead nhận hash để gộp riêng gói bằng chứng.
- Bước tiếp chờ điều phối. Lệnh kiểm: git show --stat b4d914b; git diff b4d914b^ b4d914b --check. Giữ mọi fence probe, không chạy lại.

### 2026-10-23T09:09:06+07:00 — T4.92 probe xong, đang dựng H/T4.94
- Báo cáo T4.92 sạch aa0469198baf8de003305d35c47fe1c9a01eef0f trên la-brain-t4.92 (eb61444 cấu hình giáMax/key hiện tại, ebb2828 runner/fence mới GO09:01). Đúng2POST, H5.5 trước H4.5; slot trả09:03:28.945824. Không retry. Fence đầu GETpricing ReadError post0 giữ nguyên; fence mới mỗi model cũng giữ nguyên.
- H5.5 HTTP200/TTFT3,525s, chữ mẫu/lượt đúng nhưng max60 cắt giữa câu. Usage input4/cacheWrite2562/output60,ledger11,396125đ, shop tức thời4,082đ; giữa2probe shop tăng7,3125đ, suy đoán tiền về trễ nhưng không phân bổ cưỡng bức. H4.5 HTTP200/TTFT2,946s vẫn đọc mầu/lựa chọn; usage2250/78 dù gửi max60;ledger17,16đ/shop8,58đ. Cả hai giữ Max theo đính chính lead09:04, không factor tay.
- Hiện la-brain-cand-h từ main939a87a + merge T4.92 + app fixture b14b5d9. Chưa commit config H cuối: H5.5 light/lighthedge thinking disabled/max160; heavyH4.5; key hiện tại mọi model/L49; giáMax; cap40/ngày20000. Không API/GPU/8770. Đang full brain/app offline, session8461; lệnh chọn glob trực tiếp server/brain/test_*.py rồi server/app, CUDA_VISIBLE_DEVICES=, TMPDIR/basetemp trong runtime-data/test-t492.
- T4.92 kiểm50+133subpass; runner5+2subpass. Full brain trước fix:281pass+235sub/9fail4error, tất cả T4.78 đọc main config cũ; đã sửa ROOT worktree và fixtureMax,13+2subpass. H request/candidate10+22subpass. App100/100 theo owner frontend ghép eb61444+b14b5d9.
- Tiếp: chốt full test H, merge main docs mới nếu cần, ghi T4.94-CANDIDATE-H.md, commit sạch gửi lead/QA để GO riêng32ca. Không tự chạy batch.

### 2026-10-23T09:11:06+07:00 — H/T4.94 bàn giao sạch
- HEAD ce593675ec9263d7ba0a8b882075c278ab88c9db trên la-brain-cand-h; commit config H b16fa20, gộp main298165f sau test (chỉ docs/decisions L49 + điều phối). Nền code main939a87a gồm T4.93 voice; thêm app fixture b14b5d9 của frontend. Toàn bộ H cần lấy hash ce59367, không cherry riêng commit cuối merge.
- Báo cáo hai probe commit trước tại aa0469198baf8de003305d35c47fe1c9a01eef0f trên la-brain-t4.92; JSON nguyên câu trả lời/usage/bốn snapshot. Key đã chuyển nhómMax, GETpricing thành công09:02:21, đúng2POST hoàn tất09:03:28.945824, không GO API tiếp cho brain. Artifact đầu GET ReadError/0POST cũng giữ; mọi fence không xóa/chạy lại.
- H light/lighthedgeH5.5 thinkingdisabled,max160; heavy/heavyhedgeH4.5; giáMax cho cảhai theo đính chính lead09:04, không factor tay. L49 mọi entry model_key_paths chỉ live-assistant.key, kể cả model lạ; BRAIN_KEY_PATH còn trong allowlist brain.key_path cho tương lai. TTS không đổi, capsoạn40/ngày20000/hedge/drain/deadline giữ nguyên.
- Test397PASS+238subtest74,98s (brain+app offline CUDA_VISIBLE_DEVICES=); testrequest/candidate10+22subPASS0,50s. Lệnh: CUDA_VISIBLE_DEVICES= TMPDIR=$PWD/server/brain/runtime-data/test-t492 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q --tb=short --basetemp=server/brain/runtime-data/test-t492/pytest-h-full server/brain/test_*.py server/app. Truyền file trực tiếp để không quét runtime-data. Worktree sạch, diff --check đạt.
- Caveat: H5.5max160D02reserve21,2996875đ +TTSshop10,5 lọt40; haiLLM42,599375 nênhedgehoãn promote. H4.5heavy ởMax42,599375 vượt40 cóthểkhôngsoạntrướcfinal. Settings đãlưu cóthểghiđèdefaultH5.5,QAkiểmactualtrace/resetdefault mà khôngxóaownerdata. Usage cótiềnvềtrễ,đốisoát sau shutdown; khôngsuydelta sớm làhóađơn.
- Tiếp theo leadreview/GOchoQA22guidance+10limits; brainkhôngtựchạy API/GPU/8770. Gói này khôngmang configSonnet hoặc cap60 củaF.

### 2026-10-23T09:39:46+07:00 — T4.96 chuẩn bị, chờ hash QA
- Trên la-brain-cand-h sau ce59367; đã commit công cụ server/brain/recost_h.py và test_recost_h.py. Chỉ đọc git show từ hash QA chỉ định; verify attempt_end trong trace khớp attempts.json, sumcost khớp ledger (sai số làm tròn≤0,0002), không unknown. Chỉ tính lại H4.5 từ usage/cache; H5.5 và khoản0đ giữ nguyên. Không sửa SQLite/artifact QA.
- Giá nguồn ce59367:t4.92-pricing-go0901-20261023.json (Max2/10) và t4.78-result.json (claude_code1/5), cùng versiona42d372c; không fetch lại. Test2+5subPASS0,22s. Chưa đổi config, chưa phân tích số cuối từ WIP.
- QA chưa bàn giao hash cuối lúc09:39:16 (nhánhQA HEAD773c968 WIPguidance); đã nhắn QA xin hash. Bước tiếp chạy python -m server.brain.recost_h --source-commit HASH_QA > server/brain/t4.96-recost-h.json; nếu khớp giảthuyết mới đổi H4.5 model_groups vềclaude_code, ghi báo cáo trước/sau và testconfig. Không API/GPU.

### 2026-10-23T09:47:08+07:00 — T4.96 hoàn tất, hai hash sạch
- Ứng viên H đã đổi giá: b23cfe9e3e1f2270f9edcf0a1b87fa383b751a0d trên la-brain-cand-h; gồm công cụ014bd10, báo cáo359b100, mapping H4.5claude_code/H5.5Max. H lightH5.5/heavyH4.5/key/cap40 giữ nguyên. Kiểm41test+35subPASS5,71s.
- CWD hiện la-brain-t4.96-main, HEAD cb376f868737c94de0e6e46a14456bb1a41b97dc, parent main87557ce971870aa6c8e3690abef7f23f756f7064. Chỉ7file config mapping/SCHEMA + recost/test/reportJSON. Main vốn H4.5 defaultgroupclaude_code và H5.5overrideMax nên chỉ thêm explicit H4.5 mapping; không mang defaultH5.5/key/runner ứng viên vào main. Lead tự gộp. Worktree sạch.
- Nguồn QA8cf6fee (bao773c968), reads git show, giáclaude_code từce59367:t4.78-result và Max từce59367:t4.92-pricing-go0901, cùngversiona42d372c. Trace/attempts đối chiếuđủ: guidance27attempt (25HTTP+2hedgechưagửi costnull bằngchứngsentfalse), limits13HTTP, khôngunknown. H4.5 C04:16,016→8,008;N04:16,6205→8,31025; tổng giảm16,31825. H5.5giữnguyên.
- Guidance ledger167,0646→150,74635/shop150,7675: +10,809425%→−0,014028%. Limits ledger62,3497/shop62,3545:−0,007698%khôngđổi. Artifact QAcuối dùng62,3497, khôngphải62,3496tinđầu; trace62,349625, chênhrounding−0,000075. Báo cáoT4.96-RECOST-H.md + t4.96-recost-h-20261023.json ghi rõ. KhôngsửaSQLite/benchQA/usage; đây tínhlạioffline, khôngmeasurementmới.
- Mainpatch26test+66subPASS0,46s; JSON táilập build_report('8cf6fee...') bằng artifact hoàn toàn; diffcheckpass. Test: CUDA_VISIBLE_DEVICES= TMPDIR=$PWD/server/brain/runtime-data/test-t492 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q --basetemp=server/brain/runtime-data/test-t492/pytest-t496-main server/brain/test_t496_prices.py server/brain/test_recost_h.py server/brain/test_model_groups.py server/brain/test_config.py.
- Bước tiếp leadreview/gộp patchmain, ứng viênH giữhashb23cfe9. KhôngAPI/GPU/server, khôngGOmới.

### 2026-10-23T09:59:14+07:00 — T4.97 hoàn tất offline
- Nhánh la-brain-t4.97, HEAD 748d4e638be27cb60c2de1f84994efd64b94ebf1. Hai commit riêng: d39bd24 (mặc định H5.5 + key L49), 1087fecff3cebf5e785e0848ddd93d1b0207c37c (L02). Đã merge main08bb439 sau test; phần mới chỉ điều phối. App fixture b14b5d9 của frontend đã có ở cả nhánh và main, không sửa app production/web.
- Light/lighthedge H5.5 thinking disabled/max160; heavy H4.5. Giá H4.5 claude_code/H5.5 Max; cap40/day20000 giữ nguyên. Main trước đó còn H5.5→brain.key thiếu tệp nên đưa mapping L49 mọi model dùng live-assistant.key từ ứng viên H vào commit cấu hình. Test không đọc key thật.
- L02 đã with_frame=false ở QA H; lỗi còn lịch sử mô tả A mà pause không thêm frame_unavailable. Nay bỏ ảnh mặc định nếu pause/off/không xác nhận, thêm trạng thái vào prompt và system guard không coi lịch sử là màn hình hiện tại. Giữ textual history, không gửi ảnh cũ. Unchanged xác nhận hợp lệ vẫn dùng cache theo L26. Resume trước final thay draft mang trạng thái pause bằng request mới; không đổi deadline/drain/tiền.
- Test đúng A gửi→pause/drop cache→B chỉ phía trang, thêm retained-cache/noACK/unchanged/pause trong frame wait/resume trước final; BrainSession/Engine thật + fake provider/voice, AsyncProvider với HTTPX mock kiểm body không image block và H5.5 thinking disabled. 67+136sub config pass; 33+6sub runtime pass; toàn brain/app401+241sub PASS86,06s. Sau đó siết test vision H5.5 và tách dict rates tránh state chung; 5pass0,80s. Không đổi runtime sau full suite.
- Lệnh: CUDA_VISIBLE_DEVICES= TMPDIR=$PWD/server/brain/runtime-data/test-t492 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q --tb=short --basetemp=server/brain/runtime-data/test-t492/pytest-t497-check server/brain/test_*.py server/app. Truyền glob file trực tiếp, tránh pytest quét runtime-data khi truyền thư mục brain.
- Đọc server/brain/T4.97-NOTES.md. Worktree sạch, diff --check đạt. Bước tiếp lead review/gộp hash đầy đủ, QA đo L02 thật chỉ khi có GO riêng; offline không chứng minh câu trả lời model thật. Không API/GPU/8770, không GO tiếp.

### 2026-10-23T10:25:18+07:00 — T4.100 review chéo và sửa notice tiền
- CWD nhánh la-brain-t4.100-cost, HEAD 5b0232261ef52fbd2dc70a6fa960eacf39e76efd. Commit nhỏ riêng cost_tracker: 25f811f2fba8bc878dc9c0c753a49001e5a2553e (nền main8a17198). 5b02322 chỉ thêm báo cáo/test review. Không gộp code voice vào nhánh/main.
- CostTracker.text_sent dùng tts_request_id; test notice muộn thiếu/sai turn_id lấy đúng request gốc, lặp/resume không tăng tiền. test_cost_tracker 10pass1,04s.
- Review đúng voice5a72249 trong detached /home/duckcy/work/live-assistant/.review-t4100. 8test mới voice PASS11,39s; worker --fake CPU, socket/PID/temp chuyển vào .review-t4100/.tmp qua wrapper tempfile và XDG_RUNTIME_DIR. Không GPU/model/API/server8770.
- Hai test server/brain/test_t4100_review.py chạy trên checkout voice: 2PASS0,32s. BrainSession/Engine/Ledger/SpeechStream thật, HTTP/TTS/WS giả. Queue30s chưa M vẫn bị watchdog final+12s huỷ, voice cost0final, LLM tiếp tục drain. Sessionstop đóng iterator ngay không chờqueue. Test và báo cáo lưu bền trong5b02322.
- Review ĐẠT, không phát hiện lỗi chặn. File:dòng: speaker445–467 timeout/hủy anext; worker174–180 bỏ queued EOF; worker200–227 watcher stop; brain/session350–365 watchdog độc lập. Huỷ backend thật là hợp tác giữa chunk, chưa đo GPU thật. Không tuyên bố nghiệm thu giọng/kernel.
- Lệnh test cost: CUDA_VISIBLE_DEVICES= TMPDIR=$PWD/server/brain/runtime-data/test-t492 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q server/brain/test_cost_tracker.py. Review ghép: cwd .review-t4100, CUDA_VISIBLE_DEVICES= TMPDIR=$PWD/.tmp /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q server/brain/test_t4100_review.py. Detached review còn test của brain và temp của mình, không phải WIP voice. Bước tiếp lead gộp hash cost riêng và voice sau review; không API mới.

### 2026-10-23T10:41:45+07:00 — T4.103 hoàn tất
- Nhánh la-brain-t4.103, HEAD6200886eec8e73e10a866a2282ea3de2a1f3b606, nền mainfd83c12 (promptv7). Chỉ config/SCHEMA + test/report brain; không sửa app/voice/web, không gộp main.
- Theo chỉ dẫn lead10:37 nâng trần chung trong TOML max_output_tokens160→240 cho light và heavy, không thêm override. Engine/reserve/catalog vốn đọc cùng giá trị nên không đổi công thức/runtime. Schema vẫn1..512, cap40/ngày20000/model/thinking/deadline giữ nguyên. Policy() mặc định cũ160 cho caller không nạp config vẫn giữ; cấu hình sản phẩm240.
- Giá H5.5Max/H4.5claude_code output5 credit/triệu, exchange3250: thêm1,30đ/attempt; một bản tối đa2attempt thêm2,60đ; lý thuyết4draft+1final với2attempt/bản thêm13đ phần output LLM. Không phải trần tổng hóa đơn (usage thực có thể vượt max, history/TTS có thể tăng), ledger vẫn ghi usage thật. Không tăng quỹ.
- Catalog2500input+240output:12,025đ/model thay10,725. Đã đính chính tin đầu nhầm catalog3000/60; code vốn2500+trầnconfig. Mẫu20ca với profilev7/JPEG90/nohistory/nohint: C02reserve21,506875;D0222,5671875;D0322,425;maxN0422,7134375. Cộng TTS mẫu10,5 vẫn<40; haiD02reserve45,134375 nênhedgehoãn promote đúngL46. Historykhác cóthểchạm40 nhưtrước.
- 46test+81subPASS1,71s: CUDA_VISIBLE_DEVICES= TMPDIR=$PWD/server/brain/runtime-data/test-t492 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q --tb=short --basetemp=server/brain/runtime-data/test-t492/pytest-t4103-final server/brain/test_config.py server/brain/test_candidate_h.py server/brain/test_model_catalog.py server/brain/test_output_budget.py server/brain/test_app_adapter.py server/brain/test_deferred_hedge.py server/brain/test_t496_prices.py. Lần đầu fixture đặt name trước **rate bị ghi đè tênH55, đã sửa fixture; không lỗi production.
- Bằng chứng T4.103-NOTES.md + t4.103-reserve.json (SHAprofiles, số từngcase); test reserve/catalog/schema/POSTlightheavy240. Worktree sạch, không API/GPU/key/server8770; chưa đo thật C02/D03. Bước tiếp lead review/gộp và GO riêng nếu cần đo lại.

### 2026-10-23T10:46:18+07:00 — sửa hồi quy test T4.78 sau T4.103
- Nhánh la-brain-t4.103-bench-test, HEAD5a46fa4f05aab6ac1622daa6960b2bad5ef6ba6a từ main0669f1b. Chỉ server/brain/test_bench_t478.py.
- RunTests pin plan fixture max_tokens160 như thí nghiệm T4.78 và tính lại plan_sha256 từ unsigned plan. Production build_plan vẫn dùng config mới; không đổi runner/tài liệu/artifact lịch sử. Thêm test config512 nhưng POST và result.plan vẫn160 để bắt việc execute bỏ qua plan.
- 14test+2subPASS4,56s: CUDA_VISIBLE_DEVICES= TMPDIR=$PWD/server/brain/runtime-data/test-t492 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q --tb=short --basetemp=server/brain/runtime-data/test-t492/pytest-t478-pin server/brain/test_bench_t478.py. HTTP/key/ledger/fence giả và tạm trong dự án; khôngAPI/GPU.
- Worktree sạch, diffcheckpass; đã gửi lead hash để gộp riêng. Bước tiếp chờ review/điều phối, không GO API mới.

### 2026-10-23T11:24:11+07:00 — T5.40 offline xong, CHƯA GO probe
- Nhánh la-brain-t5.40, HEAD46002cb7a5b61265b5bcf92ed148296f973f2eee, nền main ec9a826. Không merge main. Config cache_system_prompt=false; provider/factory/requestbody hỗ trợ prefixsystem+profile nguyên văn, một marker ephemeral5m; guard thiếuảnh sau marker; image/question/history không marker. Không padding/automaticcache/keepalive, khôngđổi prompt.
- Request hiện trướcfix không cache_control, vì vậy chưa thể nói cacheWrite2562 là riêng system/profile. Đọc docs Anthropic chính thức H55min512token; profiletài liệu2341byte không suy token. Shopgiá snapshotce59367:t4.92-pricing-go0901-20261023.json H55Max input1/output5/write1,25/read0,25,exchange3250. Mỗi1000token readthaywrite tiếtkiệm3,25đ, giảthuyết chưađo; reservevẫnmiss.
- Plan server/brain/T5.40-PLAN.md; scriptprobe_t540.py mặcđịnhplanoffline. BaPOST D02/D02/D03, cùngprofileviet-tai-lieu/mainpromptv7, JPEG90/max60/thinkingdisabled; haiđầu bodygiống, thứ3 đổiảnh/câu hỏi. Khônghedge/retry. Exclusivefence main/server/brain/runtime-data/t5.40-cache.started.json; CHƯA TẠO/CHƯA CHẠY. Ledgerngày+batch60, preflightsum<=60, GETusage trước/sau từngPOST vàsau2s cuối; cachehitkhôngtựbậtcờ.
- t5.40-plan.json pin main128f84a1b250f4a01c7123304ab382c1ecb39a5c; SHA52d2e7cbd1472ec89f6262253d9e8d1b15627652b31c8d86491afb1b51bc1009. Snapshot reserve19,6421875+19,6421875+19,5=58,784375. GiáGETlúcGO cóthểđổi; vượt60 thìstop0POST. Main/promptđổi phải lậpplanmới vàleadduyệt hashmới; khôngtựdùngGOcũ.
- Test trước thôngbáo G2:39pass+75sub31,68s (promptcache/providers/requestpolicy/config/appadapter). Sauđó chỉ3unitrunnerCPU nhẹ:3pass+3sub0,51s. FakeHTTP/key, temp trongproject, khôngAPI/model/GPU/Firefox/smoke/server8770 hoặcfullsuite. Testđầu phát hiện Decimal(float) ởreporttotal,đãsửaDecimal(str); ledgerkhôngđổi.
- Lệnhtestnhẹ: CUDA_VISIBLE_DEVICES= TMPDIR=$PWD/server/brain/runtime-data/test-t492 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q server/brain/test_prompt_cache.py server/brain/test_probe_t540.py. Không chạy fullsuite trongbuổiG2 theo lead11:18.
- Bước tiếp: leadreview46002cb, chỉcấpGO3POST/60đ sauG2 vàslottrống; chưaGOthì khôngchạy --run. Probe sauGO lưuHTTP/header/TTFT/usage/cache/read/write/cost/fixtureanswer. Nếu nohit/error/unknown thìstop, khôngtrythêm. Worktreesạch; status/handoffđãghi.

### 2026-10-23T12:18:38+07:00 — T5.47 hoàn tất sau reboot, ứng viên chưa gộp
- Worktree riêng /home/duckcy/work/live-assistant/.worktrees/la-brain-cand-t5.47; nhánh la-brain-cand-t5.47; HEAD 308fefbebc1ff7cb05cd06e76317a6382fc80db0. Nền đúng 521264610ccf412fe56a6fc0b07ae1ebd45e4c79 được giao. Rebase riêng 8dd394d thành 6610d99a8f7ea018fba803e1d704f59c8a14353a; không đổi nhánh nguồn la-frontend-g2-co. Xung đột chỉ hai dòng config/chú thích; giữ toàn bộ config mới, bật memory/observe. Không T5.40 hay config model/key cũ.
- 308fefb thêm test cấu hình ứng viên với RuntimeFactory/BrainSession thật + provider giả, ledger/kho nhớ tạm; runner chặn HTTP/socket/key và import app/model. Test memory master=false đặt rõ trong fixture để độc lập cấu hình bật. Không sửa runtime.
- 87 passed +15 subtests passed trong 7,63s. Lần đầu fixture voice mới thiếu finish_control; đã sửa, chạy lại đạt. Cửa quan sát, nghỉ60/180, quota12/6/24, tiền reserve/unknown/restart, memory preview/confirm/delete/permissions. Xem server/brain/T5.47-NOTES.md. Không chạy lớp ObserveAppTests/MemoryBridgeTests hoặc pytest server/app.
- Lệnh từ ứng viên: CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m server.brain.check_t547_offline. Chỉ CPU và dữ liệu tạm trong worktree. Không API/GPU/8770/Firefox, không đọc key, không kho nhớ/ledger thật, không cả bộ test.
- Cả ứng viên và worktree gốc sạch. Worktree gốc vẫn la-brain-t5.40 tại 46002cb; chưa chạy probe cache, chưa có GO. Không chuyển ứng viên vào main. Bước tiếp: lead review hash ứng viên, chỉ gộp theo L-41 sau G2; 40 ca model thật/độ trễ loa/soak vẫn chưa đo, cần GO riêng.
- 2026-10-23T12:19:18+07:00: Đã gửi hash cho lead qua herdr agent prompt w1:pH (agent_prompted). Tên la-lead chưa đăng ký sau reboot; trước khi gửi đã đối chiếu session 6c412a57-59ff-4d4a-8ea6-c20e1b429c3b với ops/sessions.json và agent list. Không đổi tên hay điều khiển pane khác.

### 2026-10-23T12:33:15+07:00 — T4.90b đã kiểm offline, đang chốt commit
- Nhánh la-brain-t4.90b từ main3809c63, worktree gốc la-brain. Sửa ops/team_up.py/team.toml + test và tài liệu; không đổi main/pane/service thật. T5.47 giữ nguyên308fefb, T5.40 giữ46002cb chờ GO sau G2.
- Journal reboot11:55 đọc cửa sổ11:58–12:08: không FORK_WAIT/FORK, chưa chứng minh f tự động đã gửi. Thêm nhận modal visible đủ tiêu đề/lựa chọn khi idle/done, giữ PID/rollout/metadata và logphase. Không đọc agent working hay recent history để gửi f.
- Retry đúng lỗi routing bootstrap đã về shell, tối đa3start/cùngpane, backoff10s/hạnchung90s; tái dùng savedshell đúngcwd/workspace, không tạo tab lỗi lặp. Claude idle Ctrl-C rồi /exit, kiểm lại trạng thái/danh tính/foreground trước thao tác, chờ shell15s. Rename tên team sau xác minh kể cả working, không ngắt lượt.
- 73 test PASS0,070s dưới guard cấmHerdr/process/socket thật. Testclock giả, không API/GPU/8770/Firefox/app. Lệnh: CUDA_VISIBLE_DEVICES= python3 ops/check_team_up_offline.py; bash -n ops/team-up.sh; dry-run6agent/khôngverify. Báo cáo ops/T4.90b-NOTES.md. Chưa reboot/rehearsal thật; lead review mới apply.
- Lần testđầu fixtureForkHerdr phátmodal sangmọipane nênđãdừng đúng unittest của mình; sửa fixturephạmvi và dùngclock giả; không dừngdaemon/agent.
- Bước tiếp commit sạch, ghi hash/status/TASKS, gửi bằng trả lời cho lead (không dùng Herdr thật theo ràng buộc T4.90b).
- 2026-10-23T12:34:03+07:00: Đã commit T4.90b 624d4f167cb81a7f7eb0c2af9285ef49ea835fe3; worktree sạch. ops/T4.90b-NOTES.md ghi bằng chứng journal và giới hạn chưa biết chính xác trạng thái Herdr khi fork không chạy. Log test/dry-run cục bộ ở server/brain/runtime-data/t490b-offline; runner tái lập 73test. Gửi hash trong câu trả lời, không prompt pane thật trong nhiệm vụ này.
- T5.40: lead12:28 review46002cb đạt thiết kế; CHƯA GO. Sau G2/usage-after mới cấp slot3POST60đ. Trước probe cần bổ sung plan: giới hạn4prefix gâyValueError nếu hồ sơthứ5+cờbật, và prefixH55<512token khônghitcache; ghiước tính tokenprefix trongprobe. Main đãđổi nên planhash52d2e7c cũ phải lập lại/leadduyệt; không tự dùngGOcũ.

### 2026-10-23T12:37:57+07:00 — README sau reboot hoàn tất
- Worktree gốc hiện nhánh la-brain-ops-readme; HEAD da02ddf55d2323a625598119d831d8b7d2ef4aa9, nền main291b7c2 đã gồm T4.90b db70ba2. Chỉ thêm ops/README.md (19 dòng) cho chủ dự án: mở Herdr, journalctl user service theo boot, ý nghĩa WAIT/RETRY/FORK/SUBMITTED, khi nào gọi lead xử lý tay. Nêu rõ chưa xác minh reboot thật.
- Kiểm diff --check, lệnh journal chỉ đọc và liên kết TEAM-UP.md. Không cần chạy test runtime cho sửa tài liệu; không API/GPU/8770/Firefox/Herdr/service thật. Worktree sạch.
- Bước tiếp chờ G2 và GO riêng cho T5.40 (46002cb); chưa chạy probe. T5.47 vẫn giữ ứng viên308fefb, chưa gộp theo L-41.

### 2026-10-23T12:51:33.731772+07:00 — T5.57 đang kiểm offline
- Nhánh la-brain-t5.57 từ main; prototype fallback_provider.enabled=false. Chưa có quyết định nguồn/key LLM dự phòng; chỉ binding fixture inject, runtime thật từ chối bật trước GET/key. Circuit shared RAM, 5xx/header/429 kéo dài; không hedge khi bật, chuyển cùng bản soạn chỉ sau EOF/đóng trước header. L-36 drain và deadline giữ nguyên.
- Đã có 15 test mới +15 subtest PASS (provider giả/HTTP MockTransport, clock thủ công), đang kiểm hồi quy brain và viết T5.57-PLAN.md/SCHEMA. Ledger chỉ thêm bảng metadata request_providers; không mở ledger thật. Không API/key/GPU/8770/app/Firefox.
- Bước tiếp: hoàn tất plan các lựa chọn để chủ dự án quyết, rà diff/test rồi commit sạch. Lệnh: CUDA_VISIBLE_DEVICES= .venv chung -m pytest -q server/brain/test_fallback.py; chọn thêm các file brain liên quan, không pytest server/app. T5.40 vẫn chờ GO sau G2.

### 2026-10-23T12:58:10+07:00 — bàn giao T5.57
- Commit sạch `6a095010d9f11a605c17645be5ae8b1b07738ae0` trên `la-brain-t5.57`, nền `9f01b48596d55c5104d6abfe0fee166d63f7fe20`; chỉ server/brain và config, chưa gộp main. Plan: server/brain/T5.57-PLAN.md.
- Prototype bật chỉ bằng hai provider + giá fixture inject, app thật từ chối enabled trước GET/key. 5xx/header/429 kéo dài; không 400/nội dung, không đổi sau chữ, không hedge; HTTP chính phải kết thúc trước backup cùng bản soạn. Circuit RAM chung factory, nghỉ 60→300 s, một quyền thử lại. Timer header 8 s không bị timer chữ đầu che lỗi. Deadline và L-36 drain giữ nguyên.
- Ledger thêm bảng request_providers (lead review/backup trước mở thật); giá/tỷ giá riêng mỗi attempt, cost.last/rows thêm llm_attempts[].provider và llm_by_provider. Notice llm_provider_fallback tối đa1/60 s/phiên. Chưa nghiệm thu UI/CSV đa nguồn; đề nghị frontend chốt contract trường bổ sung. Không chọn/allowlist key mới: các lựa chọn/câu hỏi chủ dự án ở plan mục6.
- Bằng chứng: 7 file test liên quan 86 test +66 subtest PASS/4,04 s; sau thêm ca429 qua engine, test_fallback.py 19 test +15 subtest PASS/1,18 s. Không cộng hai số vì trùng test. git diff --check sạch. Lệnh đầy đủ ở plan; dùng CUDA_VISIBLE_DEVICES= và venv chung, không pytest server/app.
- Bước tiếp: lead review/gộp prototype tắt; owner chọn nguồn/key/giá/dữ liệu trước adapter thật và GO riêng. T5.40 cache probe vẫn CHƯA có GO; T5.47 ứng viên308fefb chưa gộp trước G2. Không API, key, GPU, 8770, Firefox, pane/service thật hay ledger thật trong T5.57.

### 2026-10-23T13:08:15+07:00 — bàn giao T5.63
- Commit `f421eb12b0d2d749206c921e71a9e59bd5aad808` trên la-brain-t5.57, parent6a09501, không amend. Lead12:59 giữ T5.57 chưa gộp trước G2; bản này cũng chờ review, không sửa main.
- Cờ tắt giữ self.rates[model] trong pump trước estimator/giữ chỗ/HTTP; missing_rate fail-fast, không bảng rỗng. Settle giá/tỷ giá khi tắt đúng main; snapshot theo nguồn chỉ khi bật fallback.
- check_t563_offline.py ghim main b5fd918bbe4d1a58e9c9d62381d5d7bd5dcb0bbf, nạp12module core nguyên bản từ git vào tmp dự án, chạy2process tách biệt, AsyncProvider/Engine/SQLite thật với HTTP MockTransport, clock/UUID cố định. 13/13 ca bằng nhau: thường, hedge cả2winner, chữ đầu/header timeout, SSE hỏng, hết tiền/thiếu giá, cancel/close/drain EOF/idle30/90s/đổi giá khi drain. So cả bytebody, thứ tựtrace, timeline ledgerHTTP, tiền; chỉ bỏ2metadata provider. Artifact t5.63-equivalence.json có SHA source, đã kiểm lại khớp checkout.
- Test: CUDA_VISIBLE_DEVICES= venvchung -m pytest -q server/brain/test_fallback_off_equivalence.py server/brain/test_fallback.py --tb=short:21 test+15subtest PASS2,28s. Notes: server/brain/T5.63-NOTES.md, lệnh runner ở đó. Không API/key/GPU/8770/app/Firefox/testnặng. Không chứng minh app/WS/G2 hay mọi interleaving; schema metadata mới vẫn bổ sung.
- Bước tiếp lead review sâu/gộp sau G2; T5.40 vẫn chờ slotGO3POST60đ sauG2; T5.47 vẫn giữ ứng viên308fefb. Không tự chạy probe hoặc kích hoạt fallback.

### 2026-10-23T13:21:48+07:00 — T5.66 đang hoàn tất; T5.57 bổ sung tiếp theo
- Nhánh la-brain-t5.66, 60 lượt nhẹ H/I đã nối trace và tính 6 đoạn, 12 nguồn SHA; chỉ stdlib đọc artifact. 40 lượt Enter: p50 4,021s/p90 5,186s; 20 lượt silence tách riêng. H/I có 37/67 request cache_read>0, không được suy luôn cache miss. Đang viết báo cáo, chưa commit.
- Sau báo cáo chuyển la-brain-t5.57 làm yêu cầu lead13:19 provider theo lượt + tên model dự phòng + câu notice PO. Cờ tắt, không gộp main. MÁY YÊN: không API/key/GPU/8770/app/Firefox/test nặng. T5.40 vẫn chờ GO.
- Tái lập nhẹ: CUDA_VISIBLE_DEVICES= python3 -m server.brain.analyze_t566.

### 2026-10-23T13:24:26+07:00 — T5.66 xong
- Hash d5cb19fd6b6072fec65e9b20131783003d8eca21, nhánh la-brain-t5.66, report server/brain/T5.66-REPORT.md; 60 lượt, đủ 6 đoạn, 12 nguồn SHA. 40 Enter p50/p90 4021/5186ms; 9/40 ≤3500. 20 silence tách riêng. Cache_read37/67, không có A/B để suy nhân quả. CSV60 đã kiểm; script stdlib kiểm trace/start/end và tổng đoạn. Không API/GPU/app/test nặng.
- Chuyển la-brain-t5.57 bổ sung nguồn thắng/provider_is_fallback/copyPO/catalog. Không gộp main.

### 2026-10-23T13:30:20+07:00 — bổ sung T5.57 sẵn review
- Hash 5cfd897e7c31193230f259bd0c5f09c9995b31ae, nhánh la-brain-t5.57, tiếp f421eb1, không amend/gộp. cost.last/rows provider + provider_is_fallback; assistant_done answered_provider + answered_provider_is_fallback chỉ khi cờ bật, nguồn attempt_selected của bản promote. Bản bỏ/late end không đè. Giá mọi nguồn giữ llm_by_provider dạng bucket, không cộng hai lần. Notice turn/provider, đúng ui-copy23fb7737c;1/60s. Catalog fallback model_name đã xác nhận, available=false/fallback_only.
- Test nhẹ 4file metadata/fallback/cost_tracker/model_catalog:47test+31sub PASS2,78s; equivalenceoff2test/13corpus PASS1,28s. Lệnh trong server/brain/T5.57-PLAN.md mục8. Không app/GPU/API/key thật. Frontend đang chốt websocket cùng tên và sửa bucketshape; chưa UI acceptance.
- T5.66 d5cb19f lead đã gộp19c3b5c. Tiếp cập nhật T5.40 plan phương án hedge và ước tiền theo lead13:24 (docs only); probe vẫn chưa GO.

### 2026-10-23T13:37:14+07:00 — dấu thử fallback theo lead13:34
- Hash 279e22010884f26a4e5842f71c68e3b1440cbc14 tiếp5cfd897, la-brain-t5.57. fallback_tried bool trong assistant_done/cost.last/rows khi enabled; OR mọi revision của lượt từ attempt_start, kể cả discarded; denied trước start false; không phụ thuộc notice; OBS run turn muộn vẫn giữ. MEM/OBS done dùng cùng helper nguồn thắng/tried. Cờ tắt bỏtrường.
- 11test+5sub PASS2,07s (metadata+off-equivalence13/13);2test OBS/MEM path PASS0,42s. Không app/API/GPU/8770. T5.57 vẫn HOLD trướcG2.
- TiếpT5.70 plan; T5.40 docs bổsung92bacec chưagộp/probechưaGO.

### 2026-10-23T13:43:10+07:00 — T5.73 cache trên fallback đã gỡ xung đột
- Nhánh la-brain-t5.40-on-t5.57, từ279e220. Cherry-pick -x46002cb thành5dbdb6f, gỡ2conflict runtime.py/SCHEMA bằng giữ đủfallback validation/binding/circuit rồi catalog/prefix trướcpartialAsyncProvider; schemas giữ2mục. CP92bacec thànhbe3c8b156fd8f7d2e27d069e43fe455f1a9b8289. Cờcachefalse/fallbackfalse giữ nguyên. Không sửa worktreefrontend/main.
- Lệnh CUDA_VISIBLE_DEVICES= venvchung -m pytest -q server/brain/test_fallback_off_equivalence.py server/brain/test_prompt_cache.py --tb=short:6test+9sub PASS1,48s;corpus13/13khớp. gitdiffcheck/statussạch. Gửi frontend2hash5dbdb6f+be3c8b1 đểpick sau279e220; không pick46002cb cũ.
- T5.70 WIP93d0aeb ởnhánhla-brain-t5.70, manifest30cặp (15AB/15BA), chưaMarkdown/chưaPOduyệt. Tiếpdocsplan sauưu tiên này. Máy yên, khôngAPI/GPU/8770/Firefox/app/testnặng.

### 2026-10-23T13:51:50+07:00 — T5.70 plan bàn giao, giữ máy yên G2
- Nhánh la-brain-t5.70 từ main 92cbd58, gồm 93d0aeb + e3a4d495c9b98c0d2d23f8f13c82d94f756d571d; cần cả hai nếu cherry-pick. File: server/brain/T5.70-PLAN.md và t5.70-plan.json. Có 30 cặp/60 ca chấm +8 prelude; 15 AB/15 BA cân bằng ba nhóm. Cùng Haiku 5.5/ảnh JPEG90/output240/cachefalse/hedge3,9s. A ≤12 từ; B đề xuất một mệnh đề ≤8 từ, có ngoại lệ giữ đúng nhãn/số. Status PO 13:37 ghi đã duyệt B, nhưng chưa nhận bản nguyên văn/hash; phải ghim trước GO.
- Ước thô từ I khoảng316đ/nhánh, hai nhánh khoảng632đ; với output240 và prompt dài hơn, dự kiến650–900đ. Đề xuất cap A/B1.500đ (750đ/nhánh), probe cache3POST60đ riêng; tổng1.560đ nếu GO chung. Gate phải chặn từng reserve LLM/TTS, không chỉ giữa các ca. Runner/gate/test payload mới chưa triển khai, UNRUN. Probe cache chạy SAU A/B; không đổi cache trong B; EOF/drain/usage/fence riêng.
- Chưa GO/chưa đổi mặc định; không API/key/GPU/8770/Firefox. Từ thông báo lead13:46 không còn pytest/node/bench đang chạy; chỉ đọc file/viết docs. Test T5.73 kết thúc trước13:42: 6test+9subtest PASS, off-equivalence13/13. Chờ lead báo G2 xong mới chạy kiểm hoặc runner tiếp.
- T5.57 có chuỗi 6a09501 → f421eb1 → 5cfd897 → 279e220; frontend khớp6b504a0. T5.40 trên fallback: 5dbdb6f + be3c8b1 từ279e220; frontend đã nhận hash choT5.73, không pick46002cb cũ nữa.
- Bước tiếp: lead review plan/cap/phương pháp; ghim chữ PO và runner/hash manifest trước GO. Không coi plan là quyền chạy.

### 2026-10-23T14:05:05+07:00 — T5.70 đang bổ sung review, chờ QA
- Nhánh la-brain-t5.70 vẫn ở e3a4d49; đang sửa duy nhất T5.70-PLAN.md và t5.70-plan.json, chưa commit mới theo yêu cầu chờ QA của lead14:00.
- Đã ghi bắt buộc telemetry từng delta (mốc feed wall/mono, độ dài Unicode/UTF8, text fixture hoặc offset vào raw answer đã ghim hash), end/flush/cancel, đoạn đầu trước/sau for_tts, ký tự cuối và lý do cắt. Đoạn rỗng sau for_tts không lấy làm mốc. Mô phỏng25→10 chỉ sau G2, phải phát lại25 khớp trước; không coi là đo TTS/nghe thật.
- Giữ first_clause_min_chars=25 ở cả A/B. Revision đo phải cùng main SAU gộp la-post-g2, có cùng voice T5.68/T5.72 nếu đã gộp; measurement_revision hiện null, hash92cbd58 chỉ là nguồn lập kế hoạch cũ.
- QA đã ghi bắt đầu review e3a4d49 lúc13:59:29, chưa có kết quả trong status tại lần đọc14:05:05. Chờ nhận review rồi sửa/chốt commit mới và gửi hash. Không chạy test/parser/bench/node/API/GPU/8770/Firefox; chỉ đọc file/viết docs theo máy yên13:46.

### 2026-10-23T14:15:27+07:00 — T5.70 sau review voice/QA đã commit
- Hash 87c90ec294f39702766bffc66870d442e1103d0a trên la-brain-t5.70, tiếp e3a4d49; nếu chưa có plan cũ cần cả93d0aeb +e3a4d49 +87c90ec. Chỉ server/brain/T5.70-PLAN.md và t5.70-plan.json, không amend/main merge.
- Voice: bắt buộc độ dài/ký tự cuối/lý do cắt đoạn đầu trước/sau for_tts; giờ+độ dài và text fixture hoặc offset đúng nguyên bản của từng delta; end/flush/cancel. Giữ first_clause_min_chars25 cả hai arm, chỉ mô phỏng10 offline sau G2, chưa chạy. Cùng main sau gộp la-post-g2, cùng voice T5.68/T5.72 nếu có; measurement_revision còn null, hash cũ chỉ là nguồn lập kế hoạch.
- QA F1/F2: paired median B−A ≤−100ms trên20 cặp Enter hợp lệ, p90 pipeline không tăng (biên0ms từng nhóm và Enter20); thiếu cohort thì chỉ mô tả, không chọn B. Không mất ý/case A đã đạt; guidance≥18/20, limits10/10 đủ20ý, không critical. Ghim rubric I commit3ad1104/blob e95b9ccd và cases blob2addb9c. D05 hẹp như I là điểm chính, bắt buộc báo chặt và không mất ý ở bảng chặt; không đổi cách chấm sau thấy nhãn.
- QA F3: lỗi đầu về giao tiếng/usage/cap/ngày/setup/prelude dừng mọi request trả tiền mới; không dùng luật3/5 cũ, không chạy nốt nửa cặp. Hedge thua/drain EOF đủusage không tự làm dừng; unknown/header_timeout thua vẫn chặn. Checkpoint shop chỉ khi hết pending/unknown; exposure=max(L,S+P) với P là request mới ngoài tập checkpoint, không cộng L+S. Cap giữ1.500AB/750mỗiarm +60cache riêng; không thêm mẫu/quỹ.
- Chưa chạy test/parser/bench trong commit này; chỉ đọc review/file/diff và viết docs. Review QA đã nhận qua tin14:06 và bench/T5.70-REVIEW.md bản docs chưa ghim commit; không báo runtime PASS. G2 đã hết theo lead14:06 nhưng GPU/8770/Firefox vẫn chưa được dùng; không API.
- Bước tiếp: lead/PO duyệt gate và ghim nguyên văn câuB, main sau gom +runner/gate/telemetry/payload tests trước GO. Không tự triển khai hoặc chạy trả tiền từ plan.

### 2026-10-23T14:22:59+07:00 — T5.79 bắt đầu
- T5.70 đã gửi 87c90ec cho lead/QA; chuyển nhánh la-brain-t5.79 từ main. Chỉ đọc artifact metadata, không đọc transcript/ảnh thật, không sửa ledger. CPU unit nhỏ được phép sau lead14:06; API/GPU/8770/Firefox vẫn cấm.
- Nguồn G2: data/acceptance/g2-20261023-134558/qa-unknown-requests.json + usage snapshots; H/I và probe lịch sử trong bench/results. Tiếp: phân loại header_timeout, kiểm bằng chứng theo request so với tổng, viết plan + test. Sau đó đọc observe theo yêu cầu lead14:18.

### 2026-10-23T14:37:18+07:00 — T5.79 bàn giao
- Hash b4b7cc74ede3e1ddce4e9cdfd287da368d9f18b3, la-brain-t5.79 từ71237b3. 5file server/brain: T5.79-PLAN.md,audit_no_header.py,test_audit_no_header.py,t5.79-audit.json,t5.79-reservations.json. 14trace/13header_timeout; thêm5G2. H0; I2/40,2553đ; F8/402,2558đ. C01/C02F shop+23,6535/+23,4455 khi chỉ có no-header, không suy0đ.
- Lead14:28: input-only dùng cận request từ reserve, đúngoutput160F/I,240G2; F C01 85,293đ vs23,6535; G2 131,12125 vsresidual22,1934; khôngkhớp10%. Chưa đủ token thật/hoá đơn từngrequest, không ép hệsố. Giữ unknown/reservation; dual reported_estimate/budget_exposure chỉplan,chưacài. G203vẫn+50,95%.
- 10unittest PASS0,034s (ledgertạmtrongproject), JSON táilậpkhớp69SHA. Tái lập: CUDA_VISIBLE_DEVICES= .venvchung/bin/python -m unittest server.brain.test_audit_no_header; python3 -m server.brain.audit_no_header --owner-dir /home/duckcy/work/live-assistant/data/acceptance/g2-20261023-134558. SELECT6IDreadonly F/I đã snapshot, runnerkhôngmởDB. Khôngkey/API/GPU/server/Firefox.
- Tiếpkiểm observe T5.76: cursor-onlyframe có huỷ/reset ổnđịnh không, chốtđềxuất frontend; nhánhmới từmain6325950. Máy yên đãhết14:30, vẫnkhôngAPIkhichưaGO.

### 2026-10-23T14:41:00+07:00 — T5.86 hiện trạng, chuyển T5.85
- Hash ca57c2c8b00932ad0bf5b7f92e8f0ff9eae32df1 la-brain-observe-cursor từmain326c0aa (sau6325950). Note/test2ca CPU PASS0,125s, ManualTimers/Event: JPEGcursor đổi dưới ngưỡng vẫn bỏsauLLM/digest, seqmớicùngJPEG vẫn nói. Chưa sửa runtime.
- Lead14:39 chốt T5.86 sauT5.85: stable100bp/2s giữ, meaningful soCANDIDATE >=800 OR >=100&tile>=2500; metadata candidate_ref seq/source_epoch/baseline/revision +candidate_change_bp/candidate_tile_max_bp trênframe/unchanged; thiếu/sai ref hủy. Frontendlàmtrang; braincontract+code sau.
- T5.85 L51 ưu tiên: prototypeoff thuheader/usage nền dài hơn8s cho requestdetach, giới hạnpool/reserve, off-equivalence13ca; dữ liệuhiện tại không biết header sau khi timeout, phải giữ counterfactualunknown. KhôngAPI/GPU/8770; máy yênhết nhưng chỉCPUofflineđượcgiao.

### 2026-10-23T14:54:32+07:00 — T5.85 bàn giao, tiếp T5.86
- Hash 2fe59d00103ebe0b55038aacea85921aa8125be7, nhánh la-brain-t5.85, từmain saupostG2. 8file config+brain; collect_late_headers=false, header_collect_timeout_s30, header_collect_max_reserved_vnd40. POSTcũchờresponseheader30nhưngconnect/write/pool8; giao chữ8/tổng12/finalaudio12khôngđổi. Đủguard thì giữpumpnền đếnEOFusage; >40giữcũ8. Poolchung4/oldestevict; đủđiềukiệnnoheaderdrain<=160đ/phiên; ledgerngày giữreservation. Khôngbậtchungfallbackprovider.
- 37test+50subtest PASS4,96s, off-equivalence13/13body/trace/ledger/tiềnkhớp. LệnhtesttrongT5.85-PLAN.md; fakeHTTP+ManualTimers+SQLiteprojecttemp, khôngAPI/GPU/app. Banđầu3FAILdoSSEfixtuređặtmessage_startsaustop,1timeouttestdoqueueblink; đãsửafixtuređúngthứtự+tínhiệureturned, khônggiấulỗiruntime.
- T5.85-evidence6nguồnSHA: G25unknown/150,62125đ đều<=40, hồi cứukhôngbiếtphầnsau8s=>recoverable_observednull, range0–5khôngphảisốđo. H0/I2; F8nhưngreservation50,1345–50,4465>guard40nênprototypekhôngkéo dàiF. Chưađổihedge3,9s/giá/unknowncũ.
- T5.86notehiệntrạngca57c2cnhánhla-brain-observe-cursor; tiếpcontractcandidate_refđoảnhcandidate theo lead14:39, rồi code/test sau chốtfrontend. Observefalse. Lead14:53chuyểnkiro,pane mới nhưngdùngtênla-leadnhưcũ; khôngsửaops/sessiontựý.

### 2026-10-23T15:10:32+07:00 — T5.86 brain bàn giao
- Hash 493c86510d00896b7b38b575e8c574c12bc9bb84, nhánh la-brain-observe-cursor, parent note/test ca57c2c8b00932ad0bf5b7f92e8f0ff9eae32df1 trên main326c0aa. Nếu cherry-pick cần cả ca57c2c +493c865; không lẫn prototype T5.85. Worktree sạch.
- Contract brain.md mục8 đã chốt frontend15:01: candidate_ref đúng seq khung đầu trả observe +source_epoch/baseline_id/revision; không dùng frame_seq hint. Unchanged đầu neo mẫu ảnh cache; ref không đổi qua recheck. Hai bp nguyên0..10000, no bool. Khung JPEG khác chỉ nhận cùng epoch/ref/visible/stable và dưới cổng800 hoặc100&tile2500; thiếu/sai thì hủy. JPEG y hệt cùng epoch giữ đường cũ. Tuổi xác nhận lấy latest hợp lệ, không ảnh gốc; recheck giữ neo, tối đa2khung. Tiền/quota/cờ false không đổi.
- 43test+35subtest PASS3,45s: CUDA_VISIBLE_DEVICES= venvchung/bin/python -m pytest -q server/brain/test_observe_cursor.py server/brain/test_observe.py::ObserveTests server/brain/test_observe.py::JsonTests server/brain/test_observe_budget.py --tb=short. 12ca cursor +hồi quy observe/quota, clock/Event giả, ledger temp trong project. Không API/GPU/server/Firefox/key.
- Tiếp: frontend làm T5.86 trang/app sau T5.83, cần kiểm tích hợp khi có hash. Chưa OBS-A/nghiệm thu, không bật observe. T5.85 2fe59d0 vẫn prototypeoff, đã gửi lead; không tự bật hoặc probe.

### 2026-10-23T15:22:31+07:00 — T5.87 bàn giao
- Hash562b90e7aaa7e6628760653e832b4845a56b6b5a, nhánhla-brain-t5.87 từmain7134608. 9fileops: code/readme/notes/proposal3record/tests/legacyfixture. Kiro launch_args gồm chat trước --model/--effort/-a. CóID dùng --resume-id, khôngID dùng --resume đúngcwd, nhậnUUID sauverify vàlưu; idlethiếucờCtrl-C rồi/quit, workingkhôngdừng. pane run shlex.join thayagent start do chưa biết Herdr cótựthêmchat; lead15:16 xácnhậnđườngpane run đãdùng. Khôngđụngpane thật.
- Schema cwdlead ROOT, workerworktree. Proposal ops/T5.87-sessions-proposal.json cóIDlead a0c7ea65-e26f-4d57-8aa2-48e97e0bcaf1, voice8e1ce2e7-0e76-48b1-bc47-2d54c8d1c91d, frontend8b87f1b9-0db9-4943-b0aa-92c3ed4c8c06; lead tựsửasessionsmain, khôngghiđètoànbộproposal.
- 87test+22sub PASS0,39s: CUDA_VISIBLE_DEVICES= venvchung/bin/python -m pytest -q ops/test_team_up.py ops/test_team_up_reboot.py ops/test_team_up_kiro.py. Lầnđầu81faildo fixtuređọc sessionsmainđãchuyểnKiro; ghimfixturelegacy326c0aa cho oldtests, khônglỏngschema. Chưa rebootthật/service/API/GPU.
- Tiếp chuẩn bịnhánhriêng từT5.85 2fe59d0 bậtcollect_late_headers true+QAtelemetry, KHÔNGgộp/chạy. ChờreviewvoiceT5.85.

### 2026-10-23T15:31:04+07:00 — T5.87 sửa review Herdr không có Kiro session
- Hash mới3193e1e200f532cdc79e99f8f7ab50cc5dfc03b2, parent562b90e. Không gộp bản562b90e riêng: fake cũ sai giả định agent_session Kiro cóUUID; lead15:24 đã kiểm thực lànull. Bản mới không dùng sidHerdr choKiro.
- Agent đangsống: lockpid trong ~/.kiro/sessions/cli/<id>.lock phải sống thuộc câyforegroundpane, metadata<id>.json cwdkhớp; chỉđọcmetadata, khôngjsonl, khôngsymlink, checkstarttime chốngPIDreuse. SauresumeId: argvđúng--resume-id+cờ/cwd/kindidle; nullID họcquađúng1lock trongcâypane, lưu rồi ready. TestfakeKiroagent_sessionNone.
- 94test+25sub PASS0,40s: ba fileops testnhưtrước. Lock/proc đều giảfile trongops temp; khôngđọcKiro/procthật, khôngrestart. Gửileadhashmới. T5.85voice15:30reviewĐẠT0cao0vừa4thấp; đangchuẩnbịconfigcandidateON riêng, khônggộp/chạythật.

### 2026-10-23T15:39:49+07:00 — T5.85 ứng viên G2 bù bàn giao theo ưu tiên15:34
- Hash9596b5d584b9a69ff0bb96c8871bf2bbb50dd256, la-brain-t5.85-g2 từmain523f4e6, sạch; chưa gộp/chạy. Configcollecttrue, schemaPolicydefaultfalse; giữ30s/40đ/pool4/hedge/deadline/giá. Start/end trace thêmcollect_header+effective_header_timeout_s, allowlisttest; unsent/providerkhôngdeadline=null, đủguard30, off/guard/capability/fallback8.
- Schema kiểm khoảngcollecttimeout chỉkhibật; positivefinitevẫnkiểm. Raceheader8trướctimer spy_detachxácnhậnpumpdeliverTrue, khôngphátchữmuộn/settleknown. SCHEMA160đmỗiphiên, khôngtoànapp. 42test+50sub PASS17,03s, offcorpus13/13 bỏ4metadata mới; cókiểmriêngtrườngmetadata. Configloadđọcfileasserttrue30/40PASS, khôngkey/API.
- T5.85-G2-CANDIDATE.md cótelemetryQA M1/M2/L1:1ID/row, pendingstart-endrỗng+reserved0mọiphiênrồishutdown/usage, drain90từdetachchồngheader30, khôngsleepbảođảmshop; unknownnormalizeidle_30s/header30vs8/poolfull/drain90/other/missing, discardcóthểrecoveredknown; khôngtrừunknown.
- T5.87 đangchờsửareviewlead15:33: Herdrforegroundcó2CLIcha-con, chọnrootppidshell_pid, faketreekiro→kiro-chat→bun→acp(lock), thêmcheck-livechỉđọc. 3193e1echưađạt; khônggộp. Quaynhánhla-brain-t5.87tiếp. T5.86voice15:37ĐẠT3thấp, appintegrationchờfrontend; chưa tựsửa thêm.

### 2026-10-23T15:44:56+07:00 — T5.87 hash cuối sau hai vòng review runtime shape
- Hash44927527f8b2d81cd8b9062a7db02d0473d0daf4, nhánhla-brain-t5.87; cần cả562b90e +3193e1e +4492752. Khôngamend. Cwd hiện tạiởnhánhnày,sạch.
- Kiroforegroundthật cówrapper+chat+bun; chọnCLI ppid=shell_pid (Herdrthiếuppidthì/proc/stat). LockACPconcháucủaroot khôngcầntrongforeground. Giữverifylockpid/cwd, sessionnullhọcđúng1ID; sauresumeIdđúngargvcwdready. Fakeđủ4tầng, HerdrsessionNone; testkhôngchỉgiảsingleCLI.
- --check-live readonly: chọnbaKiro +verifylock/root/cwd/cờ, JSON kếtquả, khôngrename/save/start/phím/log/service; cấm--apply/--start-watchdog. 100test+25sub PASS0,45s, lệnhpytest3fileopsnhưNOTES. Chưa chạycheck-live thật; lead dùng python3 /home/duckcy/work/live-assistant/.worktrees/la-brain/ops/team_up.py --config /home/duckcy/work/live-assistant/ops/team.toml --check-live. Không reboot/service/API/GPU.
- Ưu tiênT5.85 theo15:34 đãxong9596b5d từmain523f4e6 (nhánhla-brain-t5.85-g2), collecttrue+telemetryactualdeadline+schemaoff+racerawheader8,42test+50sub/off13. Chưa gộp/GO. Lead/QA/voice đãnhận.
- T5.86reviewvoiceĐẠT, app3metadatađangchờfrontend; thấpframe_seqdefense vàcaextraref/originalseq/None chưa sửa thêm khi chưa giao. T5.87chờleadcheck-live/review; đừngđổiops/sessionscủalead.

### 2026-10-23T16:07:44+07:00 — gửi lại hash cho lead sau chuyển về Claude
- Đã kiểm git: 9596b5d584b9a69ff0bb96c8871bf2bbb50dd256 (T5.85 tiếp, la-brain-t5.85-g2) và44927527f8b2d81cd8b9062a7db02d0473d0daf4 (T5.87 cuối, la-brain-t5.87) vẫn còn; worktree sạch. Không cần làm lại việc trong handoff lead15:35 vì đã bàn giao15:39/15:44.
- Số test đã chạy: T5.85 42+50sub/off13; T5.87 100+25sub. Lần này chỉ đọc git/handoff, không chạy lại test hoặc API.
- Lead16:06: lead ởClaude w1:pH, voice/frontend cũngClaude. Tiếp gửi bằng tênla-lead; KiroID trong proposal là bằng chứng lịch sử, không phải phiên đang sống. Không chạy --check-live để xác nhận Kiro khi cảba đãthoát; chờ lần cóKiro đượclead tổchức. Không sửa sessions/đụngpane.

### 2026-10-23T16:17:13+07:00 — plan probe T5.85 bàn giao
- df0909477cf8bf8486bfa406eb4543c6810cb31d, la-brain-t5.85-probe trên9596b5d; chỉ2docs, không runner/API. 6lượt tối đa/80đ/hedge tự nhiên; đề xuất60output, giữ40guard/30header. Nếu thiếu tiền hoặc không có lateheader thì dừng/chưa đủ bằng chứng, không tự thêm mẫu.
- CANDIDATE chấp nhận end cancelled_before_send không start, dedup bản lặp hệt, conflict ID vẫn chặn; cohort không chứng minh cảngày sạch. Kiểm git diff --check đạt. Lead nhận.
- Tiếp4thấp T5.87 từ main đãgộp f0c037a, chỉfakeHerdr/CPU. Khôngcheck-live/pane thật vì3agent đãvềClaude.

### 2026-10-23T16:26:02+07:00 — T5.85 tổng kết và T5.87 bốn thấp
- Lead16:19 bỏ probe riêng; main35ebd92 đã bật9596b5d và cóplan df09094, nhưngplan KHÔNGcấpGO. Khôngviếtrunner hoặcAPI.
- Hash 73e70546a5b97787476c24971a9cf8e143730e44, nhánhla-brain-t5.85-summary từmain dc41c67.5filebrain: DrainSummary+sessionhooks+test+notes. LogINFO LLM_DRAIN_SUMMARY theo session/cohort; stop→stopping nếu pending, chờpumpschụptạistop→drained/incomplete. unknownđếmstatusledger, khôngreserved; recoveredchỉsent/discard/known, lateheaderriêng; poolfullIDdedup. KhôngTTS/toànngày/G203proof.42test+12sub PASS4,41s (lệnhT5.85-SUMMARY.md), off13/13.
- Hash257495c5d710127f13eb1d19b2ecd0d779414f13 nhánhla-brain-t5.87-review-fixes từmain đãgộpops4492752.4fileops. Resume cầnlockkhớp, chờkiro_session_lock cóhạn; proc_root inject; quit chỉUIchỉdẫn vàvềshell; pane run tolerateerror rồiverifykhôngretry.105test+27sub PASS0,42s. Lệnh CUDA_VISIBLE_DEVICES= .venvchung/bin/python -m pytest -q ops/test_team_up.py ops/test_team_up_kiro.py ops/test_team_up_reboot.py. Chưa chạyKiro/check-live/reboot thật; baagentđãvềClaude.
- Haihashsạchđãgửi lead/voice/QA; chờreview, khônggộpmain. Worktreehiệnởla-brain-t5.85-summary sạch. Không đọckey/API/GPU/server/Firefox.

### 2026-10-23T16:29:43+07:00 — sửa review cohort rồi tiếp T5.70
- 75bd255240773db734e73783ab7fe40d08b4bc3a, la-brain-t5.85-summary-cohorts,3file: assigned_ids claim tạistop khôngchờsettle; cohort số thứtự; hai teststop/mở/stop đãsettle vàcòndrain,28+6sub PASS,6ca chạy saufieldPASS. Docscloseafteraclose/unknownincomplete. Lead/voice/QA nhận.
- T5.70 runnernhánh la-brain-t5.70-runner từmain mới, chưa cócode. Plan87c90ec chưaởmain, sẽđưa docs/manifest từhash này vào nhánh. ĐãhỏiPOpinB vàQAadapterH/I; khôngsửa bench/app/voice. OfflineCPU, chưaAPI/GPU/server.

### 2026-10-23T16:45:57+07:00 — WIP T5.70 runner offline
- Nhánh la-brain-t5.70-runner từ main; dependency voice180467a cherry-pick riêng266b2d7 đểtesthooktrongứngviên, khônggộpmain. PO pinB77030c07…(279byte) đãnhận; sourceplan87c90ec chépđúng2filedocs/manifest.
- WIP4module t570_plan/t570_budget/t570_binding/runner_t570 +test. GateSQLngày/run/arm, pair60+prelude8, QADriverdùnglạiapiH/I/limits, collectorrawdelta/cut/segment, replay25→10. CLI chỉprepareoffline, khôngcó--run. BindingthậtchưatestWS/STT/GPU, chưađủGO. 15test+12sub vừaPASS1,72s, đangthêmcaseRuntimeBinding/BrainSession/ledgerthật provider/voicegiả.
- ChưaAPI/GPU/server/Firefox/key. Cần tiếp teststop/guards/provenance và ghi limitations trướccommitreview.

### 2026-10-23T16:53:29+07:00 — T5.86 docs xong; T5.70 WIP và máy yên
- Commit docs sạch `6d6c7dc0a7e0515636b46d9def744fa15a7c7d72`, nhánh `la-brain-t5.86-contract` từ main `f19d8fe`. Chỉ docs/contracts/brain.md mục 8: mẫu xám lấy từ video, sai khác nhỏ khi con trỏ di; resize mẫu 160–320 mất neo, mức đổi 10000, bỏ lượt an toàn. Kiểm diff sạch, không chạy test mới.
- WIP `91deac815e70a504121f50dcf7ebba0d6d22f9d9` trên `la-brain-t5.70-runner`, dependency voice hook `266b2d7` (cherry-pick 180467a). KHÔNG gộp WIP này. Test đã kết thúc trước khi kiểm lệnh dừng: 16 pass + 12 subtest, 2,00 s. Không chạy thêm sau yêu cầu lead16:50.
- CLI chỉ lập plan offline, live_binding_reviewed=false; chưa có bằng chứng WS/STT/TTS thật, usage/shutdown/slot adapter còn phải hoàn thiện. Chi tiết và lệnh test ở server/brain/T5.70-RUNNER.md. File untracked t5.70-preflight.json là bản cũ, không dùng GO; phải sinh lại sau khi hoàn thiện.
- Đã lưu hết code WIP cần giữ. Hiện tạm dừng kiểm thử/runner vì máy yên cho G2 bù; không API/GPU/8770/Firefox/key. Bước tiếp sau khi lead cho phép: test fail-closed usage/prelude/live binding, hoàn thiện và review runner.

### 2026-10-23T17:10:29+07:00 — T5.94 dừng trước code; trở lại T5.70
- Lead17:10 chuyển mini sang window.open/BroadcastChannel do frontend làm. Nhánh la-ui-mini từ 2f5ec08 chưa có commit hay sửa code/contract; không có server WIP cần gộp.
- Trở lại la-brain-t5.70-runner HEAD c212b67, dependency voice replay 00c9b91 (=6b49a59). Đã có cổng dừng/prelude UNRUN/drain cuối, mapping stream/revision, thống kê theo cặp. 25 test +14 subtest runner và 5 analysis test đạt CPU; tiếp hoàn thiện offline, không API/GPU/877x/Firefox.

### 2026-10-23T17:18:14+07:00 — T5.70 mốc offline b457025
- HEAD `b457025fa00364c0b400f32dd83c1f948d7f3bb7`, nhánh la-brain-t5.70-runner. Chuỗi riêng: voice hook266b2d7 (=180467a), WIP91deac8, voice replay00c9b91 (=6b49a59), WIPc212b67, b457025. Chưa tự gộp main; không cherry-pick mỗi HEAD vì cần các file ở commit trước.
- Core: pair30/60 đích+8 prelude, PO pinB, SQL gate ngày/run/arm; tiền unknown giữ đủ, lỗi đầu dừng admission; prelude hỏng để đích UNRUN; cuối drain còn dở không complete. Dùng lại setup QA limits thật với transport giả L02/L03. Telemetry exactdelta+offset, cutreason, stream/revision/winner cũ không dính bản mới. Payload hashes theo request và bảng giá; nguyên generator provider, không đổi drain.
- Pipeline CPU mới dùng AppSession + RuntimeFactory/BrainSession + VoiceBridge/VoiceSession + SpeechStream thật, SQLite tạm; provider/FakeTts inject, VAD replay không model, socket bị chặn. Hai arm có PCM/ACK giả và replay khớp. Không gọi model/API, không STT/WS thật, không nghiệm thu loa.
- Lệnh trong server/brain/T5.70-RUNNER.md. Kết hợp3file brain31pass+14subtest4,79s; sau thêm CLIanalysis6pass0,32s (tổng32test+14subtest hiện có). Không chạy cả bộ. CLI --analyze hỗ trợ pair_review; thiếu review giữ metricsnull/qualityUNASSESSED, tỷ lệ thiếu giữ mẫu số.
- Chưa hoàn tất adapter slot/usage theo key/ngày/after-shutdown và lifecycle server thật; live_binding_reviewed=false, CLI không --run. Cần hoàn thiện/review trước GO, không dùng chứng cứ fake thay live. File untracked t5.70-preflight.json vẫn là bản cũ, phải lập lại sau khi có revision đo chung.
- T5.94 server đã hủy theo lead17:10 trước khi sửa file; nhánh la-ui-mini chỉ trỏ main2f5ec08, không có WIP server. Frontend làm BroadcastChannel.

### 2026-10-23T17:18:55+07:00 — chuyển sang review app UI
- Lead17:18 yêu cầu giữ T5.70 b457025, chưa gộp và chưa làm live binding tới sau G2 bù/hook voice lên main.
- Việc mới: review app của la-ui M2/M3 và T5.93 tts_preview→preview_voice, kiểm rò chữ, tiền, rate limit. Chờ frontend gửi hash sạch; chỉ CPU, không API/GPU/877x/Firefox. Đã nhắn xin hash + interface, không review WIP như bản bàn giao.

- 2026-10-23T17:19:29+07:00: Đã đọc interface voice T5.93 tại 2f373ae (chỉ source). App M2/M3 chưa được frontend bàn giao; la-ui hiện e9e2e95/M1, chưa đánh giá PASS/FAIL app. Checklist: câu mẫu cố định/không echo arbitrary text, không gọi LLM/shop/fallback khi thiếu hook, rate limit concurrent/reconnect, không lịch sử/log chữ. Đã gửi frontend; chờ hash.

### 2026-10-23 17:29:45 +0700 — Review T5.92/T5.93 xong
- Nhánh la-brain-review-t592-t593, hash f2a32181529cc855c582effaf651f0718f45024f, nền main343d776. Chỉ báo cáo + script/bằng chứng trong server/brain; không sửa voice/web/app.
- T5.93 aa2d4dc: owner4 PASS; reviewer2 ca Event: interrupt/no budget đúng, M1 tái hiện speech_start trước byte đầu không hủy preview, audio đổi user_speaking thành speaking. Báo file:dòng cho lead/voice/frontend, đề nghị sửa trước gộp. T5.92 3845652:8 JS PASS, không đổi tiền/heavy.
- Báo cáo/lệnh tái lập: server/brain/T5.92-T5.93-REVIEW.md. Hai checkout review giữ nguyên: .worktrees/la-brain-review-t593 (aa2d4dc), la-brain-review-t592 (3845652). Temp do mình tạo .review-t593-tmp trong dự án.
- Tiếp: đợi hash sửa voice rồi kiểm lại M1; chờ commit app M2/M3/tts_preview để review binding nếu lead giao. Không tự làm live runner. T5.70 giữ nhánh la-brain-t5.70-runner/b457025; live binding vẫn HOLD sau G2 bù. File untracked t5.70-preflight.json cũ không dùng GO.
- Quyền hiện tại: chỉ CPU nhẹ; không API/GPU/877x/Firefox.

### 2026-10-23 17:35:47 +0700 — Review binding T5.93 hoàn tất
- Hash7a337b8cc2cb90a4ad536e01be7a4a282b7aa3fa, nhánh la-brain-review-t592-t593 (cha f2a3218, đã lênmain). Chỉ report/scripts/JSON trong server/brain. Report T5.93-APP-REVIEW.md.
- App6686b5e ĐẠT: owner3 PASS; reviewer đi Hub._on_text/AppSession/RuntimeFactory/BrainSession/VoiceBridge/SpeechStream thật với synth/VAD/provider giả, SQLite tạm. Khôngsocket.7ID sai,2preview, rate3s qua detach/attach,0ledger/logturns/history/LLM. Interrupt quaHub user_stop/noPCM mới.
- VoiceM1 dc3a237 ĐẠT:1unit0,27s +2ca Event; speech_start trướcbyte hủybarge_in/audio0/stateuser_speaking. Checkout la-brain-review-t593 đã chuyển từaa2d4dc sangdc3a237; bản review ban đầu giữpintrongreport. Checkoutapp .worktrees/la-brain-review-t593-app=6686b5e.
- Hai thấp gửi frontend: FakeVoice.phat task không được lưu/hủy khiinterrupt/close; webapp tts_stop chưa xóa nhãnĐangphátmẫu. Khôngchặn bindingproduction. Chờ ownerhashnếu cầnkiểmlại.
- T5.70 vẫn b457025 nhánhla-brain-t5.70-runner/HOLD; chỉ đã ràsource livebindingcònthiếu lifecycle/slot/usage-after-shutdown, chưaviếtcode haychạy. KhôngAPI/GPU/877x/Firefox.

### 2026-10-23 17:41:02 +0700 — T5.70 chỉ viết, chưa chạy
- Nhánh la-brain-t5.70-runner, WIP cd961d0dcebdd37ba28c00b423c46d2672ea0462, cha b457025. Thêm t570_finalize.py (cổng inject kết thúc run) + test_t570_finalize.py, cập nhật runner pins và T5.70-RUNNER.md. Không sửa runner execute hay mở CLI --run.
- Drain chưa sạch: BLOCKED, không shutdown/GET usage cuối/trả slot. Drain sạch mới shutdown xác nhận, rồi usage theo offsets được duyệt. Unknown giữ trong tổng; arithmetic ±10% tách khỏi nghiệm thu và quyền trả slot.
- Phát hiện source: shop_usage là tổng cộng dồn cả key, không có ngày shop. Note đề xuất day_basis local_window_cumulative_key, ngày ledger trước/sau GET; cần chốt rõ trước GO. Chưa viết transport đọc key/GET, chưa controller/server/slot thật.
- Toàn phần mới UNRUN theo lead17:35. Chỉ git diff --check sạch; không pytest/import/CLI/API/GPU/server/Firefox. Lệnh tương lai khi được phép: CUDA_VISIBLE_DEVICES= .venv chính/bin/python -m pytest -q server/brain/test_t570_finalize.py (venv chính=/home/duckcy/work/live-assistant/.venv). Không lấy số test cũ làm PASS cho WIP này.
- Review app T5.93 đã bàn giao7a337b8 và lên main; M1 dc3a237 kiểm lại đạt. Chờ M3 của frontend. File untracked t5.70-preflight.json cũ không dùng xin GO.

### 2026-10-23 17:47:00 +0700 — day_basis theo lead17:45
- Commit docs riêng 502b475d9b0b5f3908a14d691623d41d99f2be99, nhánh la-brain-t5.70-runner, cha cd961d0 (WIP code vẫn UNRUN/chưa gộp). Chỉ đổi T5.70-RUNNER.md.
- T5.70/T5.40/OBS-A: usage-before ngay trước run đến usage-after sau drain, cùng key/ngày ledger giờ máy; qua nửa đêm từ chối. Đang chạy đổi ngày thì ngừng request mới, drain nốt, không reset baseline. Tiền/trần ngày lấy ledger, shop_day=null.
- Diff check sạch; không test/API/GPU/server. Chờ M3 frontend; live binding vẫn chưa có GO.

### 2026-10-23 17:53:54 +0700 — Review toàn diff server la-ui, chỉ đọc
Review chỉ đọc hoàn tất: la-ui b1342273c3507695d70c0744a59306ae0449e151; main ghim 2372a15f44706f662840c4543f67f6b7a749ede8; merge-base 2f5ec0826a7c83d90b33c6cf5386cbf50e53ced5. Đúng phạm vi git diff main...b134227 -- server/ web/protocol.js docs/contracts: 10 file, +564/-4. Không test, không sửa code.

M1 VỪA (production): session_stop/detach bỏ sót preview đang chờ/phát. server/app/session.py:513-517 chỉ set_listening(False) + brain.session_stop; :601-609 detach cũng chỉ brain.on_disconnect. server/brain/session.py:563-565 _cancel return nếu không draft, mà preview tạo ngoài brain ở voice/session.py:146-170. Voice.set_listening :122-130 không cancel stream; app._send_audio :331-338 chỉ kiểm conn, không active. Hệ quả source: sau Dừng phiên vẫn tổng hợp/gửi PCM; mất kết nối rồi resume sớm có thể nhận phần mẫu còn lại. Đề nghị hook hủy preview có reason session_stop/disconnect trong stop/detach; không đóng drain LLM. Cần test Event trước byte và khi đang phát, xác nhận không PCM sau stop/detach/resume. Chưa chạy tái hiện theo yêu cầu chỉ đọc.

L1 THẤP (fake/smoke): server/app/fakes.py:305,315 gọi set_state; :209-211 phát state không preview=true, trái voice.md mục17 (voice thật :259-261 đã gắn cờ). Trang có thể coi mẫu giả là lượt trả lời; smoke không đại diện state thật. _huy_mau :354-361 đã khắc phục thiếu hủy task khi interrupt/close trước đây. Đề nghị state preview fake cùng cờ, test state của lượt thường không nhiễm.

Phần không thấy hồi quy: __main__.py:79,95 gửi end_of_turn_ms từ cùng cấu hình voice, ws.py:365 giữ merge features (barge_in theo session), :367 controls không đổi. app/session.py:321-329 + turn_log LOGGED_TYPES giữ nguyên; preview emit bỏ cost/assistant_done, không thay ledger/cost/history. Request_id/câu mẫu/rate vẫn cùng blob6686b5e đã review. web/protocol.js không có diff; không đổi binary. Kết luận: cần sửa M1 trước gộp toàn bộ phần server. Không lấy kết quả CPU cũ làm PASS cho b134227.
- Không tạo commit review vì yêu cầu chỉ đọc. Nhánh code vẫn la-brain-t5.70-runner/502b475; không đổi WIP. Chờ owner sửa M1 hoặc hash M3 tiếp.

### 2026-10-23 17:55:19 +0700 — Report source-review đã commit riêng
- Nhánh la-brain-review-ui-server từ main f6027e1, hash e98c66cb34b9acfb5e808034a6ed30b8cba1a48d. Chỉ file server/brain/LA-UI-SERVER-REVIEW.md, không lẫn WIP runner.
- Review ghim b134227, main2372a15/base2f5ec08; lỗi M1 stop/detach preview ngoài draft, khác M1 speech_start đã sửa. L1 state FakeVoice thiếu preview. Đã gửi lead/frontend.
- Chờ la-frontend gửi M3 kèm bản sửa M1; không mở việc mới. Runner T5.70 giữ la-brain-t5.70-runner/502b475 (cha WIP cd961d0 UNRUN); không GO API/GPU/server.

### 2026-10-23 18:00:06 +0700 — M1 stop/detach đã kiểm lại
- Bằng chứng f05bf4cd96b79ef30fc1d6fc2700f299d8c46626, nhánh la-brain-review-ui-server, cha e98c66c. Report LA-UI-SERVER-REVIEW.md cập nhật và script reviews/t593_lifecycle_recheck.py.
- Scratch .worktrees/la-brain-review-t593-app đang ở HEAD b134227 với patch23556fb được cherry-pick --no-commit (4 file voice/contract/test staged), chỉ dùng review, không nhầm với la-ui/main.
- 4/4 Event: stop trước byte0→0; stop đang phát1→1; detach/resume trước byte0→0; detach/resume đang phát1→1; PCM resumed0, user_stop, synth đóng, ledger0. Một log LLM_DRAIN_SUMMARY unavailable của harness được ghi rõ, không thuộc phép kiểm này.
- Đã báo lead/voice/frontend đạt; không API/GPU/worker/server/browser. Chờ M3 và L1 state FakeVoice, không dùng kiểm M1 này làm nghiệm thu M3.

### 2026-10-23 18:08:45 +0700 — Review M3 hoàn tất
- M3 27345d1: ĐẠT production; app preview 5 PASS, Event lifecycle 4/4, audio guard chặn 2 ca stop/kết nối cũ và giữ audio lượt thường. Một THẤP: fakes.py:352 idle sau interrupt thiếu turn/preview. Report da4e7fe9717b726d9837c86b68b7f3874824178d. Không API/GPU/cổng/browser.
- Nhánh la-brain-review-ui-server; chỉ commit docs LA-UI-SERVER-REVIEW.md. Scratch la-brain-review-t593-app ghim sạch 27345d1 (không còn patch staged b134227).
- Test tái lập: CUDA_VISIBLE_DEVICES= venv chính/bin/python -m pytest -q server/app/tests/test_tts_preview.py; Event script tại server/brain/reviews/t593_lifecycle_recheck.py, chạy với PYTHONPATH checkout M3. Chỉ CPU và fake.
- Đã gửi lead/frontend; chờ owner sửa điểm thấp. Runner T5.70 giữ nguyên nhánh la-brain-t5.70-runner/502b475; phần live binding cd961d0 UNRUN. Không mở việc mới.

### 2026-10-23 18:21:06 +0700 — Mốc T5.70 live ports offline
- 2026-10-23 18:21:06 +0700 — DONE mốc offline T5.70 controller/slot/usage HTTP, 7e198f8915a570002c754b87cd090a05022472b2; 58 test +37 subtest PASS (4,54 s). Chưa CLI live/GO; không API/key thật/GPU/server/Firefox.
- Nhánh la-brain-t5.70-runner, cha 502b475; không gộp main. Slot O_EXCL bền (crash giữ file), controller sở hữu server/gate ACK và frame, HTTP usage một key/Decimal/day_basis không retry. PinnedKey chỉ đọc khi slot hợp lệ; tests mở fixture, không key thật.
- Đã chạy 5 file: test_t570_live_ports, test_t570_finalize, test_runner_t570, test_t570_analysis, test_t570_pipeline bằng .venv chính, CUDA_VISIBLE_DEVICES=, TMPDIR=.review-t593-tmp. Thêm cổng drain task/state voice và draft: STT chưa mở request vẫn pending.
- Còn trước GO: dựng trên main/hook đã gộp; nối startup/readiness voice thật + provider PinnedKey và kiểm đường TTS; chốt đường slot chung/lịch settle/chứng cứ drain cũ; entrypoint điều phối controller/finalizer + toàn WS fixture. live_binding_reviewed=false, CLI vẫn chỉ prepare/analyze. Không lấy test mock làm proof server/GET thật.
- File untracked server/brain/t5.70-preflight.json cũ giữ nguyên, không dùng xin GO. Report/lệnh trong T5.70-RUNNER.md.

### 2026-10-23 18:34:51 +0700 — T5.70 entrypoint WS offline
- a5bf6067c87956c9d54a9eba15be9b37fee81fea trên la-brain-t5.70-runner, cha 7e198f8; chưa gộp main. Mốc theo lead18:21/18:27.
- WSExperiment nối startup voice thật (test patch preload) + readiness hai lần, RuntimeBinding/AppSession, controller, run, finalizer; chỉ dừng supervisor riêng. Slot chung data/api-run-slot.json ở main, execution_plan ghim port/lịch settle/hash giá. PinnedKey chung LLM/TTS/usage. Getter usage lỗi không được gọi HTTP lần hai. Data symlink/artifact cũ bị chặn.
- Bộ 6 test file: test_t570_entrypoint, live_ports, finalize, test_runner_t570, analysis, pipeline: 69 PASS +37 subtest 7,36s. Sau guard data symlink: entrypoint 11 PASS 2,78s. ASGI trong RAM + fake provider/TTS/VAD; không socket/GPU/API/key thật. Câu hỏi fixture gửi text trong test vòng WS, không coi là coral/STT thực. Lệnh trong T5.70-RUNNER.md.
- LIVE_ENTRYPOINT_ENABLED=False; CLI chỉ prepare/analyze. Tiếp: review lead/QA/voice, dựng cùng main/hook, chốt lịch settle thật và GO/slot, rồi mới test startup/coral/STT/uvicorn thật. Không tự bật CLI. File t5.70-preflight.json untracked cũ giữ nguyên, không dùng GO.
- Xen kiểm M3: scratch la-brain-review-t593-app sạch tại 2fd0b6e, low fake idle interrupt đã sửa e761dcb, 1 PASS 0,27s; đã gửi lead/frontend. Không review lại toàn bộ UI.

### 2026-10-23 18:40:40 +0700 — DONE sửa review voice T5.70
[la-brain 2026-10-23 18:40:40 +0700] T5.70 sửa V1/T1–T3: b461e1206f2aa120317153dcb4bc8d02bc8a957c trên la-brain-t5.70-runner, sau pick 4faafcc→286cec2 và d47d482→fd40ab3 (cần đủ chuỗi trên a5bf606). Hai cổng dùng measure_ready(health mới), journal ok/why. Chưa ready trước server thì close supervisor riêng, ghi stopped/error_type; slot vẫn giữ. Cổng sau server fail thì đóng admission, giữ handles. privacy theo engine đầu, mặc định local. 79 test +37 subtest PASS, 1 GPU deselected, 9,12 s; có degraded/worker failed/close lỗi/mất readiness sau server/WS welcome local. Không API/GPU/key thật/cổng. CLI live vẫn đóng. Report T5.70-RUNNER.md. T5.40 tiếp sau mốc này.

[la-brain 2026-10-23 18:42:35 +0700] Sửa T3 theo đính chính: 5212983bf2a7e38e43357c2c16f5e18ad9e7a6f4, commit mới sau b461e12, nhánh la-brain-t5.70-runner. Gọi đúng app.wiring.tts_privacy(tts_chain(VoiceConfig.from_toml(config.as_dict()).tts)) cho cả tts/tts_mode. VieNeu→openai→Piper = ShopAIKey (gpt-4o-mini-tts)/shop; thuần local = trong máy/local; engine lạ = null/null, bỏ mặc định local. 38 test +12 subtest PASS, 1 GPU deselected (4,10 s), có welcome qua WS trong RAM. Không đổi app/voice, không API/GPU/key thật/cổng. V1/T1/T2 giữ nguyên. Đã ghi note runner, batch2 voice 5d39d8e chưa pick; ghép sau cần chạy lại runner như lead dặn.

[la-brain 2026-10-23 18:50:00 +0700] T5.40 mốc offline 01061db609077f3d59427ebb6aa6cd6b7b9e501b, nhánh la-brain-t5.40-followup từ main c158d45. Cache core đã có trên main; giữ false và body cũ khi off. Bổ sung test RuntimeFactory→HTTP giả→Engine→SQLite: off/miss/hit/no-cache đều cùng reserve đầy đủ giá max(input/cacheWrite/cacheRead)+240output, thiếu reserve dù đủ hit-cost vẫn chặn trước POST; settle theo usage đúng một lần. Prefix longest/boundary test; manifest ghi2341byte/781token ước tính UTF8÷3, actual/eligible=null. 45 test +87 subtest PASS0,91s. Probe3 request max60 vẫn preflight58,784375đ theo snapshot, chưa GO/API. PLAN ghi rõ runner probe cũ cần nối slot/ngày/lịch settle trước xin GO; 2s chỉ quan sát, không chứng minh hết tiền trễ. Tiếp sửa P2 cleanup/close confirmation mà PO vừa tìm ở T5.70.

### 2026-10-23 18:53:20 +0700 — DONE T5.70 sửa PO cleanup
[la-brain 2026-10-23 18:53:20 +0700] Sửa PO R1/R2 trên 5212983: d7affb3bec2f76be510de13504cf1efbcd52957c (la-brain-t5.70-runner). prepare_real_voice dọn supervisor OWNED khi preload/health/factory ném lỗi, VoiceStartupError mang loại lỗi/kết quả cleanup về journal. Entry dọn mọi lỗi sau có VoiceReady nhưng TRƯỚC lần thử controller.start; sau start giữ handles/admission như cũ. close kiểm proc trước + sau stop: poll phải thoát; xoá handle mà proc cũ còn sống vẫn false; thread riêng chưa dừng cũng false. stop lỗi vẫn dọn supervisor tiếp, không stop_all. 84 test +47 subtest PASS, 1 GPU deselected (10,44s); không API/GPU/worker/key thật/cổng. CLI vẫn đóng, slot/fence giữ. Nhờ PO/voice kiểm lại 3 probe đã tái hiện. T5.40 mốc riêng01061db đã gửi lead; chưa gọi probe.
Bước tiếp: review d7affb3; batch2 voice 5d39d8e chưa ghép vào runner, khi ghép chạy lại test. T5.40 nhánh la-brain-t5.40-followup/01061db cờ false, 45test+87subtest; cần runner slot/ngày/settle trước xin GO3POST60đ. Untracked server/brain/t5.70-preflight.json cũ giữ nguyên, không dùng GO. Test dùng .venv chính, CUDA_VISIBLE_DEVICES=, PYTHONDONTWRITEBYTECODE=1, TMPDIR=.review-t593-tmp, pytest -p no:cacheprovider (sáu file runner+voice/test_health -m not gpu).

### 2026-10-23 18:56:52 +0700 — DONE ghép T5.70/batch2
[la-brain 2026-10-23 18:56:52 +0700] Ghép T5.70 xong: e5c5cb34328af2cd9aed068431701b8b491d1964, nhánh mới la-brain-t5.70-on-main-e4db245 từ main e4db245. Đủ voice batch2 1bb71e7..5d39d8e, health 4faafcc/d47d482 và runner tới d7affb3. Giữ nhánh cũ, không amend. Chỉ xung đột docs/contracts/voice.md: giữ cả mục17 nghe thử +18 readiness. Source speaker/textnorm/replay khớp5d39d8e; runner/binding/startup/entrypoint khớp d7affb3. Test sáu file runner + server/voice/tests -m not gpu: 519 PASS +47 subtest, 4 GPU deselected,113,06s. Không API/GPU/app/877x/Firefox. cache=false, any_comma=false/min25, CLI live=false. Report/lệnh/mappinghash trong T5.70-RUNNER.md; cần toàn nhánh ứng viên, không chỉ commit docs cuối. Chưa gộp main. Slot test CPU đã trả.
Tiếp: lead review nhánh ứng viên; PO đang kiểm lại P2 cleanup d7affb3 (source trên nhánh mới giống hệt). Không bật CLI/probe khi chưa có GO. T5.40 milestone01061db ở nhánh riêng, chưa đưa vào nhánh T5.70 này. Untracked t5.70-preflight.json cũ giữ nguyên, không làm planGO; cần dựng plan mới trước lần chạy thật.

### 2026-10-23 19:02:11 +0700 — DONE hồ sơ xin GO T5.70/T5.40
[la-brain 2026-10-23 19:02:11 +0700] GO-request docs xong: 9114ad1a44334b606c4b43d1f7c65dc036789706 (1 file server/brain/T5.70-GO-REQUEST.md, trên ứng viên e5c5cb3). GO A đề xuất1500đ/run,750đ/arm,60ca+8prelude (không gọi đó là68/136POST cố định); GO B riêng đúng3POST60đ/cache, preflight58,784375đ. Slot chung, ngày ledger/key cumulative, lịch settle đề xuất[0,30,120] sau shutdown sạch/chờ duyệt, điều kiện dừng+cleanup+artifact. Ghi PO d45dec7 đóng3probe chỉ mã/fixture. Chưa sẵn CLI live: còn commit CLI/review, kiểm guard TTS ngoài VieNeu và readiness wait; probe cache còn slot/ngày/settle. Không tự mở cờ/GO, không chạy. Kiểm docs5link nội bộ tồn tại+diff sạch; không pytest/API/GPU/server. Có thể pick riêng9114ad1 vì chỉdocs.
Nhánh hiện tại la-brain-t5.70-on-main-e4db245; bản ứng viên code vẫn e5c5cb3, 9114ad1 chỉdocs. Chờ lead review/giao xử lý các cổng live còn thiếu; không tự chạy. File t5.70-preflight.json untracked cũ vẫn giữ nguyên, không dùngGO.

### 2026-10-23 19:07:21 +0700 — Nhận dự phòng voice, chỉ rà offline
- PO điều phối dự phòng; lead/voice/frontend hết quota đến20:50 theo tin PO, không suy quyền merge/duyệt. Tôi giữ livefalse và không sửa web/la-ui-2/mini (QA sở hữu).
- Đã đọc status/la-voice.md và handoff/la-voice.md; handoff voice còn cũ (T5.42/soak), không dùng các lệnh GPU/GO cũ. Nối tiến độ theo status+hash: f0d0d78 công cụ echo_bargein_report offline (4 test mới, voice báo388 notgpu); 6803d95 trạng thái nghe thử mini đã ghép theo PO, không làm lại.
- Voice status ghi GPU main e4db245 chạy18:53:03–18:55:09 xong: voice398pass, app test_voice_that1pass; đây là lời báo đã ghi, không phải lần tôi đo. Không chạy lại/không kiểm GPU hiện tại.
- Việc hiện tại: checklist TTS toàn chuỗi/PinnedKey/readiness wait/cleanup theo contract18+d45dec7; không sửa server/voice. Nếu cần thay voice phải báo phạm vi/hash trước, commit làm thay cho la-voice trên nhánh phù hợp; chưa GO GPU.

### 2026-10-23 19:14:39 +0700 — DONE checklist trước CLI / chờ giao sửa
Checklist T5.70 trước CLI: 6650fb29441579428f9355ca08f662cf34f5d0be, server/brain/T5.70-PRECLI-CHECKLIST.md. Source chỉ ra thiếu guard readiness mỗi cặp, TTS thực tế/fallback, pin any_comma=false; probe CPU 9 ca: 3 đối chứng khớp, 6 dữ liệu pid/problems sai vẫn được measure_ready chấp nhận. Cleanup R1/R2 giữ bằng chứng PO d45dec7 đã đóng. Chưa sửa voice/app/web, chưa mở CLI, chưa API/GPU/key thật/worker/877x/Firefox. Chờ PO/lead giao phạm vi sửa; readiness wait và lịch settle vẫn cần lead chốt.
Nhánh la-brain-t5.70-on-main-e4db245, nền e5c5cb3 + 9114ad1; commit mới chỉ checklist + probe + evidence. Bước tiếp: PO chốt phạm vi sửa theo contract; trước khi sửa health.py/test_health của voice phải báo phạm vi/hash và commit làm thay cho la-voice. Không tự chọn vòng chờ hoặc lịch settle. QA tiếp tục toàn bộ web/la-ui-2/mini. Các mốc voice f0d0d78/6803d95 và GPU18:53–18:55 đã nối ở trên, không chạy lại.
Lệnh tái hiện nhỏ (chỉ khi cần): CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m server.brain.reviews.t570_precli_readiness_probe. Exit0 là ghi kết quả, contract_mismatches=6 không phải PASS. Untracked t5.70-preflight.json cũ giữ nguyên, không dùng GO.

### 2026-10-23 19:31:56 +0700 — DONE/bàn giao dự phòng voice C3, chờ review
DONE sửa C1/C2/C4 và bàn giao C3 riêng; report fa76b12f980561e90ec83ee3c51d81d0a6613553 server/brain/T5.70-PRECLI-FIXES.md. Brain chuỗi2b71ef7→87002f6→8081a76→bfc9f4c→f2e4238 (readiness từng nhánh, guard event muộn, pin any_comma=false/guard, tách pending khỏi fallback). C3 046388bb73f2f811be71ddc64eb2f19c77a2cae6 nhánh la-brain-voice-t570-c3 cha6650fb2 đúng2file voice, có làm thay cho la-voice; chưa ghép vào brain/main. 25fixture C3:9gốc khớp+14âm+2dương,6mismatch lịch sử giữ nguyên.
C1 focused27test+18sub; C2 ban đầu32+29sub; C4 4+7sub; P2pin1test; C2-TEMP mới11+17sub (1,31s); các bộ trùng không cộng tổng. C3 25pass/5deselected0,06s. Chỉ owner CPUfixture, không QA/runtime proof. QA61702da source-only pin8081a76; haifix saupin đã gửi, chờ phụlục. Không chạy lại cleanupd45 hoặc bộđãđạt.
C2 unknown/pending không tự coi fallback; chỉ dùng cổng drain sạch/before_pair sẵn có, thiếu engine vẫn không PASS/mở lượt kế. Giữ forward/thu nốt/settle, unknown20đ giữ nguyên trong fixture. Lịchwait/settle/CLI chờlead, không thêm retry hoặc thời gian chờ.
WorktreeC3 /home/duckcy/work/live-assistant/.worktrees/la-brain-voice-t570-c3 sạch, chỉ health.py/test_health.py; worktree/branch voicegốc không đổi. Lệnh đã chạy (không cần lặp): CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 TMPDIR=/home/duckcy/work/live-assistant/.worktrees/la-brain/.review-t593-tmp /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider server/voice/tests/test_health.py -k c3 -m "not gpu".
Brain ởla-brain-t5.70-on-main-e4db245; health trênnhánhbrain vẫntrướcC3, KHÔNG tựghép. Bước tiếp: PO/QA source review hashes, lead quyếtghép+thiếtkế/GO. CLI=false; khôngAPI/GPU/healththật/model/worker/key/listener/Firefox. QA giữweb/la-ui-2/mini. Cácmốcvoice f0d0d78/6803d95/GPU18:53–18:55 đãnối, khôngchạylại. Untracked t5.70-preflight.json cũ giữ nguyên, không dùngGO.

### 2026-10-23 21:36:34 +0700 — WIP ứng viên T5.70 theo lead21:18/21:22
Nhánh mới la-brain-t570-live-gated từ main f0994c2, đã ghép chuỗi cũ tới fa76b12, C3 sau voice NHẬN thành90401c4; mã pid rõ hơn2d2a6e3 (30test/1gpu deselected). Đang cài readiness180/30; override chỉVieNeu trongRAM; GPU/8770 trướcstartup vàPID allowlist mỗi cặp; 1mồi D02 key không chấm nhưng tính tiền; gap_s; CLI JSONGO+SHA lead công bố, cờFalse. Lead đã chọn parent/child: con chạy rồi thoát; cha kiểmGPU/socket trướcsettle[0,30,120]. Mã mới chưatest, chưacommit; không chạyAPI/GPU/worker/cổng/realhealth. Tiếp: hoàn tất fixtureports/testCPU rồi full runner+voice notgpu theo giao.

### 2026-10-23 21:46:40 +0700 — G2 đóng băng, pytest đã dừng
G2 đóng băng: đã gửi SIGINT đúng pytest sở hữu PID95931 và cwd la-brain; exec session57884 kết thúc exit2. KHÔNG chạy test mới tới lead báo xong. Bộ runner+voice chưa hoàn tất, không báo PASS. WIP d2e64e2 trên la-brain-t570-live-gated, cờFalse; khôngAPI/GPU/worker thật/key/Firefox/cổng. Chỉ code/docs nhẹ được phép; docs GO-REQUEST và test tiếp còn chờ.
C3đãghép90401c4 theo voiceNHẬN; mãpid2d2a6e3 (30test/1deselected). Parent/child,GOJSON+SHApublished,overrideVieNeu-only,readiness180/30,settle[0,30,120],mồiD02 key vàgap đãcàiWIP nhưngchưađủkiểm. Log bộbịngắt:.review-t570-live/candidate-suite.txt. Không tựchạylại.

### 2026-10-23T22:24:48+07:00 — T5.70 bàn giao ứng viên
T5.70 ứng viên mới f7f6e378527cbf8ce7f57ce47a9c79f382bc3d4e, nhánh la-brain-t570-live-gated (toàn nhánh từ main f0994c2, không pick chỉ HEAD). Có C3+vieneu_pid_invalid, VieNeu-only RAM, readiness180/30+mỗi nhánh, GPU allowlist, gap/mồi, parent-child cleanup/settle[0,30,120], GO JSON+SHA công bố. LIVE_ENTRYPOINT_ENABLED=False. CPU đầy đủ568 pass+90sub/4GPU deselected; sau sửa cuối49+34sub pass. Báo cáo T5.70-LIVE-CANDIDATE.md và GO-REQUEST.md. Chưa API/GPU/worker/realhealth/key/cổng/Firefox. Tiếp ledger theo22:17 nhánh mới main; T5.68 xếp sau.
Test: CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 TMPDIR=$PWD/.review-t570-live .venv-chung/bin/python -m pytest -q -p no:cacheprovider server/brain/test_runner_t570.py server/brain/test_t570*.py server/voice/tests -m "not gpu". Log scratch resumed-suite/final-focused. Không chạy lại khi không có thay đổi.

### 2026-10-23T22:29:00+07:00 — ledger/TTS metadata
Lead22:17 ledger+tts_requests xong 4fa46d0cd4b50dae5553300929acc0fb92e988e7, nhánh la-brain-tts-ledger-meta từ main9a96704, commit riêng sạch. 76test+13sub PASS5,87s CPU. Contract brain.md mục9: tts_requests array (last/rows), {request_id:string, engine:string hoặc "unknown", vnd:number>=0, cost_status:reserved|estimated|final|unknown}, không nullable; absent bản cũ=thiếu chứng cứ; event muộn upsertID, không cộng hai lần. requests.bucket luôn sid:turn:utt; bảng phụ unlimited_bucket_requests loại khoản saupromote khỏi subtotal nền, admission/tiền giữ nguyên, không backfillDBthật. T5.70 ArmLedger cần forward bucket khi ghép (tôi sửa cùng P2 Ctrl+C). Báo cáo server/brain/TTS-REQUEST-METADATA.md. Không API/GPU.
T5.70 f7f6e37 voice review đạt, QA phát hiện parent Ctrl+C không truyền stop sang child. Đã nhận lỗi, chưa GO. Tiếp sửa cooperative stop, giữ drain/slot. T5.68 tiếp sau.

### 2026-10-23T22:34:59+07:00 — T5.70 sửa review QA
T5.70 sửa P2 Ctrl+C và PIN2: 6558e860bf1f854f231b647e42e821bca603cb5c trên la-brain-t570-live-gated, sau f7f6e37, không amend. Pipe chỉ cha giữ đầu ghi: cancel/cha chết→EOF; con chặn reserve+key trướcPOST, ngừng admission WS, vẫn drain/settle đã gửi; cha chờ exit rồi kiểm cleanup, giữslot, khôngGET khi bịngắt. source_code_pins ghim code server/bin/config/web/bench/profiles; mock đổi byte ledger cùngHEAD bịchặn; khôngkhóa status/data. CPU79test+55sub PASS12,57s (pipe/Popen giả, khôngspawn). CLI=False. Voice1thấp allowed-PIDđãbỏ. ArmLedger forward bucket tươngthích4fa46d0 khi ghép. Báo cáo T5.70-LIVE-CANDIDATE.md. Xin QA kiểm lại2P2; khôngGO thật. T5.68 đãmain, tôi đưa đoEnter/cache/câuđầungắn vào hàng L57, khôngtựprobe.
Nhánh ledger la-brain-tts-ledger-meta/4fa46d0 từ main9a96704 không chứa runner. Lệnh test T570: test_t570_stop/live_gate/entrypoint/live_ports + test_runner_t570, CUDA_VISIBLE_DEVICES=, -p no:cacheprovider. Scratch stop-pin-check.txt; không chạy thêm khi không thay đổi. Khôngmerge main/API/GPU/key/worker/cổng/Firefox.

### 2026-10-23T22:46:36+07:00 — Android brain port offline
L58 Android brain port xong docs-only 5522ef3ffb1b6dfc113a93c909507838ab4e0da5, nhánh la-brain-android-port từ maine601fbf. docs/spec/android-brain-port.md: mapping module giữ/chuyển/bỏ A3/A5; prompt/frame/model/stream/drain L36-L52; Decimal+SQLite+0đ/bucket/lateTTS; đối soát/key version; Keystore giữ khóa mã hóa, ciphertext riêng app; đề xuất vector JSON+oracle pin Python (chưa xuất/chưaKotlin). Hai điểm trước A3: hour7k hiện phụ thuộc observe/memory policy; 2ledger thiết bị không tự giữ capteam20k. Không tự chọn key/quota/backend. Đã kiểm link/JSON/tên test nguồn, khôngpytest/API/GPU/SDK/APK. QA đã đóng2P2T5706558e86 mứcCPU theo5901cc5; chưaGO. Ledger4fa46d0 đangQA review.
T570 la-brain-t570-live-gated/6558e86; CLI=false, chờleadreview/ghép/GO. Ledger la-brain-tts-ledger-meta/4fa46d0 riêng, QA đangreviewreader. T5.68 đãmain; hàngviệc L57 đoEnter/cache/câuđầungắn chờGO. Không thay code/app/web/voice trênnhánhdocs.

### 2026-10-23T22:50:45+07:00 — nhận review QA ledger/TTS
QA báo review 4fa46d0 ĐẠT CPU + reader(c) GREEN, report 4691bf5bceae14efdac5923e1aad364e754374a8 (bench/TTS-REQUESTS-REVIEW.md). Producer 54 test + 7 subtest/3,88s; reader 93 PASS; fixture CostTracker/Gate/Ledger thật → reader bind 2 ID TTS, unknown10, dedup event muộn PASS. Ghép ArmLedger 6558e86 với Gate/ledger 4fa46d0 bằng CPU giữ bucket post-hedge50, subtotal nền40/tổng90 PASS. Đây là số QA báo, brain không chạy lại hoặc xác nhận runtime. QA không sửa dữ liệu G2, không merge source; lead đã nhận hash để gộp. Giữ CLI T5.70=False; không API/GPU/worker/key/cổng/Firefox, không tự gộp main.

### 2026-10-23T23:05:24+07:00 — Android vector JSON v1
Android theo22:55 xong bce37132a73057f6920bb2e0baaf5751fbcc11e6, nhánh la-brain-android-vectors (nền maind7ebb29 + docs5522ef3 + ledger4fa46d0; cần cả chuỗi). Đã ghi trần local5000/ngày, hour7000 luônbật độc lập; lead kiểm shopusage tổngkey/team20000 trướcGO, không đồng bộledger. Xuất36JSON: ledger9/giá6/prompt8/đốisoát9/quỹGO4, server/brain/android_vectors/v1. Oracle pin3b0495e402aef58fb6a06fd6c17f08a45eb67798,102sourceSHA. Unit13+2sub PASS3,92s; exporter --check OFFLINE_MATCH36, bytes deterministic, negative đổi code/artifact bịchặn. VectorSHA6feb7cd45340d39f20d6dc80921acc7915468cbfee42a6aa88945713ab1ffe95. Lớp oracle Android thêm hourgate riêng, không đổi runtimePC. Chưa Kotlin/SSE-drain vector/Keystore/runtime; promptimage làbytegiả serialize, khôngdecodeảnh. KhôngAPI/GPU/key/ADB/dataG2. Xin QA review source/vector; chi tiết REPORT.md + README.
Lệnh CPU: .venvchung/bin/python -m server.brain.export_android_vectors --check server/brain/android_vectors/v1; CUDA_VISIBLE_DEVICES=, PYTHONDONTWRITEBYTECODE=1. Pin source102files: nếu main khácsource thì check fail đúngý, khôngregenerate golden tựđộng. Trướcghép cầnleadreviewgiữoraclecommittronggit. Khôngmerge main. T5706558e86 và ledger4fa46d0 đãQAđạt, chưaGO.

### 2026-10-23T23:22:14+07:00 — đóng hai P2 Android và tương đương ledger
Nhánh la-brain-android-vectors HEAD 8e7fd64f909c98ef2ce0dffdda22050f6dda1c9e. Commit ledger riêng fb04f810b6d84253e07bd0e5703cf6ca983fb0da: reserve_hedge bỏ kwargs bucket/bucket_cap khi None, giữ metadata khi có; chuyển test_total_deadline_detaches_both giờ thật80ms sang ManualTimers để tất định, không đổi deadline sản phẩm. Lead cherry-pick commit này sau4fa46d0; không cần kéo Android để sửa ledger.
Android source fix 18580d28ebd61b8e35310c4ff831bb36a2359594, artifact v2 8e7fd64f909c98ef2ce0dffdda22050f6dda1c9e; nguồn QA e8f91ab4. Rate thiếu/khác/không dương/không hữu hạn bị scope_changed, metadata manifest strict trước replay. 38 vector CPU,102sourcepin, OFFLINE_MATCH; 36 cũ input+expected bằng nguyên v1, gitdiffv1+inputs-v1 rỗng. README+v2/REPORT.md ghi lệnh, SHA và giới hạn. Source pin phải giữ đúng commit khi ghép; không regenerate golden tự động. Oracle không cấp GO, chưa Kotlin/Android/SSE/drain/Keystore vector.
Toàn server/brain407passed+383sub/26,17s. Lệnh: CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 TMPDIR=$PWD/.review-t570-live /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider server/brain --ignore=server/brain/runtime-data. Bỏ riêng thư mục fixture cũ có symlink loop, QA đang xử lý collect; không sửa/xóa fixture hay config collect. Log .review-t570-live/android-ledger-all-brain-final.txt. Không cần chạy lại sau docs/artifact.
Check: cùng venv python -m server.brain.export_android_vectors --check server/brain/android_vectors/v2. Pin oracle18580d2; manifestSHA39a5fe82d239df38a349eabab23af57aa1d756d23b879f38fd19f5e10b86f7d9; vectorsSHA72b7eca99dc167c13b67adffc166e257feb48b0595b25e6c2dd8429d9b4e2454. Chờ QA/leadreview, không tự merge main. T5706558e86 CLI=false đãQAđạtCPU, khôngGOlive. KhôngAPI/GPU/key/worker/listener/Firefox/ADB. Untracked .review-t570-live/ và server/brain/t5.70-preflight.json giữ nguyên, không commit như GO.
