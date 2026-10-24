# Bàn giao la-voice

Cập nhật: 2026-10-24 10:30

## 0. Đọc trước khi làm
- Vai trò: la-voice (server/voice/: STT faster-whisper, VAD Silero, TTS VieNeu/shop/Piper, textnorm, spike, test voice). Đọc AGENTS.md, PROJECT-RULES.md, PLAN.md, TEAM-PLAN.md, TASKS.md ở cây chính.
- Worktree code: `/home/duckcy/work/live-assistant/.worktrees/la-voice`, nhánh `la-voice`, HEAD **6948d3e** (= main 1643f80 + 180467a hook đo + 6b49a59 replay + 5652744 T5.90 + 6948d3e doc ứng viên; GỘP SAU buổi G2 bù, theo thứ tự).
- Worktree tạm la-voice-rv-t585 ĐÃ GỠ lúc 16:18 (sau lượt GPU 16:15). Review sau thì tạo lại: `git worktree add --detach .worktrees/la-voice-rv <hash>`; dùng venv cây chính `/home/duckcy/work/live-assistant/.venv/bin/python`.
- File điều phối sửa ở CÂY CHÍNH bằng đường dẫn tuyệt đối: `/home/duckcy/work/live-assistant/{status/la-voice.md,handoff/la-voice.md}`. la-lead tự commit chúng.
- Nhắn tin: `herdr agent prompt <pane> "[la-voice → X] ..."`. Pane hiện tại (herdr agent list 15:2x): la-lead **w1:pH** (16:06 đã về lại phiên Claude cũ), la-brain **w3:p2**, la-frontend **w3:p4** (kiro), la-po **w3:p6**, la-qa **w3:p7**.

## 1. Đang làm / bước kế tiếp
- 11:08 L-61 chế độ cáp (lead duyệt 10:48): thiết kế docs/spike/android-stt-usb.md (nhánh **la-voice-stt-usb**, worktree .worktrees/la-voice-stt-usb, có symlink .venv KHÔNG commit): 16707dc doc, d1a1601 server/voice/usb_stt.py + test_usb_stt.py (17) + android/tools/cap-noi.sh, a023d7f ping, + commit khoá [app.usb_stt]. Android la-android-voice-a3 **faf6525** (KetNoiWs, PhienNgheCap, NguonNghe, ChonDuongNghe, CapAndroid.kt; 59 JVM). Frontend: hook 5f0c6da (la-frontend-usb-stt), NSC 4f237dc (la-android-a3-cap), đang ghép DieuPhien + nhãn. Cũng xong: PhienNghe phân đoạn d566f7e (mặc định tắt), nút A2 4b 6d1cad8 (la-android-voice). Chờ: A06 cắm lại → đo 4/4b (chủ dự án) và đường cáp; GPU thật qua /stt cần lead cho (một tiến trình).
  Test PC: `cd .worktrees/la-voice-stt-usb && CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest -q -p no:cacheprovider server/voice/tests/test_usb_stt.py`.
- 10:44: lần 6 A06 (10:39:31–10:44:06, APK 6c3b25e): 2b phân đoạn WER 0,3555 = thường, chốt p50 514 ms (thường 1589). la-android-voice HEAD có docs lần 6. Trên máy là APK A2 5f44c46; lead cài lại ứng viên. Đề xuất A3: PhienNghe dùng chế độ phân đoạn, cần thử micro trước.
- 10:38: lần 5 A06 (10:31:32–10:38:28, APK e75d756): đọc trực tiếp chủ dự án WER 0,4615 (36/78), 5/5 kết quả cuối; 2b phân đoạn thật: đoạn p50 509 ms nhưng ERROR_CLIENT sau stopListening làm mất chữ. la-android-voice HEAD: 6c3b25e (chốt bằng đoạn khi lỗi, chưa chạy máy) + docs lần 5. Trên máy đang là APK A2 e75d756 (lead cài lại ứng viên). Chờ: lượt ~4 phút chỉ nút 2b để có WER phân đoạn.
- 10:30: A2 lần 4 trên A06 (10:12:24–10:25:53, APK abba1e4 sha256 khớp): thường WER 0,3555/32 câu, biasing không tác dụng, 2b sai kiểu extra. la-android-voice **e75d756** (sửa 2b: EXTRA_SEGMENTED_SESSION = EXTRA_AUDIO_SOURCE kiểu String, stopListening trước đóng pipe, error_after_result, segment_ms_after_audio_end) + **85e3287** (docs lần 4). Kết quả thô .worktrees/la-android-voice/android/a2-ket-qua (không commit). Chờ: frontend pick e75d756 vào APK, lead cho lượt máy chỉ nút 2b (~4 phút) rồi a2-keo.sh. Công cụ chờ nút: scratchpad a2-cho.sh (dò "Đang chạy…" qua uiautomator); toạ độ nút A2 trên A06: 1 (360,191), 2 (360,425), 2b (360,542), 2c (360,659).
- 02:29: review phần giọng nối A3 **ee7241e** (nhánh la-android-a3-noi của frontend) ĐẠT JVM: 197 + 5 probe = 202/0, không INTERNET. Probe ở scratchpad la-voice (VoiceNoiProbeTest.kt, không commit). Thấp 1: NguonShop.kt:101 chỉ bắt StartRejected → lỗi khác thì lượt kẹt, micro nghỉ mãi; đề xuất onError('runtime_error'). Ghi nhận: micro nghỉ từ lúc gửi câu hỏi kể cả chờ model; câu mới khi đang trả lời bị bỏ (khác desktop). 02:50 quota OK, không có commit làm thay, nhánh không đổi; chờ việc.
- 00:05 (QUA ĐÊM): la-android-voice-a3 HEAD **6adae6b**: a4ae040 (P2 QA vượt khoá tamDung/tiepTuc; QA ĐẠT module CPU pin a4ae040, report 06fb3a1 bench/ANDROID-A3-VOICE-REVIEW.md) + 6adae6b (lead 23:59: GiaoChuTraLoi onText/onEnd/onError, giaoQua, hetGiao nối ShopMessagesClient la-brain 0f0a948; 40/0). Frontend APK sáng: la-android-a3-ui abba1e4 (có a4ae040, KHÔNG có 6adae6b theo lead 00:05; 6adae6b vào vòng A3 nối thật sau GO; pick thử sạch 64/0). QA ĐẠT 6adae6b bridge/JVM (report 37fa87d, 45/0); chưa chứng minh HTTP thật/Handler Android/loa. Lúc nối thật (frontend 00:05): DieuPhien đang coi mọi lyDo "loi:" là lỗi giọng đọc; phải tách "loi:tra_loi_*" (brain) sang sự kiện + câu la-po riêng. Đang nghỉ, chờ việc; sáng: lượt máy A06 theo runbook android/tools/a3-sang.md của frontend khi lead cho.
- 23:58 (QUA ĐÊM): la-android-voice-a3 HEAD **99dd68d**: sau 63dd86b có **48b663d** (P2 thứ hai QA: henImNeuThieu), 4e24649/63f86c1/dec3580/e7ce4e2 = pick -x A2 831549a/9115775/41de5be/9944b3d, **99dd68d** khoá KhoaNhanDang.CHUNG (A2Activity + PhienNghe, mã bận nhan_dang_dang_ban). 32 tests/0. QA kiểm 48b663d (riêng). Frontend pick 48b663d + 99dd68d lên ae1291a: cần thêm tham số khoa ở DieuPhien và khoa = KhoaNhanDang() trong DieuPhienTest (tôi thử 55/0). Chờ la-po câu cho nhan_dang_dang_ban.
- 23:53 (QUA ĐÊM): la-android-voice-a3 HEAD **63dd86b**: 0de8ef7, 05b118e, d427cfc (PhienNghe), **7b31167** (CongDoc + MayDocAndroid.taoCong: TrangThaiGiong, làm nóng synthesizeToFile ra cache ≤3 s, hàng đợi lượt đầu ≤5000 ms), **63dd86b** (P2 QA: datDangDoc giữ LOI). 29 tests/0, không INTERNET. Đã báo lead/frontend/qa. la-frontend la-android-a3-ui HEAD 923d61b (đã pick 05b118e, d427cfc + A2 5984a55/99f21fd/5a031a9), sẽ pick 7b31167/63dd86b. Lưu ý frontend: BoNhanDangAndroid (A3) không dùng khoá chống chạy chồng của A2 → đừng bấm nút A2 khi phiên A3 bật. Chờ QA review tiếp (test CPU của QA).
  Test: `cd .worktrees/la-android-voice-a3/android && ANDROID_HOME=$HOME/Android/Sdk JAVA_HOME=$HOME/Android/jdk-21 ./gradlew --no-daemon --offline clean assembleDebug testDebugUnitTest`; quyền: `$HOME/Android/Sdk/build-tools/35.0.0/aapt2 dump permissions app/build/outputs/apk/debug/app-debug.apk`.
