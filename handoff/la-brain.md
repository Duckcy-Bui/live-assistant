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
