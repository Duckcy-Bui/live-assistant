# Handoff la-lead (bàn giao từ Claude sang kiro-cli, 23/10/2026)

## Cập nhật 2026-10-23 15:35 (la-lead kiro-cli, pane w3:p8)
- Phiên: `kiro-cli chat --model claude-opus-5.5 --effort max -a`, cwd `/home/duckcy/work/live-assistant`, KIRO_SESSION_ID `a0c7ea65-e26f-4d57-8aa2-48e97e0bcaf1`. Khôi phục tay sau reboot: lệnh trong trường note của `ops/sessions.json` (đã ghi id/cwd đúng cho la-lead, la-voice, la-frontend). w1:pH (Claude cũ) không đụng.
- Nhắc kiểm team: watchdog ping ~10 phút (lead-checks không có mốc ISO nên luôn coi cũ) + timer tạm `la-lead-nhac.timer` chạy `ops/lead-remind.sh` (`*:04/10`, chỉ nhắc khi lead-checks.md >12 phút; mất khi reboot).
- Đã gộp từ 14:55: T5.67 P2 → 091900a; T5.78 → 556dc56; T5.82 click → 1834c62 + 2c40e9a; T5.81 reader hội thoại 0600 → 7fc563b + 13195f5; T5.88 sửa rò test → 8d78105; **T5.85 cờ tắt → 3910016**; docs po → 7134608, bb8186d (ui-copy 25), bf97180 (g2-result mục 8); review đo T5.85 của qa → 523f4e6. Main 0b7a0d9.
- Contract T5.83 (lead chốt 15:14): card_mark kind card|auxiliary (cursor_y, cursor_x_return, think_ky, think_ki, cancel), arm một lần chụp ở speech_start, clear có ACK, lượt bị bỏ thì xác nhận lại attempt mới; acceptance 6 khoá trong log turns (giữ v=1) và bản chép JSON (clipboard → `data/acceptance/g2-retake-20261023-151617/hoi-thoai.json` 0600 QA tạo sẵn).
- Đang làm: la-frontend T5.83; la-brain phần T5.85 tiếp (commit bật cờ riêng chưa gộp + trace hạn header + 3 thấp của voice) rồi sửa T5.87; la-qa T5.89 (cổng sạch pending/reserved trước usage-after + bảng unknown theo lý do); la-po bước 11 g2-retake + soát chữ T5.83; la-voice review T5.86 brain 493c865.
- **T5.87 chưa gộp** (2 lần review lỗi cao: herdr không báo session kiro; process-info thật có 2 tiến trình kiro khớp). Chưa reboot máy.
- Trước buổi G2 bù: gộp T5.83, quyết bật T5.85 (cần commit bật cờ + T5.89 + bước 11), smoke, rồi mời chủ dự án (micro 50%, click cổng 8776, chia sẻ CỬA SỔ viewer.html, ?do_g2=1, GO + usage-before mới).
- Chủ dự án chưa trả lời: có nội dung riêng tư trên màn hình lúc chia sẻ cả màn hình ở buổi G2 không (G2-05).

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