- 23:34 (QUA ĐÊM: không A06/adb, không API, không GPU trừ khi lead giao): Android voice:
  - la-android-voice: 40471fb, cb4d728, bbbcd7b, 831549a, **9115775** (A2 + báo cáo docs/spike/android-a2-voice.md). la-frontend cherry-pick vào la-android (01ab151 có tới 831549a).
  - la-android-voice-a3: 0de8ef7 + 05b118e (gói vn.live.assistant.giong: CatCau port khớp Python 1284/1284, MayGoi theo ui-copy f494470, ChonGiong, DocTheoDoan, bản Android; 17 test JVM).
  - Kết quả A06: gói vi-VN đã tải; bộ câu WER tạm 0,344 (partial, 27 câu) vs Whisper 0,150/0,117; final rỗng chưa rõ lý do; đọc trực tiếp mới 1 câu. Kết quả thô android/a2-ket-qua/ (worktree la-android-voice, không commit).
  - SÁNG khi chủ dự án cắm máy (xin lead lượt): cài APK có 9115775, đọc lại 5 câu (nút 4, không chạy chồng), nút 2b (phân đoạn), đo pin 30'.
- 23:12: A2 Android voice đã ghép vào **la-android b146da5** (APK chung). Lượt máy kế: la-frontend rồi la-voice (chờ lead báo). Khi tới lượt: cài APK build từ b146da5, mở 'A2 giọng', chủ dự án bấm 1b (tải gói vi-VN, cần mạng), đọc lại bố cục bằng uiautomator dump /data/local/tmp, bấm 1 → android/tools/a2-day.sh → 2 → 3 → android/tools/a2-keo.sh. Ghi giờ dùng máy vào status (L-59). Review android-ui-copy đã gửi po+lead (4 góp ý).
- 21:39: T1.1 la-qa ĐẠT (a84d09b). Chuỗi la-voice-echo 4f2587b→13ff262→699459c→4485ebf→697609a→**3093190** (vad_trace_path g2-retake, session_start, trace 0600/0700 O_NOFOLLOW/O_NONBLOCK, lỗi trace không làm hỏng phiên). Review GO-REQUEST T5.70 đã gửi (handoff/la-voice-review-t570-go.txt). la-ui-2 aee36bb+9b55397 ĐẠT. Chờ lead.
- 21:20 (sau reset quota 21:18): (1) mini C03 nghe='chua_san_sang' → la-ui-mini-mic **149bc26** (từ la-ui-2 7127183; app cần sửa trangThaiNho). (2) C3 brain 046388b NHẬN. (3) la-voice-echo 4f2587b + **13ff262** (vad_trace_path g2-retake + session_start). Không GPU tới khi lead nhắn.
- 18:36: nhánh **la-voice-ready** (worktree .worktrees/la-voice-ready, từ main) 4faafcc + d47d482: voice.md mục 18 'voice sẵn sàng' + health.measure_ready. Review brain a5bf606 đã gửi (vừa: t570_entrypoint.py:144/:180 nhận degraded). Vẫn chờ la-ui gộp main → GPU một lần.
- 18:26: CHỜ la-lead nhắn la-ui đã gộp main → chạy một lần GPU: kiểm 8770 + nvidia-smi trống; `.venv/bin/python -m pytest -q -p no:cacheprovider server/voice/tests` và `server/app/tests/test_voice_that.py` trên main (worktree tạm detached), gỡ sau. Batch T5.70 mới: la-voice-t570-batch2 **468a34c** (main 6093407, 426 passed not gpu), chưa gộp. T5.58 đo lại 8e16e1f → main a94f2f0.
- 18:07: review M3 la-ui 27345d1 đã gửi (vừa: tts_stop barge_in không vẽ lại dải, app.js:1395; thấp: dải khi Nghe thử bằng loa, end_of_turn_ms không có trong features). T5.97 P2 la-qa sửa ở la-ui-mini **495c41a**. R08 fallback **6e8f7ae** (la-po đạt). Chờ việc.
- 18:01: T5.97 la-ui-mini **b49b699** (moThuGon: PiP chính, popup dự phòng; smoke 26/26). T5.93 cancel_preview la-voice-t593 **23556fb** (la-brain ĐẠT f05bf4c). R08 la-ui-settings **19842c2** (app cần privacy: m.privacy). Thứ tự pick T5.94/97: 5933a1b, 8cc5f9a, cd03211, 71a8909, 889795b, b49b699.
- 17:52: T5.94 spike thật + smoke la-ui-mini **889795b**: `node web/tests/smoke-mini-firefox.mjs` (cổng 8779, cấm 8770) 18/18. Firefox 153 CÓ documentPictureInPicture (dom.documentpip.enabled); bản này giữ window.open, PiP là task riêng nếu được giao. Thứ tự pick T5.94: 5933a1b, 8cc5f9a, cd03211, 71a8909, 889795b.
- 17:47: nhánh gộp sau G2 bù **la-voice-t570-batch** (worktree .worktrees/la-voice-t570-batch, từ main b29b4f1): f1bcd24 hook, 684e0a2 replay, 6ae16b8 any_comma, f0f2a30 doc; voice -m 'not gpu' 426 passed. KHÔNG gộp main. T5.94 đợt 3 la-ui-mini **71a8909** (ack khớp cmd, '(bị ngắt)' ở #mn-bi-ngat ngoài clamp, R07 dấu đóng nháy); mini 19, npm 138 passed. Hash V1 đúng là 544505d (không phải 0ca9bc6).
- 17:44: review chéo la-ui ccdc493+6686b5e đã gửi (vừa V1, thấp 3). V1 voice xong la-voice-t593 **544505d** (state preview:true; thứ tự pick T5.93: 2f373ae, aa2d4dc, dc3a237, 544505d). T5.94 sửa theo la-qa (bench/T5.94-MINI-REVIEW.md, 8d72161) ở la-ui-mini **cd03211**: mini.css (CSP), SID bắt buộc, client/ack/dedup, gui kiểm hạn, câu đầu; mini 17, npm 136 passed. ĐANG CHỜ la-qa kiểm lại cd03211; la-frontend nối app.js (V1, T2 xongMau khi player phát xong, R01).
- 17:3x đợt sửa sau review (đã gửi la-frontend + la-lead): M1 T5.93 la-voice-t593 **dc3a237** (speech_start hủy preview chờ byte đầu; la-brain ĐẠT); settings.js la-ui-settings **9124e5a** (hẹn 8 s/20 s cho Nghe thử, welcome xoá trạng thái, gui()===false báo ngay); mini R03 la-ui-mini **8cc5f9a** (mất kết nối khi phiên dừng không nói 'vẫn bật', CHU.khongMoDuoc b6639f7). GPU T5.93 đã chạy 1 lần 17:27:52–17:28:07: tới TTS_OUT đầu 139,8/114,3/121,2 ms, shop/Piper 0, worker đã gỡ (script ở scratchpad preview_gpu.py, không commit). Còn: app.js:1334 tts_stop preview → xongMau là việc của la-frontend.
- 17:26 T5.94 xong (thu gọn nổi phía trang): nhánh `la-ui-mini` (worktree .worktrees/la-ui-mini, từ main 5b3d5ca) **5933a1b**: web/mini-bridge.js, mini.html, mini.js, tests/mini.test.mjs (12), docs/spike/t5.94-mini.md (hướng dẫn nối app.js cho la-frontend + spike documentPictureInPicture là GIẢ THIẾT, chưa kiểm Firefox thật). Không sửa app.js. `cd web && npm test` 131 passed. Còn: la-po chốt câu `CHU.hetTien` (nháp) và câu khi trình duyệt chặn popup; kiểm PiP thật trên Firefox headless sau G2 bù (cách kiểm ở doc).
- 17:25 T5.93 (Nghe thử, phần voice): nhánh `la-voice-t593` (worktree .worktrees/la-voice-t593, có symlink .venv KHÔNG commit) 2f373ae + aa2d4dc: VoiceBridge.preview_voice(voice|None, text), VoiceSession.preview; contract voice.md mục 17; test_voice_preview 4. Phần app (ws tts_preview → tts_preview_result) là của la-frontend. GPU chưa chạy (chờ GO).
- 17:25 T5.92 (trang Cài đặt L-53 artboard 3): nhánh `la-ui-settings` (worktree .worktrees/la-ui-settings) eaa29b0 + 3845652; giữ id cd-*; unit JS 123/123; chờ la-frontend review/gộp la-ui và nối app.js (nhanNgheThu, dangPhatMau/xongMau, capNhatTien, veVePhien). Smoke Firefox chưa chạy.
- 17:10: T5.90 xong 5652744: [tts].first_clause_any_comma (mặc định false). Bật hay không chờ nghe thử sau G2 bù cùng đợt T5.70.
- 17:05: 6b49a59 replay 25→10 (server/voice/spike/first_clause_replay.py, test 7). Phát hiện: luật cắt sớm chỉ xét dấu phẩy ĐẦU TIÊN (ứng viên sửa riêng, chưa làm). G2 hỏi đáp 18/18 lượt chốt im lặng → T5.68 chưa có số Enter thật.
- 16:50 CHỜ runner T5.70 của la-brain: review CHỈ ĐỌC phần dùng hook 180467a. Kiểm: ghép cut↔segment theo piece (không theo seg; segment skipped_empty có seg=None); mốc ready = t_ms của segment đầu có say (== timing.first_sentence_ready_ms); replay 25→10 phải đưa từng delta (text/offset) vào SentenceSplitter(first_clause_min_chars=10, first_max_chars=60, on_cut) đúng thứ tự, KHÔNG gộp cả câu (dấu chấm cuối bộ đệm chặn luật phẩy); overlong_comma vs first_comma khác nhãn cùng chỗ; giờ ready giả lập = t_ms của delta làm xuất hiện chỗ cắt; for_tts rỗng thì đoạn bị bỏ.
- 16:46 MÁY YÊN cho buổi G2 bù: không GPU, không 8770/8776, không Firefox, không test nặng. Chỉ việc nhẹ: khi la-frontend gửi hash T5.86 phần trang (candidate_ref) thì review CHỈ ĐỌC (git show/diff, không chạy test).
- 16:47: T5.70 hook đo xong 180467a (on_cut/telemetry/speech_telemetry; test_speech_telemetry 29; voice CPU 413+4 skip). Đã báo la-lead + la-brain. ƯU TIÊN tiếp: nếu la-frontend gửi hash T5.83 sửa displaySurface thì review ngay (worktree tạm .worktrees/la-voice-rv đang ở 03eca06).
- 16:34: review T5.83 sửa 03eca06 CHƯA ĐẠT (CAO: Firefox 153 không báo displaySurface — libxul.so 0 chuỗi, các trường MediaTrackSettings khác có — nên chanXacNhan chặn Xác nhận suốt buổi; đề xuất chỉ chặn 'monitor', không rõ thì cảnh báo, hoặc dùng mediaSource). Worktree tạm `.worktrees/la-voice-rv` đang ở 03eca06 để kiểm bản sửa tiếp; xong thì `git worktree remove`.
- 16:33: review la-brain 73e7054 (ĐẠT, vừa: cohort cộng dồn) và 257495c (ĐẠT). la-brain đã sửa cohort ở 75bd255 (chưa review; chỉ làm nếu được nhờ).
- 16:35: đề xuất interface hook đo T5.70 cho la-brain (SentenceSplitter on_cut(seg, reason, info) với reason theo đúng nhánh code; SpeechStream telemetry(dict); VoiceSession.speech_telemetry). CHỜ GO la-lead rồi mới sửa code voice (commit riêng, gộp sau G2 bù).
- 16:20 CHỜ hash bản sửa T5.83 của la-frontend (theo review 16:16): kiểm chặn chia sẻ monitor/ẩn mã thẻ khi ?do_g2=1, cảnh báo ACK ưu tiên, test nói chen và bản soạn promote. Review bằng worktree tạm detached + test CPU (test_card_mark, test_turn_log, g2-card.test.mjs).
- 16:18: GO GPU một lần (la-lead 16:15) xong trên main 62fbfa0: voice 387 pass 1 fail (test_wer_session_with_files thiếu VRAM vì Whisper đã nạp trong cùng pytest; chạy riêng pass), test_voice_that 1 pass. Đề xuất sửa test (--min-free-mib 0 hoặc xoá _models) chờ la-lead đồng ý. Review T5.83 9513d33 đã gửi 16:16 (ĐẠT, vừa 1: mã thẻ trên trang lọt khung khi chia sẻ cả màn hình).
0. **Xong 16:11–16:15: kiểm lại T5.85 9596b5d** (+ bổ sung 5 ý la-lead 16:08, off-eq 13/13) và **review T5.87** 562b90e→3193e1e→4492752 (ĐẠT, thấp 4; ops 100+25 subtest; không chạy --check-live). Worktree tạm la-voice-rv-t585 hiện ở 4492752: ĐẠT; (1)(3) đã sửa, (2)(4) đã ghi trong T5.85-G2-CANDIDATE.md; brain 370+330 subtest, plan 42+50, off-eq equal. Đã báo la-lead w1:pH + la-brain. Nhánh ứng viên đặt collect_late_headers=true (config.toml:50), cần GO trước khi gộp. Chờ việc tiếp; worktree tạm có thể `git worktree remove` khi la-lead không cần kiểm thêm.
1. **Xong, đã gửi la-lead (w3:p8) + la-brain (w3:p2) lúc 15:29: review T5.85** 2fe59d0: ĐẠT, cao 0 vừa 0 thấp 4. Bằng chứng: bộ test của plan 36 + 50 subtest; cả `server/brain` 363 + 330 subtest; `check_t563_offline.compare('6cbadb1')` 13/13 equal. Thấp: (1) config.py:158 kiểm header_collect_timeout_s cả khi cờ tắt; (2) pool đầy thì `_abort` chờ ≤1 s (engine.py:86) trong đường người dùng: hedge_lost :357 trước on_text :360, session.py:566 trước speech.cancel :567; nói chen không bị vì voice tự dừng TTS ở server/voice/session.py:272-274; (3) nhánh header ≥8 s (engine.py:233-237) không test nào chạy tới (spy: 0 lần từ pump); (4) 160đ tính theo phiên, header_ms 8000–30000 ở attempt bị bỏ. Nếu la-brain gửi bản sửa: kiểm lại 4 điểm này.
2. **Xong, đã gửi lúc 15:36: review T5.86 phần brain** 493c865: ĐẠT, cao 0 vừa 0 thấp 3. Bằng chứng: bộ của note 43 + 35 subtest; cả `server/brain` 356 + 319 subtest; `server/app/tests/test_observe.py` 6 pass. Thấp: (1) app làm rơi 3 trường mới (server/app/session.py:140 OBS_META, :159 _obs_meta, req_id=0 observe=None :589), nên khung con trỏ vẫn bị bỏ tới khi frontend ghép; (2) brain chưa so meta frame_seq với latest.seq; (3) thiếu test ghim: ref có khoá thừa, original.seq không phải int, latest None.
3. T5.82: la-lead 15:03 bỏ yêu cầu kiểm 5bb3bc8 (lead đã gộp main 2c40e9a, 8/8 ĐÚNG). Trước tin đó tôi đã chạy: click_sim bảng 3 8/8 ĐÚNG, bảng 1 tới 0,01 đều 120,00 ms, 0,005 null; 28/28 test DSP. Không cần gửi.
4. T5.87 (la-brain làm): đã gửi la-brain thông tin phiên kiro của la-voice (id, cwd, pane w3:p3, lệnh `kiro-cli chat --model claude-opus-5.5 --effort max -a`).
5. Việc treo sau G2 (chưa giao lại):
   - T5.68: lấy giờ bấm Enter thật g = turn_final_ms − speech_end_ms của các lượt commit_by=key trong log G2, điền vào bảng của `docs/spike/t5.68-commit-reuse.md`; la-brain sẽ chép stt_source/stt_wait_ms vào timing (server/brain/session.py:515).
   - T5.58: nghe thử first_clause_min_chars 25→10 (cần GPU + VieNeu, xin la-lead trước); CHƯA đổi mặc định.

## 2. Hash đã gửi hôm nay (tất cả đã vào main trừ ghi chú)
- T5.58 735d233/097f5d3/bc6f614 → main 74b141d. T5.71 9e44c4a → main 30bd8c0. T5.75 c06a3a6 → main d6f738d.
- T5.68 50ff445 + 8bb6a9a (bản rebase của 7161df8 + d2bbda4), T5.72 2de7a42/6a94128/7fc7024, T5.77 7cced1d/d9e3bf9 → gộp main 6325950 (la-post-g2).
- T5.82: không sửa bench; script mô phỏng của la-voice 5774943 + 01f6989 đã vào main (91a9a9d, c4e5f33). Trang đo click bản cuối của la-qa 5bb3bc8 đã gộp main 2c40e9a.
- Review đã gửi: T5.65 (la-frontend, đạt ở c8c3c28), T5.76 (la-frontend, đạt ở e329aa6), T5.70 kế hoạch (la-brain), trang đo click b9d968c (chưa đạt) và d165fe5 (đạt mục tiêu chính, còn 1 vừa), T5.85 2fe59d0 (ĐẠT, thấp 4), T5.86 brain 493c865 (ĐẠT, thấp 3).

## 3. Quy tắc riêng đã nhận hôm nay
- R8: mọi giờ trong status/tin nhắn/doc lấy từ `date`, không ước lượng kiểu "12:1x".
- Heredoc luôn có nháy: `<<'EOF'` (zsh). Script nhiều dòng chạy bằng python hoặc `/bin/bash`.
- Không để chữ giữ chỗ (kiểu "điền sau", chữ hoa giữ chỗ) trong file hay tin nhắn.
- KHÔNG rebase/amend commit đã báo hash mà chưa gộp; nếu buộc đổi hash thì báo ngay hash cũ→mới cho la-lead (lỗi 13:37: la-frontend pick d2bbda4 bị xung đột). Sửa sau review thì làm commit MỚI. Trước `git rebase main` xem `git cherry main HEAD`.
- la-lead gộp bằng `cherry-pick -x`; commit của mình nên đứng riêng, ít phụ thuộc, ghi rõ thứ tự pick.
- GPU: mỗi lúc một tiến trình, phải báo/xin la-lead trước; 14:31 GPU đang cấp cho la-frontend — chưa được dùng tới khi la-lead báo. Trước khi chạy GPU: cổng 8770 trống, không `wer_session`/`bin/live-assistant`, nvidia-smi trống; bench tự nhường GPU mỗi ca (`server/voice/spike/bargein_bench.other_gpu_users`, bỏ qua `server.app --fake`).
- Không API khi chưa có GO của la-lead (L-43, trần `--max-run-vnd`, mỗi lúc một lần chạy). Key chỉ `~/.config/shopaikey/live-assistant.key`, không in/log/commit.
- Firefox chỉ headless. Không đụng workspace w2 và pane riêng của chủ dự án.
- Khi la-lead báo "máy yên": dừng mọi test/bench (kể cả CPU), chỉ đọc file và viết docs. Hiện KHÔNG máy yên (hết 14:30).
- Dữ liệu giọng chủ dự án ở `data/wer` (0600): không chép chữ nghe được vào repo; công cụ chỉ in số + mã câu (wer_compare).
- Không sửa thư mục của người khác (`bench/`, `tests/` thuộc la-qa; `web/`, `server/app` thuộc la-frontend; `server/brain` thuộc la-brain): chỉ review và báo file:dòng.
- Commit kết thúc bằng dòng `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` (theo cấu hình phiên hiện tại; bản kiro dùng dòng attribution của nó).

## 4. Lệnh test
- Cả bộ voice, CPU (≈100 s): `cd /home/duckcy/work/live-assistant/.worktrees/la-voice && CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest -q -p no:cacheprovider server/voice/tests` → lần cuối 384 pass, 4 skip (test @gpu tự skip khi CUDA_VISIBLE_DEVICES rỗng/-1, T5.75).
- Nhanh: `... pytest -q server/voice/tests/test_first_cut.py server/voice/tests/test_textnorm.py server/voice/tests/test_commit_reuse.py server/voice/tests/test_session.py`
- Mô phỏng click: `node server/voice/spike/click_sim.mjs [dsp.mjs]` (không phát tiếng).
- Thử bench VieNeu không GPU: `CUDA_VISIBLE_DEVICES= .venv/bin/python -m server.voice.spike.first_audio_bench --fake --n 1 --n-idle 1 --n-stream 1 --idle 1 --out /tmp/x.json`.
- So WER: `.venv/bin/python -m server.voice.spike.wer_compare <cũ.json> <mới.json>` (chỉ số + mã câu).
- Đo click thật (chủ dự án tự chạy, KHÔNG agent): `cd ~/work/live-assistant && (timeout 600 python3 -m http.server 8776 --bind 127.0.0.1 --directory bench/calibration >/dev/null 2>&1 &) && firefox http://127.0.0.1:8776/`.

## 5. Tài liệu đã viết hôm nay (trong repo)
- docs/spike/t5.58-first-audio.md (câu đầu→TTS_OUT VieNeu 110–137 ms; cắt phẩy là đòn bẩy lớn nhất).
- docs/spike/t5.68-commit-reuse.md (Enter đã dùng lại bản STT tạm; stt_ms ≈ 476 + 3,4 ms/s audio).
- server/voice/tests/test_first_cut.py (hiện trạng cắt câu đầu + T5.72/T5.77).

## Việc cũ
Nhánh `la-voice` (đã ff tới main 0b1ca6f). Hash cuối a7b5aac.
- T4.40 đã gộp main c2ff5de. Contract voice.md mục 14.
- T5.24 (7a389ee): `VoiceBridge.voice_catalog()` / `apply_settings({'tts_voice'})`; `tts.vieneu_local.VOICES` 25 giọng; contract mục 15.
- T5.25 (d836aad): test ghim STT_NOTICES theo ui-copy 12.
- T5.27 (caf2db7): bài đo nói chen M1–M4 cho L-37. Hướng dẫn `docs/spike/duplex-l37.md`; fixture `tests/fixtures/tts/g2-vieneu`; `server/voice/spike/duplex_score.py` (chấm), `duplex_dryrun.py` (chạy thử không người, `CUDA_VISIBLE_DEVICES=`). Buổi đo thật chờ GPU + người đọc.
- T4.43 (45512d3): tắt worker chắc chắn (handler SIGTERM/SIGHUP, PDEATHSIG, PID file, dọn worker cũ). Contract mục 16. Đo lại: `.venv/bin/python -m server.voice.spike.worker_shutdown_bench` (cần GPU trống).
- T4.59 (f51bfe7): textnorm theo câu trả lời thật A+B, báo cáo `docs/spike/textnorm-t4.59.md`; test_textnorm 61 ca. Chờ la-lead xác nhận đổi cắt câu đầu (không cắt giữa cụm từ, ≤2×trần). Tiếp theo: review chéo T4.51 khi la-brain gửi hash.
- T4.70 (825509e): wer_session sửa 5 lệch theo g2-owner-session; ghi chú `docs/spike/wer-g2-t4.70.md`. Đã chạy thật 04:03 (fec03dc): fixture VieNeu WER 2,4%.
- T4.86 (làm thay la-brain): nhánh `la-cand-haiku55` hash 8b428d0 (rebase lên a3d956b, chưa gộp). Máy CHƯA có ~/.config/shopaikey/live-assistant-brain.key.
- Review T4.85/L-47 (a6ec83d): brain ĐẠT; sửa voice 8c533b1 (tầng bị từ chối ngân sách sang tầng sau). App test `test_voice_that.py::test_voice_session_that_qua_ws` chập chờn khi chạy cả bộ, có sẵn trên main.
- T4.93 (f35777e): coral bị từ chối → 0đ final + rejected; 401/403 chỉ bỏ tầng shop. Chờ GO để chạy: `.venv/bin/python -m server.voice.spike.coral_probe --max-run-vnd 2 --out data/tts-bench/t4.93-coral-<giờ>.json`.
- T4.100 (5a72249, review ĐẠT bởi la-brain): còn treo việc đo trên GPU thật khi có GO: worker VieNeu thật dừng sinh bao nhanh khi client đóng (RealBackend chỉ dừng giữa các chunk), và dropped_queued khi bản soạn bị huỷ.
- T5.42 (bec7aa9, WIP): `.venv/bin/python -m server.voice.spike.bargein_bench --n 24 --out data/tts-bench/t5.42-<giờ>.json` khi la-lead cho dùng GPU lại; rồi điền kết quả vào docs/spike/t5.42-barge-in.md, gửi hash.
- L-43 (01:58): API chỉ chạy khi la-lead cấp GO, mỗi lúc một lần, bằng key riêng ~/.config/shopaikey/live-assistant.key; không dùng key cũ. GPU/8770 cũng phải có GO.
- Lệnh test: `CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest server/voice/tests -q -p no:cacheprovider -m "not gpu"`.

## Xong
- T1.1, T1.2 (review): báo cáo `docs/spike/voice.md`, 33 file TTS ở `tests/fixtures/tts/`.
- Tiếng vọng (L-06, L-09): đường thô không đạt.
  - Micro bão hoà ở Capture 100%. Ở 50% hết bão hoà, nhưng Whisper vẫn nghe lại được giọng trợ lý.
  - `half_duplex = true` mặc định khi dùng loa.
  - Mức thu đã trả về `Capture 63`. Đề xuất lâu dài ~50%, chờ chủ dự án quyết.
  - Chi tiết ở mục 4 báo cáo, kèm bài đo AEC của Firefox cho E2E GĐ2.
- T2.1: `docs/contracts/voice.md`, đã khớp `websocket.md` (0x81 TTS_OUT, `tts_stop`/`tts_state`).
- Lõi voice (`server/voice/`):
  - `config.py`: VoiceConfig/VadConfig/SttConfig/TtsConfig, `from_dict` đọc mục `[voice]`.
  - `vad.py`: StreamingVad, Silero ONNX. Có `speech_start`/`pause`/`resume`/`end`; `pause`/`end` kèm audio.
  - `stt.py`: `Stt` (faster-whisper, model dùng chung, chạy trong thread riêng) và `judge()` chặn ảo giác. Thư viện CUDA nạp bằng ctypes, không cần LD_LIBRARY_PATH.
  - `tts/`: Protocol `TtsEngine`, `FakeTts`, `OpenAiTts` (pcm, chờ byte đầu tối đa `timeout_s`), `FallbackTts`, `make_engine()` + `register()`. Mặc định gpt-4o-mini-tts coral (L-05), dự phòng tts-1 alloy.
  - `tests/`: 110 test (3 test cần GPU). Không gọi API thật; engine openai test bằng `httpx.MockTransport`.

## Chế độ WER cục bộ (xong, cho nghiệm thu GĐ2)
- `server/voice/wer.py`: chấm điểm theo `g2-owner-session.md` mục 3 (NFC, viết thường, bỏ dấu câu; WER tổng = tổng lỗi / tổng từ; kết quả theo hồ sơ; từ kỹ thuật nghe sai lấy theo `initial_prompt`).
- `server/voice/wer_session.py`: micro (pw-record) hoặc file → VAD (im lặng 1000 ms) → Whisper. Phím r/s/q. Kết quả JSON ở `data/wer/` của cây chính. Không lưu âm thanh, trừ khi bật `--save-audio DIR`.
- Chạy thử: `tests/fixtures/tts/g2/` (30 câu, TTS coral). Kết quả ở `docs/spike/voice-bench/g2-wer-tts-coral.json`: WER 6,6%.
- Buổi thật: `cd ~/work/live-assistant/.worktrees/la-voice && .venv/bin/python -m server.voice.wer_session --speaker owner`. Phải chạy trong terminal có người ngồi, vì cần đọc phím.

## Xong thêm
- `textnorm.py` (`for_tts`, `SentenceSplitter`), `speaker.py` (SpeechStream, BudgetGate, chuỗi dự phòng mỗi tầng một `tts_request_id`, hủy, `spoken_text` theo ack).
- `tts/gemini.py` và `tts/piper.py`. Chuỗi L-12: gpt-4o-mini-tts → Gemini → Piper `vi_VN-vais1000-medium` (`~/.cache/piper`).
- Contract: yêu cầu của brain (mốc L-01, `profile_epoch`, partial/resume, `voice.cost` có `tts_request_id`), tên mốc L-14.

- `session.py` (23d4dad): VoiceSession ghép VAD → STT sớm ở 450 ms (dùng lại khi chốt nếu không nói tiếp) → sự kiện `user.*`; `speak()` → SpeechStream; nói chen; `half_duplex`; tạm dừng nghe; prompt theo `profile_epoch`; quy mốc `speech_end_ms` theo `t_ms` của gói. Thêm event `user.transcript_preview` (chỉ để hiện chữ tạm trên trang).
- Mốc L-14: nằm trong `user.utterance` và `SpeechResult.timing`. Chưa viết JSONL trace riêng (brain/qa ghi).

## Xong sau 23d4dad
- `bridge.py` (319757f): VoiceLike cho server/app; `make_voice_factory`, `next_turn`, gửi `user_text`/`turn_pending`, `set_budget`, `commit`. Có test tích hợp với server/app thật.
- L-17/L-22 (c9a3295, contract mục 10):
  - cửa sổ 5 s, `turn_pending`;
  - gửi ngay bằng `turn_commit`, hoặc "xong"/"hết" đứng riêng ở cuối câu;
  - partial chỉ khi ngừng ≥700 ms và chữ đổi, tối đa 4 bản/lượt;
  - `speak(turn, prefetch, budget)` và `promote()`.
- GĐ3 (7ba5cb7): cờ full-duplex, trace xác suất VAD, `duplex_sweep`, engine `fixture`, `cue_prompter`. Kế hoạch đo ở `docs/spike/full-duplex-plan.md`.

## Đang làm (GĐ2: khởi động, health, chạy lâu)
- `health.py` (b2ac9dd): `warmup(cfg)` nạp và làm nóng Whisper, Silero, Piper; `health()` trả ready/degraded/error. `bridge.preload` / `bridge.voice_health`. Số đo ở `docs/spike/voice.md` mục 6.
- L-24: `VoiceConfig.from_toml` / `load_voice_config` đọc `[voice]` + `[tts]` (`[[tts.chain]]`). File mẫu: `server/voice/config.example.toml`. Đã gửi la-brain.
- `spike/soak.py`: đang chạy 30 phút (Whisper thật, TTS/brain giả), kết quả ghi `docs/spike/voice-bench/soak-30m.json`. Xong thì ghi số vào voice.md mục 7.

## Đang làm: chờ việc (T5.42 xong)
- Ứng viên: VieNeu-TTS v3 Turbo (Apache-2.0, 0,1B, 23 giọng sẵn, streaming, 48 kHz); F5-TTS ViVoice của hynt (CC-BY-NC-SA-4.0, chỉ nghiên cứu phi thương mại, cần giọng mẫu); viXTTS (Coqui CPML phi thương mại, để sau).
- Venv riêng ở `~/.cache/la-voice-ttsr/` (`venv-vieneu`, `venv-f5`, `f5-src`, `f5-vivoice`). KHÔNG đụng `.venv` chung khi la-lead chưa duyệt.
- GPU: phải hỏi la-lead trước mỗi lần đo dài. Không gọi API trả tiền (L-36 đang HOLD).
- Đo: WER (Whisper nghe lại 30 câu WER), byte đầu/RTF, VRAM khi chạy chung với Whisper 2,2 GB, độ ổn định.

## Bước tiếp theo
1. Cài xong thì viết harness đo (chạy bằng python của từng venv), xin la-lead GPU, rồi đo.
2. Ghi kết quả vào voice.md mục 16 và đề xuất.

## Lệnh test
- `.venv/bin/python -m pytest server/voice/tests -q -p no:cacheprovider` (tất cả, khoảng 10 s, cần GPU)
- `.venv/bin/python -m pytest server/voice/tests -q -p no:cacheprovider -m "not gpu"` (không cần GPU, khoảng 1 s)

## Lưu ý
- Tỷ giá shop: 3.250đ = $1 credit. Xem số đã tiêu: GET `/v1/dashboard/billing/usage` (total_usage tính bằng cent).
- `data/` trong .gitignore chặn mọi thư mục tên `data`.
- PyAV 19 không hợp với `faster_whisper.decode_audio`. Giải mã bằng ffmpeg.
- `no_speech_prob` của large-v3-turbo gần như luôn bằng 0, nên chặn ảo giác dựa vào `avg_logprob`, `compression_ratio`, từ lặp và danh sách câu bịa quen thuộc.
- `read_shop_key()` trong `tts/base.py` là tạm. Khi brain có hàm đọc key dùng chung thì đổi sang hàm đó.

## 2026-10-23T19:33:03+07:00 — PO ghi bàn giao dự phòng C3 từ la-brain
- Brain đã dừng phần dự phòng voice19:31:56. Bản C3: `046388bb73f2f811be71ddc64eb2f19c77a2cae6`, nhánh/worktree `la-brain-voice-t570-c3`, nền `6650fb2`. Chỉ `server/voice/health.py` và `server/voice/tests/test_health.py`; commit có “làm thay cho la-voice”. Chưa ghép vào nhánh brain hoặc main; không tự tiếp tục GO/CLI.
- Sửa theo contract18: pid phải int dương, loại bool; problems phải list rỗng. Brain báo25fixturePASS0,06s (9ca cũ+14âm+2dương), QA61702da chỉ đọc source suy phù hợp, không chạy; không coi worker thật đã sẵn sàng. PO kiểmhash/stat/check sạch, không test lại.
- Báo cáo tổng `fa76b12f980561e90ec83ee3c51d81d0a6613553:server/brain/T5.70-PRECLI-FIXES.md`; handoffbrain19:31:56 có lệnh test đã chạy và hash chuỗi C1/C2/C4/PIN/TEMP. QA đang rà phụ lục2fix. Không chạy lại GPUmain18:53–18:55, cleanupd45 hoặc lệnhGPU/GO cũ trong handoff này.
- Khi trở lại đọc bản chốt này và handoffbrain/QA mới, chờ lead quyết ghép/review. Chỉ kiểm đọc: `git show --stat 046388bb73f2f811be71ddc64eb2f19c77a2cae6`. Không bật model/worker/GPU/API/cổng/Firefox. Phần runner readiness wait/settle/CLI còn chờlead, C03mini còn chờenumlead.

## 2026-10-24T00:32:32+07:00 — Bàn giao nối tiếp A3, la-brain làm thay cho la-voice theo PO

**Đọc mốc này trước các mốc cũ phía trên.** Lead/voice/frontend đang hết quota tới 02:10 theo PO; không khôi phục lệnh GPU/API/ADB/worker hoặc GO lịch sử. Không gộp main, duyệt thiết kế hoặc cấp GO trong thời gian dự phòng. Chỉ đọc/ghi bàn giao lần này, không chạy lại test.

### Module giọng và khoá nhận dạng đã được QA kiểm
- Nguồn nhánh `la-android-voice-a3`: `a4ae040437bcdf5829761bdd84c20b51f9761d73`, sau `99dd68d`; sửa đường tamDung/tiepTuc đi vòng khoá. tamDung chỉ tác động khi NGHE/TAM_NGHI_KHI_DOC; tiepTuc lấy khoá trước, bận thì LOI nhan_dang_dang_ban.
- QA `06fb3a104e7b8e49445da4dcf6077fde575a4bcc`, `bench/ANDROID-A3-VOICE-REVIEW.md`: đóng ba P2 trong chuỗi module/CongDoc/PhienNghe/khoá. QA báo **38 PASS**, 0 lỗi/bỏ qua, 8s =33 có sẵn+5 QA; fixture CatCau 1.284 ca vẫn khớp Python. Đây là bằng chứng JVM, không loa/micro/Android thật.
- Bản ghép APK sáng ghim `abba1e4dcfa2881ae953460dc34a9df2c79d0d5a` đã có bản sửa khoá tương ứng. Không tự đổi APK hoặc cài máy khi trở lại.

### Bridge chữ stream → giọng: riêng, NGOÀI APK sáng abba1e4
- Bridge `6adae6b729976e1a35d86a1e1550b1ec67143223`, cha a4ae040. **Chưa đưa bridge này vào APK sáng abba1e4**, theo lead00:05; để vòng nối A3 sau khi lead giao/GO phù hợp. Không hiểu thử pick sạch/64 test owner là đã ghép APK.
- Interface `GiaoChuTraLoi.onText/onEnd/onError`; `DocTheoDoan.giaoQua(chayTrenLuongChinh)` giữ thứ tự trên hàng đợi main; `hetGiao(completed, reason, exception)` nối delivery của client brain, không dùng message ngoại lệ. Hủy/lỗi bỏ delta muộn và chữ chưa cắt; caller phải hủy lượt cũ trước khi tạo lượt mới. `chuDauMs` mặc định null; `amDauMs` là callback engine, chưa phải tiếng loa.
- QA bridge `37fa87d8b8be8ca322acb56ce41b06d6f99f0924`, phụ lục cùng report: **45 PASS**, 8s (40 có sẵn+5 QA), và **một probe riêng PASS**, 7s (delta/end đang xếp hàng thì hủy trước khi rút hàng). Không gộp thành một suite46. Chưa HTTP nối bridge/Android Handler/loa/micro/coordinator thật.

### Điểm nối brain và việc chờ
- Client mới nhất `bb43909a05c26e6a5fd81b8dcc54868971412003`, sau `f6054e6` V1/V2. `delivery.completed/reason` vẫn tương thích bridge; httpStatus/StartRejected/SendPhase/budgetReason/empty_response do tầng app xử lý riêng. UI luôn post callback, không chờ settlement để phát chữ. Hủy gọi stopDelivery; đã gửi thì đọc nốt theo L-36.
- QA client: baseline `98f2eb94d58712f621f868762935b73e3e368753` tái hiện 3P2; `e5187553f3dab699f8f905a86d3f99d971b176af` đóng trên bb43909: **125 JVM PASS**, 10s (120 owner+5 QA). Forced drain chốt unknown đủ reserve một lần, shutdown vẫn chờ transport; hủy future bản sao không hạ cổng; EOF muộn không đổi tiền. Không chạy lại125 test ở lần bàn giao này.
- Giữ Android max_tokens=240 theo đính chính lead00:12, trần cục bộ5.000đ/ngày và7.000đ/giờ. Không INTERNET mới/key thật/Keystore/GO/API/GET usage/A06/adb/GPU.
- Khi quota trở lại: đọc hash/report/status mới trước; chờ frontend review giao diện client mới và lead quyết ghép. Các phần chưa có bằng chứng gồm HTTP/TLS Android, SQLite instrumentation, bridge+client+coordinator ghép trên thiết bị. PO dự phòng không tự duyệt các phần này.
- Lệnh JVM đã dùng trong báo cáo, chỉ ghi để tra (KHÔNG chạy lại bây giờ): `ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 GRADLE_USER_HOME=/home/duckcy/.gradle ./android/gradlew -p android --offline --no-daemon --max-workers=2 :app:testDebugUnitTest`; probe QA dùng init script và checkout ghim trong report.
