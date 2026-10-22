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
