# Handoff la-lead (bàn giao từ Claude sang kiro-cli, 23/10/2026)

## Cập nhật 2026-10-23 15:16 (la-lead kiro-cli, pane w3:p8)
- Phiên: `kiro-cli chat --model claude-opus-5.5 --effort max -a`, cwd `/home/duckcy/work/live-assistant`, KIRO_SESSION_ID `a0c7ea65-e26f-4d57-8aa2-48e97e0bcaf1` (resume: `kiro-cli chat --resume-id <id>` chạy đúng cwd đó). w1:pH (Claude cũ) đã bỏ tên, không đụng.
- Nhắc kiểm team: (1) watchdog ping la-lead mỗi ~10 phút (lead-checks không có mốc ISO nên watchdog luôn coi là cũ); (2) `ops/lead-remind.sh` + timer tạm `la-lead-nhac.timer` (`*:04/10`, chỉ nhắc khi lead-checks.md >12 phút; mất khi reboot, lệnh bật trong đầu script).
- Đã gộp từ 14:55: T5.67 P2 ac7dc148 → 091900a; T5.78 336528e → 556dc56; T5.82 d165fe5 + 5bb3bc8 → 1834c62 + 2c40e9a (DSP 28/28, click_sim bất lợi 8/8 ĐÚNG); po docs 96b7cee → 7134608. Main 6874186.
- Chờ review: **T5.85** 2fe59d0 (la-voice review chéo; bản ghép lead trên d4bdd92: brain 365 +330 subtest, app 151 PASS). Sau review mới quyết bật `collect_late_headers=true` cho G2 bù (la-brain chuẩn bị commit bật riêng, chưa gộp). **T5.86** brain 493c865 (ca57c2c đã ở main 07d507b) → la-voice review sau T5.85.
- Đang làm: la-frontend T5.83 theo contract lead chốt 15:14 (kind card/auxiliary, arm một lần chụp ở speech_start, clear có ACK, Chép hội thoại JSON → tệp 0600); la-qa T5.81 reader/runner theo cùng tên; la-po ui-copy mục 25 + cập nhật nháp g2-retake; la-brain T5.87 team_up kind kiro (kiro mở bằng `herdr pane run <pane> "kiro-cli chat …"`, không phải `agent start --kind kiro`).
- Trước buổi G2 bù còn: gộp T5.83 + T5.85 (và quyết cờ), smoke, rồi mời chủ dự án (micro 50%, đo click cổng 8776, chia sẻ CỬA SỔ viewer.html, ?do_g2=1, GO + usage-before mới).
- Chủ dự án chưa trả lời: có nội dung riêng tư trên màn hình lúc chia sẻ cả màn hình không (G2-05).

Bạn là **la-lead**: điều phối team Live Assistant (la-po, la-brain, la-qa: Codex; la-voice, la-frontend: kiro-cli; la-verify tắt). Cây chính `/home/duckcy/work/live-assistant`. Đọc `AGENTS.md`, `PROJECT-RULES.md`, `TEAM-PLAN.md`, `TASKS.md`, `docs/decisions.md` (L-01..L-51), `status/lead-checks.md` (nhật ký lead hôm nay, đọc 80 dòng cuối) trước khi làm.