## 2026-10-24T00:34:09+07:00 — PO điều phối dự phòng khi quota tới 02:10
- Đã xác nhận output thật: lead session limit 00:24/00:25/00:29; voice/frontend usage limit, đều reset02:10. PO chỉ điều phối, không merge main/duyệt thiết kế/cấp GO. Không khôi phục lệnh/GO cũ trong các phần bàn giao trước. Từ lệnh23:32 vẫn không API/GET usage/A06/adb/GPU qua đêm.
- Client cuối `bb43909a05c26e6a5fd81b8dcc54868971412003` sau f6054e6: QA `e5187553f3dab699f8f905a86d3f99d971b176af` + baseline `98f2eb94d58712f621f868762935b73e3e368753`, 125 JVM PASS/0fail-error-skip; ba P2 đóng mức client/JVM. QA dặn lấy baseline98f2eb9 và e518755 theo file, không merge cả nhánh QA. PO chưa gộp/duyệt ứng viên.
- Module voice a4ae040 có QA06fb3a1/38 JVM; bridge6adae6b có QA37fa87d/45 JVM và một probe riêng. Bridge vẫn ngoài APK sáng `abba1e4dcfa2881ae953460dc34a9df2c79d0d5a` (57 test, không INTERNET, chưa cài lại; UI trả lời mẫu). Giữ240 token, không160. Android TLS/SQLite/Keystore/Handler/loa/client+bridge+coordinator ghép chưa kiểm.
- Brain đã ghi bàn giao voice lúc00:32:32 và handoff mình theo giao PO; QA đang làm thay frontend checklist ghép chỉ đọc ở bench/ANDROID-A3-INTEGRATION-HANDOFF.md + bàn giao frontend. Không code/test/build mới hoặc đổi nhánh peer. Trạng thái T6.3 cây chính đã cập nhật; cột mô tả/người làm/bằng chứng giữ nguyên. File điều phối chưa commit, lead tự rà/commit khi trở lại.
- Khi trở lại đọc status/lead-checks, handoff brain/QA/voice/frontend mới; review client/chuỗi ghép, quyết GO riêng nếu cần sau khi chủ dự án cắm máy. Báo cáo sáng status/morning-report-20261024.md vẫn CHƯA GỬI,39dòng/mốc lead-checks00:09, cần cập nhật kết quả mới trước gửi. Kiểm quota từ02:12, chỉ trả vai khi thấy output mới; chưa tự tạo timer hoặc đánh thức các agent hết quota trước giờ.

## 2026-10-24T00:46:19+07:00 — Checklist ghép A3 xong, giữ chờ review của lead
- QA report `8529605571d8d8e7c423b301e3c1ed13d1a3cee0` + sửa mốc dữ liệu `b6a3a5d926defc6cca722b52999d427339c01354`. Cần cả hai nếu lấy report. Không merge cả nhánh QA; hai commit chỉ docs. Đã đọc/diff-check, chưa duyệt thiết kế/ghép/GO. QA dừng phần làm thay, handoff frontend/status cập nhật; brain đã xong bàn giao voice.
- Cần người giữ slot xác minh SHA-256 APK đầy đủ trước cài (hiện chỉ có08bb84c2…). Proposal GO7ada414 nói shutdown tối đa90s cần frontend/brain cùng lead rà:90s ép unknown không đồng nghĩa transport sạch; bb43909 shutdown vẫn chờ transport thật, không được dùng timer giả sạch. PO không sửa proposal/design.
- UI copy mục6.2 cập nhật trạng thái bằng chứng tại `ddd613ed34be6aed7c015efb5d399fadd26ebe4a` trên la-po: ba P2 đóng client/JVM theo QAe518755/125PASS, nhưng runtimeAndroid còn chờ; bảng câu/mã giữ nguyên theo f6054e6. Commit chưa vào main, chờ lead review.
- Mốc A2 được QA đính chính: lead-checks23:32/voice ghi tệp đọc trực tiếp đã kéo23:31 trước rút máy; sáng voice xác nhận bản lưu/giữ dữ liệu app trước cài, không tự đọc dữ liệu riêng hoặc adb qua đêm, không khẳng định backup đủ. Không lấy chỉ dẫn cũ chờ kéo làm trạng thái mới.
- Đã cập nhật cột trạng thái T6.3, các cột khác giữ nguyên. Cả hai phần dự phòng tài liệu đã xong; chờ lead reset và review, không tự ghép client/bridge vào APK mẫu, không API/GET/A06/adb/GPU.

- 2026-10-24T00:51:41+07:00 — PO đồng bộ nháp status/morning-report-20261024.md theo kết quả QA mới (39dòng, CHƯA GỬI); không còn ghi P2 client đang mở, câu lỗi khớp mã ghi mainf5dad74. Hai việc dự phòng tài liệu đã xong và dừng, không có code/test/ghép mới. Giữ các hash pending ở đoạn00:46:19; chờ lead review, không tự merge/duyệt/GO.