## Cách lead làm việc (đã quen hôm nay)
- Gửi việc bằng `herdr agent prompt <tên> "[la-lead HH:MM] ..."` (giờ lấy từ `date`, KHÔNG ước lượng — R8). Đọc pane: `herdr agent read <tên> --source visible --lines 15`. Danh sách: `herdr agent list`.
- Không đụng pane w1:pN, w1:pF, w1:pG, w1:pK, w1:p1G và workspace w2. Không kill daemon codex app-server.
- **Gộp:** chỉ hash đã review, `git cherry-pick -x` (docs của la-po pick riêng). Code ghép trên worktree ứng viên `.worktrees/la-lead-cand-d` (`git checkout -q --detach main`, cherry-pick, chạy test CPU, rồi `git -C <cây chính> merge --ff-only <hash>`). Kiểm hash bằng `git log` nhánh của agent; la-qa từng gửi "PLACEHOLDER" — luôn lấy hash thật.
- Test CPU: `CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest -q -p no:cacheprovider server/app/tests --ignore=server/app/tests/test_voice_that.py`; `server/brain`; `server/voice/tests -m 'not gpu'`; `node --test web/tests/*.test.mjs`. Test GPU (test_voice_that, test_gpu_*) chỉ khi GPU trống và một tiến trình GPU mỗi lúc (báo trước).
- Commit điều phối (TASKS.md, status/, handoff/, ops/sessions.json, docs/decisions.md) ở cây chính, kết thúc bằng:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` (giữ dòng attribution như cũ nếu được yêu cầu).
- Mỗi lần kiểm team: ghi 1 dòng `status/lead-checks.md`, commit. Kiểm định kỳ ~10 phút (cron cũ chạy trong phiên Claude đã mất; tự đặt lại nhắc, watchdog `la-watchdog.timer` cũng gửi tin "Watchdog: ...").
- Trả lời chủ dự án bằng tiếng Việt có dấu, ngắn gọn, nói thẳng kết quả và việc cần chủ dự án làm. Không hỏi dồn; hỏi bằng chữ thường, không dùng hộp thoại chặn.
- An toàn: key chỉ `~/.config/shopaikey/live-assistant.key`, không in/đọc/cat key; không dùng key cũ AB Slides. Không push remote. Chạy trả tiền cần GO của lead + trần `--max-run-vnd`, mỗi lúc một lần (L-43). Trần 20.000đ/ngày. Máy chủ chỉ 127.0.0.1.

## Trạng thái G2 (23/10)
- WER đo lại **9,5% ĐẠT** (`data/wer/20261023-134047-owner.json`, mức thu 50%). Lần đầu 16,09% (thu hỏng + micro 100%).
- Buổi hỏi đáp 13:47–14:01, SID `s_04cc809483e7a236`, main c83bc4f. Thư mục `data/acceptance/g2-20261023-134558/` (usage-before, after, after-2, cost-diff, cost-diff-2, QA-G2-DRAFT.md, 0600). 18 lượt assistant_done/17 phát; final→playback p50 3323/p90 4793/max 6556 ms; L-21 null (chưa click). Tiền: shop 252,044đ, ledger 380,47 (known 229,85 + unknown 150,62 = 5 header_timeout) → G2-03 không đạt 50,95%.
- Sai lệch: chủ dự án chia sẻ CẢ MÀN HÌNH; con trỏ không thấy (lỗi frame-diff của trang, đã sửa T5.76); câu riêng tư TTS sai (đã sửa T5.74); test CPU la-frontend chạy chồng 13:42–13:46 lúc đọc WER.
- Báo cáo sơ bộ: `docs/spec/g2-result.md`. Kịch bản buổi bù: `docs/spec/g2-retake.md` (T5.80).
- **Chưa có trả lời của chủ dự án:** có nội dung riêng tư trên màn hình lúc chia sẻ không; hội thoại không còn (máy chủ đã tắt) → chấm nội dung ở buổi bù.
- L-51 (chủ dự án chọn a): G2-03 giữ luật, sửa hệ thống (T5.85).

## Việc đang mở (xem TASKS.md)
- la-brain: **T5.85** (attempt tách chưa header chờ nền tới usage, cờ tắt, off-equivalence), rồi **T5.86** (observe không hủy vì khung chỉ đổi con trỏ; contract candidate_ref) — phải xong trước khi bật T5.30 (observe/memory) sau khi G2 đạt (L-41). T5.70 plan A/B câu đầu ngắn sẵn (93d0aeb+e3a4d49+87c90ec), chạy cần GO sau buổi bù. T5.40 probe 3 POST/60đ cần GO.
- la-qa: **T5.82** trang đo click: d165fe5 chưa gộp; đang thêm sàn corr ≥0,15 trong vùng ứng viên + no_noise_floor + ca bất lợi click_sim (main c4e5f33). **T5.81** contract đánh dấu thẻ + runner chấm hội thoại 0600. Sửa P2 của la-po review T5.67 (`status/la-po-t5.67-review.md`).
- la-frontend: **T5.78** nhắc chia sẻ cả màn hình (ui-copy 24), rồi **T5.83** ô đánh dấu thẻ ?do_g2=1, rồi phần trang T5.86.
- la-voice: review chéo T5.85 khi có hash; T5.82 kiểm lại.
- la-po: rảnh sau review T5.67.
- Trước buổi G2 bù cần: T5.82 gộp, T5.83 gộp, T5.85 gộp (cờ), T5.78 gộp; smoke. Sau đó mời chủ dự án (micro 50%, đo click cổng 8776, chia sẻ CỬA SỔ viewer.html, ?do_g2=1, 30 thẻ, GO + usage-before mới).
- Chờ chủ dự án (không gấp): `status/owner-questions-g4.md` (Q1–Q5), `status/owner-questions-g3.md` (G3=a/b/c/d).
- T4.90b reboot recovery: code đã gộp, chờ reboot thật. **Lưu ý:** ops/team_up.py/sessions.json chưa biết agent kind `kiro` → sau reboot la-voice/la-frontend/la-lead có thể không tự lên; cần la-brain cập nhật.

## Main lúc bàn giao
`2f83f26` (+ commit handoff này). Ledger hôm nay ~3.340đ/20.000đ (ước tính: 2.963đ lúc 11:26 + buổi G2 380đ ledger).
