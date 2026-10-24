# Bàn giao la-voice

Cập nhật: 2026-10-25T00:16:26+07:00 — lead00:16 đãgộpdocsccf20b9+72cf3a2; CHỜhashbrain sửa settleT5.40 đểreviewchéocùngQA.

## QA Q6/W19 compat — 2026-10-25T00:19:35+07:00

QA báo **ĐẠT source/CPU** c64256173b16cbdb2eaa41112202089696785a8e, review **0a4b5cf56a28a4ab45470bb80612fc92a8324e6c**, `bench/Q6-W19-COMPAT-REVIEW.md`:39PASS0,71s/audit[] gồm13QA vi sai với_Phien cha cf3e793 (defaultcode khácchung, hello missing/invalid, audio/controltrướchello, switch/fallback/contextspeech) và26scoped cóW19ownerNone. QA khôngSTTthật/listener/GPU/API, đãgửilead, khôngblockermới. KhôngsuyownerQ6/GO; cờvẫnTẮT. Voice không chạy lại; việc tiếp vẫn CHỜ hashbrain sửa settleT5.40 theo lead00:16.

## Việc tiếp theo — 2026-10-25T00:16:26+07:00

Lead00:16 xác nhận đã gộp kịch bản sáng ccf20b9+72cf3a2. Giao voice review chéo bản sửa settle T5.40 khi brain gửi hash, song song QA: (1) logic quỹ theo max_seen khi usage giảm; (2) đối soát final; (3) giảm dưới baseline phải chặn. **CHỜ HASH**, chưa review/test/probe hoặc gọi API cho việc này. Khi có hash đọc đúng source/diff và test CPU phù hợp, báo lead bằng chứng; không tự thay production brain/merge hoặc mở GO trả tiền.

## Điều phối hiện hành 2026-10-25T00:14:15+07:00

Lead00:13 xác nhận T5.40 đã xong, main MỞ BĂNG, hết HOLD key; các mốc HOLD bên dưới chỉ là lịch sử. QA đã được giao review c6425617. Voice chờ verdict QA/route lead, giữ candidate sạch, không tự gộp/push hoặc gọi API; lần trả tiền tiếp theo vẫn cần GO/trần riêng. Q6 vẫn TẮT/chưa có owner đồng ý. Không chạy lại test khi mã chưa đổi.

## Checkpoint 2026-10-25T00:12:46+07:00: ghép Q6/W19 và docs sáng

- Lead00:07 giao sửa Q6 ghép làm đỏ testW19 _Phien(None,None); nhánh/worktree **la-voice-q6-w19-compat** từcf3e793d9e1d601cb650a0c51580766c896ecbd9, HEAD **bdadba646444f0bd2dede5e0ef6f31282feacab3**. Sourcefix **c64256173b16cbdb2eaa41112202089696785a8e** thay1dòng profile=None (gánlườiởdoi_ho_so sauhello,trướcaudio); khôngsửatestW19/guard/wire. bdadba64 chỉdocsghirõVADONNXCPU, khôngamendhashđãtạo. Report `server/voice/reviews/Q6-W19-OWNER-COMPAT.md`.
- Tái hiện chính testW19 trước sửa FAIL1/0,26s AttributeError owner.default_profile. Sau sửa chạy `CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider -m 'not gpu' server/brain/reviews server/voice/tests`: **642passed,4deselected,127,93s**. Cả2suite trên nềncf3e793d, fixtureW19giữ nguyên; khôngGPU/Whisperthật/TTSthật/key/API/âmowner/A06. CóVADONNXCPU/fixture trongsuite. Đãbáolead sourcehash, chờgộpsaurun.
- Frontend00:09 reviewdocsccf20b9có2điểm: ghimđúngfilelượt, vệsinhA06khôngphụthuộcQ6. Đãsửa **72cf3a2393d8e9e42ee87f598735c5cb6c2c9dc3** trênla-voice-cap-sang sauccf20b92, vẫn20dòng. Ghi tênfiletừlogQuacápđúnglượt; trướckeokiểmfilemớinhấttrênmáykhớp(vìkeotựchấm), saukéocònphảiđốichiếutênlocaltrướcdùngbảnchấm/báo. Owner tắtUSBdebugging/bậtAutoBlockerởbướckếtthúcchung, cảQ6tắt. Đãgửifrontendkiểm+lead; khôngbuild/ADB/testmáy/API/GPU.
- **HOLD hiện hành:** lead00:07 mainđóngbănge456011 choT5.40; lead00:11 xácnhậnrunbắtđầu00:10:54, cấmmọidùngkey/ShopAIKey/API tới khi leadbáoxong. Không tựnới theo00:30/ngàymới/GOcũ. Voice khônggộp/push/khởiđộngruntime, cờQ6vẫnTẮT/chưaownerđồngý. KhôngcònprocesscủalượtCPU.
- Bước tiếp: leadpickc6425617 (source+report) rồibdadba64(docsscope) sauHOLD; docs72cf3a23 thayccf20b92 ởnhánhsáng. Nhậnreviewnếu có, khôngtestlạikhimãkhôngđổi. GiữcheckpointQ6cf3reviewĐẠT23868e30 vàP2loadeb524815ĐẠT3b3727e3ởbêndưới làm lịch sử.

## Checkpoint Codex 2026-10-24T23:12:13+07:00

- **Xong phạm vi đêm mục3–4; không còn run GPU/API/worker/cổng đang giữ.** Hai worktree candidate sạch, không gộp main/push. Nhánh la-voice gốc6948d3eb giữ nguyên.
- W19: `/home/duckcy/work/live-assistant/.worktrees/la-voice-cap-lydo`, nền a4a32632, HEAD **542323a55fcf3a55ce08f1cdce9f22891affa4db**. Chuỗi pick: **74de9c65** chẩn đoán /stt không chữ → **c46da053** harness/plan → **ac15ca76** reviewfrontend → **4e412133** report+JSON GPU → **542323a5** phân tầng source/profile, đếm240scored+1warmup. Brainreview source/CPU **add461f9e8f8a70455d6bb989c2ef8d9b1d67610** ĐẠT22PASS,4.000tổ hợp judge tương đương; hai thấp đã KHÉP bởi review bổ sung **2f0926a552a634187eb9f394af35c19f94f9e629**: đối chiếu24ô source/profile×arm và SHA artifact gốc khớp;240scored+1warmup=241calls. Không chạy lại test/GPU/model. Reviewer không chạy GPU.
- Test voice trên bản chẩn đoán:556PASS/4deselected129,62s; harness4PASS0,12s, sau bổ sung counters/phân tầng4PASS0,10s. Không cộng số suite giao nhau. Log luật giữ ngưỡng/thứ tự cũ, wire vẫn3khóa. W19owner lịch sử chưa biết nguyên nhân; không có audio/chỉ số để suy ngược.
- Mục3 GPU GO22:59 đến23:45 **đã hoàn tất và trả**:240scored+1warmup trên60fixture TTS; current35/758=4,617%, current_hotwords34/758=4,485%, short40/758=5,277%, short_hotwords38/758=5,013%; rejected0, mỗi6từ kỹ thuật0/2sai. Lead23:03 chốt giữ prompt/cờ hiện tại. Report `server/voice/spike/stt-w19-results/REPORT.md`, JSON gốc SHA753435fba067fdc2b3dde7014399f1dd3f8ce6706ff6297ebf5b348dd9d30506; JSON dẫn xuất phân tầng giữ pin gốc. Không suy thành đạt giọngowner/A4.
- Reviewfrontend **6f08bc8c1c17c07115b878c4fd8a8cecb21458ae ĐẠT** (source/CPU/JVM): tự chạy14Python+7JVM BaiDocCap, APK SHA3444605ad424090ca51fa5c416b4e9c9072057b90a6f4b7b28801606e5c97939 khớp, reportac15ca76. Lý do allowlist/unknown, filecũnull/khong_ghi_nhan, rejected vẫn chấm hết từ rỗng. Đã gửi frontend+lead. Không A06, không review lại997188a.
- Mục4: `/home/duckcy/work/live-assistant/.worktrees/la-voice-tai-lai`, HEAD **2f76c687b9cc73143f952fb338d50c4a6691802e**, nền a4a32632. **26c82ea0** lấy nguyên harness1fd711a1 (gồm8c6e3e8), stt/config khớp4b0cd083; CPU12PASS11,10s. GOlead23:03 đến23:50 **đã hoàn tất và trả**: arm tắt23:03:45–23:06:51; bật23:07:02–23:10:08, baseline+hai phiên lệch1s×3, hint0/4câu/không lấy mẫuGPU liên tục. Mỗi arm baseline12/12+hai phiên24/24; tổng72/72, timeout0/voice_error0. PC Enter p50/p90: baseline tắt32/104ms,bật14/107ms; lệch1s tắt20/84ms,bật28/90ms. ĐT tắt0/14,bật0/12ms. Không tái hiện treo cũ, chưa kết luận lợi ích/khỏi treo/cần bật khoá. Report `server/voice/spike/stt-load-results/REPORT.md` + summary.json + hai JSON nguyên byte ở2f76c687; hash trongreport.
- GPU postcheck23:10:12:60MiB/0%, không compute/harness; cả2arm thoát0. Không giữ slot cũ tới deadline, không tự chạy thêm. Không API trả tiền/A06/service/timer/ownerdata.
- **Bước tiếp theo:** chờ la-lead review/gộp; có thể pick review bổ sung2f0926a5 sauadd461f9. Sáng owner thử lại30câu cáp mới theo slotlead với frontend6f08bc8c và diagnostics74de9c65; không tự tái chạy từ handoff. Mọi runGPU/API mới cần GO mới.
- Lệnh test CPU candidate W19: `cd /home/duckcy/work/live-assistant/.worktrees/la-voice-cap-lydo && CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider -m 'not gpu' server/voice/tests`. Candidate tải: cùng python, `server/voice/tests/test_tai_stt_chung.py server/voice/tests/test_stt_khoa_chung.py`. Các run đã PASS, không cần tự lặp khi chưa đổi mã.

## Bàn giao mới 2026-10-24T23:52:42+07:00: P2Q6 và kịch bản sáng

- Lead23:45 ưu tiênP2Q6trướcdocs; đã sửa **cf3e793d9e1d601cb650a0c51580766c896ecbd9** trênla-voice-cap-audio sau906f1139. Reviewbrain **ca93981ffec018dfa0495d9bc17886e18effb596** CHƯAĐẠTbase906 vìcancel lặpdrainthread vàcancelstartupbỏcleanup; khôngpickchae7c48f52nếuđãcó906. Fixcf3 dùngawait_task_settledlặpshieldqua mọi caller-cancel, giữlockđếnthreadsettled, closeresultstartmuộn, closeshielded; start_usb_stt cleanupchunghuỷ/đợi servertask rồi finally recorder.close kểcảconstructor/cancellặp.
- **76targetCPU PASS7,52s**, gồm4regressionEvent/fakeStore/fakeuvicorn(cancel3lầnopen/save,2lầnclose/startup,constructorlỗi); originalbrainstartup probe nguyênhàm callsstart+close/serverpendingfalse. Hai probe threadgốc releaseởfinallySAUawaittask sẽchờdeadlinekhi drainđúng; testsreleasechủđộngsauasserttaskvẫnchờ, opened=closed1,FDkhôngđóngtrướcthread. Khôngsocket/model/GPU/âmowner. Brain đãchốt **ĐẠT source/CPU** bằng **23868e308afb9ac4471eba123bb4d09fd6242db4** (phụlụcsauca93981f): reviewer76targetPASS7,59s +3probe/auditsạch; save/closecancel lặpgiữpendingđếnthreadxong, close_before_thread_finished=false, startopened=closed1, startuprecorderclose/serverpendingfalse. **HaiP2khép**; khôngsuyownerQ6/GO/runtime. Chỉpickreportca93981f+23868e30, khôngcha review đãpickvoice. LưuýfsynckhiQ6bật cộnglatencyvàowire, chưađoI/Othật. Q6cờvẫnTẮT/chưaownerđồngý.
- Mainđóngbănglại**c8f6bf2c28fcb31c7233b4c976053309235e9dc1** theolead23:48 chờT5.40~00:00–00:30; khônggộp. Giữmọicandidate riêng, khôngGPU/API/ADB/A06/runtime.
- Kịchbảnsángtheolead23:44: worktree/nhánh`la-voice-cap-sang`, HEAD **ccf20b923f6937993bd59014061a79b426db2a33**, file`docs/spike/android-stt-usb-sang-20261025.md`, đúng20dòng/18bước. Ghim APKdebugmainmớileadchọnsángđó; snapshotc8f6bf2/app3d886009=6f08bc8cóly_do, appQ6chưamain. NếuownerQ6đồngývẫncầnserver/appreview+gộp,buildupdaterồicờ/ACKarmed; chưađủthì chạyWERkhôngghiâm. Cólệnhbuild/pathAPK+SHA/install, lead/voice/ownersteps, 0đAPI/A2only, xửlýrejected/cleanuptrảslot. ChỉQAtext20dòng/scripts/activity/ly_do, khôngbuild/install/testmáy. Đãgửi hashlead.
- Bước tiếp: Q6reviewđãĐẠT, chờleadquyếtgộpsaufreezevàownerQ6trước bật; docssángđãsẵn, leadghimpinAPK/sốđo khiđếnlượt. Không tựresumerun từcácdeadline/GOcũ. KhôngxinownerQ6thaylead.

## Q6 candidate + sửa harness — 2026-10-24T23:40:24+07:00

- Q6 worktree `/home/duckcy/work/live-assistant/.worktrees/la-voice-cap-audio`, nền `d442e210`, HEAD **906f1139c4cb7d503ac2c0f8f76f8c716a9140c2**. Code chính **de3defa982fa74b6e4599aa022e6502054e30953**, review app **9e724f2fa0a46c07c4dbff5d0883c8de689fdadb**, bổ sung kiểm quyền foldertrướcmỗiIO **906f1139**. Đã gửi brainreview source/CPU; brain ưu tiên cổnggiáT5.40 rồi review, chưa có verdictQ6. Khôngamendpinđãgửi.
- Contract `server/voice/CAP-AUDIO.md`: enabled/owner_q6_approved=false, directorytrống mặcđịnh; onlyhello.record_testbooleantrue + profile.case_idW01..W30 +2cờ+storean toàn; readyoptionalrecord_testACKarmed, khôngsaved. WAVPCM16mono16k/folder700/file600/nofollowsymlink-hardlink/O_EXCL, tốiđa30case/connection120s/case, metadatachỉmã/hash, contextghimspeech_start. HạnN1..7ngàytrongtên khôngkéo dài bởi đổiN/mtime; cleanupstartup/60skhi serverbật,kểcảtắtghi; khôngservice/timerhệthống. KhiPCtắt khôngxoá được, lầnmởsau dọn. Replaymặcđịnhinventorykhôngmodel; analyzecầnQ6+slotlead,pinprompt/settings,WAVtoànVADkhôngbyte-identicalSTTsớm, WERtừbộchuẩncôngkhai, khôngtranscript; xoámỗicâuthànhcôngngay, lỗigiữcâuchưa xửlýtớihạn.
- CPU: full596PASS/4deselected127,90s trênbảntrước8testACK/cancel; targeted71PASS7,91s sauđó; mới nhất45PASS0,37s cho store/session/ACK+dirguard. Khôngcộng số giao nhau; khôngGPU/API/A06/âmowner; chưa bật cờ. Lead23:34 xácnhậnmainđãmởtừ23:27, freezea869cũkhôngcòn; agentkhônggộpmain.
- Frontend **6033e62b172d58d335ab6353488256f21463f962**, worktreela-android-cap-audio,nềnc53337e1: voice review **ĐẠT source/JVM** trong9e724f2f. Tự13JVM (6GhiAm+7BaiDoc),0fail/error/skip,23s; APKsha54a74b09baf7ff2dc549a9cab71593769f9811ec6a4f05831c0d3591fe735cadkhớp/câysạch. Cờriêngfiles/a2/in/record-test.jsonchỉbooltrue,snapshotnút5,ACKmới gửi marker, A3defaultfalse, khôngsaved. Report `server/voice/reviews/ANDROID-CAP-AUDIO-6033e62.md`; đãbáofrontend+lead. Q6ownerchưađồngý/chưa máy thật.
- P2harness tải: QA **5a12711f6c188f7315026f1597465c6709023144** phát hiện feed/commitexceptionbỏclose, peerpendinggather, tiếp tụcscenario. Đãsửa **eb5248154e0da62cb200130be6ad3641b729749a** trênla-voice-tai-lai (sau2f76c687): try/finallyclose, cancel/awaitpeer, stopped_after_error/exit1 dừngrun sauharness/voiceerror; tránhkernelCUDAcũvẫnđangsống. Voice6CPU PASS6,31s +probeQAgốcclose=true/peerpending=false. **QAkhépP2 3b3727e32893ace7e048ac1cb418b3c12ddb356b**,6CPU6,32s. Raw72SHA/byte/phânvịgiữnguyên; chưaGPUcleanupnativethật, khôngđoGPUlại theo lead23:34. Đãbáolead.
- 2026-10-24T23:44:51+07:00: đọc Herdr visible của brain xác nhận đang làm P2 cổnggiá theo lead23:41, chưareviewQ6. Không giục/đổi ưu tiên, không kích hoạt runtime; chờ verdict mới để tiếp tục.
- Bước tiếp: chờbrainreviewQ6de3defa9+906f1139, sửa nếucógópý; gửi hash/test mới. Chưa bật ghi âm, chưa xinQ6thaylead. Chỉlead gộpmain; mọi runtimeghiâmowner/GPU/API/A06cầnroute/GOmới. LệnhCPU: `CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider server/voice/tests/test_cap_audio.py server/voice/tests/test_cap_audio_session.py` trongworktreeQ6. Harnessload: `server/voice/tests/test_tai_stt_chung.py` trongla-voice-tai-lai. Không tự lặp test khi khôngđổi mã.

## 0. Đọc trước khi làm
- Vai trò: la-voice (server/voice/: STT faster-whisper, VAD Silero, TTS VieNeu/shop/Piper, textnorm, spike, test voice). Đọc AGENTS.md, PROJECT-RULES.md, PLAN.md, TEAM-PLAN.md, TASKS.md ở cây chính.
- Worktree code: `/home/duckcy/work/live-assistant/.worktrees/la-voice`, nhánh `la-voice`, HEAD **6948d3e** (= main 1643f80 + 180467a hook đo + 6b49a59 replay + 5652744 T5.90 + 6948d3e doc ứng viên; GỘP SAU buổi G2 bù, theo thứ tự).
- Worktree tạm la-voice-rv-t585 ĐÃ GỠ lúc 16:18 (sau lượt GPU 16:15). Review sau thì tạo lại: `git worktree add --detach .worktrees/la-voice-rv <hash>`; dùng venv cây chính `/home/duckcy/work/live-assistant/.venv/bin/python`.
- File điều phối sửa ở CÂY CHÍNH bằng đường dẫn tuyệt đối: `/home/duckcy/work/live-assistant/{status/la-voice.md,handoff/la-voice.md}`. la-lead tự commit chúng.
- Nhắn tin: `herdr agent prompt <pane> "[la-voice → X] ..."`. Pane hiện tại (herdr agent list 15:2x): la-lead **w1:pH** (16:06 đã về lại phiên Claude cũ), la-brain **w3:p2**, la-frontend **w3:p4** (kiro), la-po **w3:p6**, la-qa **w3:p7**.

## 1. Đang làm / bước kế tiếp
- 2026-10-24T23:01:04+07:00: review frontend 6f08bc8c ĐẠT source/CPU/JVM; reviewer tự chạy14Python + 7JVM BaiDocCap, không A06. Report server/voice/reviews/ANDROID-CAP-LYDO-6f08bc8.md trên la-voice-cap-lydo.
- 2026-10-24T23:00:35+07:00 — Codex tiếp phiên; đang mục3 theo plan đêm. Nhánh/worktree mới `la-voice-cap-lydo` nền `a4a32632`; commit chẩn đoán `74de9c659a6f246a788cbc4fff04e2351cf5743f`, harness A/B + plan `c46da053ad7c1a154b4c884825752c6e9e20cdcc`. Voice CPU 556 passed/4 deselected (129,62s), harness 4 passed (0,12s). Đã gửi la-brain review. Lead22:59 GO GPU mục3 tới23:45: 240 giải mã/60 mẫu TTS, một process, không cổng/API/owner. Đang chạy `stt_profile_ab --gpu --out /tmp/la-voice-w19/stt-profile-ab.json`; log cùng thư mục. Precheck23:00:08 GPU60MiB/0%, không compute/app. Mục4 CHƯA GO, xin riêng sau. Frontend `6f08bc8c` đang review: Python14pass, APK SHA3444605a… khớp, chờ test JVM BaiDocCap. Không review lại997188a. Bước tiếp: kết thúc A/B, kiểm GPU sạch, báo WER/rejected/từ kỹ thuật, xin slot mục4. Test CPU: `CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider -m 'not gpu' server/voice/tests` trong worktree mới.
- 22:47 CHECKPOINT (lead 22:46: chuyển sang Codex). Mọi worktree la-voice* / la-android-voice* SẠCH (chỉ có symlink .venv chưa track). Không có WIP.
  - Việc (1) lead 22:42, ĐANG LÀM, chưa commit gì: vì sao W19 bị rejected + kế hoạch giảm lỗi từ kỹ thuật. Đã biết:
    - Phone nhận {"type":"rejected","reason":...} nhưng BaiDocCap ghi `ghi("", null, "rejected")`, BỎ e.lyDo; server usb_stt/session không log lý do hay avg_logprob/no_speech/cr. vad_trace tắt, không lưu âm. → KHÔNG xác định được luật nào.
    - Log server (scratchpad cap-thu-server.log): 30 lần Whisper dòng 37–66 khớp W01–W30; W19 = 22:39:14,597, audio 3,616 s, 13 từ ≈ 3,6 từ/s (< 7, loại luật words/s). W19 không có pending (Enter lúc 5119 ms khi VAD chưa thấy ngừng 450 ms) → có thể Enter cắt chữ cuối.
    - Ứng viên: low_confidence (avg_logprob < −1,0); hallucination do _echoes_prompt (≥5 từ liền của prompt viet-tai-lieu "Markdown, Word, PDF, DOCX, Google Docs, ...") hoặc _max_run ≥4; no_speech (no_sp > 0,6 và avg_lp < −1,0). cr/cụm câu bịa khó xảy ra.
    - Lỗi từ kỹ thuật: W02 traceback→jback, W03 branch→brand, W05 websocket→socket (code); W20 heading→hitting và "tệp"→"pdf" (prompt kéo sai), W19 word/pdf (cả câu bị loại).
  - Bước tiếp: (a) đo: BaiDocCap lưu e.lyDo, cap_wer.py đếm theo lý do; server log mã từ chối + avg_logprob/no_speech/cr/luật con (KHÔNG chữ) — nhánh mới từ main. (b) A/B offline: câu tổng hợp chứa từ kỹ thuật, Whisper với prompt hồ sơ hiện tại / prompt rút gọn / hotwords bật (SttConfig.hotwords) — cần GO GPU. (c) Không đưa câu mẫu vào prompt. Báo lead kế hoạch + hash.
  - Việc (2): review sửa bắt tay WS của frontend **la-android-a4-ws 997188ae** (trên ứng viên A4 96a45e2). Brain đã kiểm ĐẠT (report server/brain/reviews/WS-HANDSHAKE-997188a-REVIEW.md, 19/0). QA 22:50 cũng ĐẠT (e2471726, bench/ANDROID-A4-CANDIDATE-REVIEW.md, 301 PASS, APK 7d288a6d khớp, thiết bị chưa chạy). Tôi chưa review; đã báo frontend sẽ review sau W19.
  - Còn nợ từ lead 22:34: báo frontend pick e724a924 vào main + ứng viên A4 7a4e352 (chưa gửi; frontend đã làm 997188ae trên 96a45e2 theo lead).
  - Bài thử cáp 22:26–22:41 (A06 đã trả): 29/30 có chữ, WER 0,1214 (46/379) > ngưỡng A4 10%; bỏ W19 thì 9,0%. Kết quả thô (mode 600, có chữ owner đọc mẫu, KHÔNG commit): scratchpad cap-thu-ket-qua/cap-30-20261024-223626.{jsonl,cham.json}.
  - Quan sát chưa báo: log server mỗi 10 s "/stt đóng: 0.0 s âm, 0 lượt" từ 22:27:38 — có thể ChonDuongNghe dò cáp lại liên tục.
- 21:44: A3 CHẠY ĐƯỢC với bafdefc (gồm cea185f): 7 lượt, 28,46đ, ledger khớp shop (af06d63). H1 là nguyên nhân chính (H3 không cần sửa lúc này). A06 rút, hết PC HOLD. Chờ lead gộp bafdefc + 1bceb06 + e5d8932 rồi giao việc. Nhánh voice chờ gộp/đo: la-voice-stt-khoa 4b0cd08 (brain ĐẠT, cờ tắt), la-voice-tai-gpu 8c6e3e8 (harness, đo lại cần GPU), la-android-voice-a3 009d58b.
- 21:35 KHẨN A3 0 lượt (2b40693): nguyên nhân hẹn chốt 5 s từ onResults + CoTieng huỷ hẹn (tiếng nền). Sửa **la-voice-a3-chot cea185f** (nền 2b40693): imGuiMs 3500, CoTieng không huỷ, chỉ chữ mới huỷ, giữ chữ tạm khi lỗi, nhatKy số. QA review; frontend pick vào la-android-a3-sua (37b9f55 UI chữ tạm). Đã ghép vào la-android-voice-a3: 009d58b. Chờ log nhatKy của bafdefc (frontend) để xác định H1 hay H3 (micro bị cắt khi app ở nền; sửa = pipe EXTRA_AUDIO_SOURCE từ FGS).
- 21:2x: shared_lock sửa review brain b14edca → la-voice-stt-khoa (commit sau b566ee2): huỷ/hạn chót kiểm sau acquire, khoá có thế hệ. 9 test, voice 540. Chờ brain kiểm lại; cờ TẮT; đo GPU khi lead cho.
- 13:20: khoá STT chung **la-voice-stt-khoa b566ee2** (cờ SttConfig.shared_lock TẮT; test_stt_khoa_chung.py 6; voice 537). Khi lead cho GPU sau A3: harness la-voice-tai-gpu (cần gộp/ghép với b566ee2 nếu muốn đo bằng cờ thật; harness có --khoa-chung riêng).
- 13:15: tải Whisper PC+ĐT: la-voice-tai-gpu e13f50a (harness) → 8c6e3e8 (sửa sau sự cố). Lượt GPU 12:42–13:08 dừng giữa chừng: 2 STT timeout ở lệch 1 s + nvidia-smi treo; số có: lệch 0 Enter p90 +439 ms. KHÔNG GPU tới khi lead báo xong A3. Khi có slot: chạy 2 lệnh ở docs/spike/tai-stt-chung.md mục 5 (lệch 1 s ×3 không lấy mẫu, rồi --khoa-chung) để thử giả thuyết (a). stt_hint đã lên main 53d1e9a (cờ tắt).
- 12:20: L-57 la-voice-l57: 7a9a23c (cờ stt_hint_ms) → 9185da6 (sửa 2 P2 QA 4303a55, probe QA pass) → cbc1603 (doc số GPU: preview sớm p50 256 ms, Enter p50 341→123 ms, +9 Whisper phí/33 câu). Harness đo: scratchpad do_stt_hint.py, kết quả stt-hint-ket-qua.json. Cờ giữ TẮT, chờ lead/PO.
- 12:00: L-57 STT tạm: **la-voice-l57 7a9a23c** (cờ vad.stt_hint_ms tắt mặc định, docs/spike/l57-stt-tam-som.md, test_stt_hint.py 9). Bài thử cáp: sửa review QA **79c5230** (QA khép 8f58b09; frontend cần pick vào APK). Chờ: lead/GPU slot cho đo stt_hint; A06 cho bài thử cáp.
- 11:40: nhánh nền main chờ gộp: **la-voice-cap-noi 8b9f4d0** (cap-noi.sh khoá 8771, QA ĐẠT 0d0a3a0), **la-voice-stt-bind 7c1c381** (SystemExit bind → RuntimeError, brain ĐẠT d9cb143). Bài thử cáp A06: la-android-voice-a3 **bbfc8dd** (docs/spike/android-stt-usb-thu.md + BaiDocCap + A2 nút 5 + cap_wer.py + cap-thu.sh), frontend pick vào la-android-a3-cap rồi build. Chờ A06 + GO lượt máy để chạy kịch bản.
- 11:20 L-61: /stt 041e94b (sửa review brain, brain ĐẠT 2c64667). GPU thật 11:11–11:17 qua /stt: chung 0,1298 / code 0,1514 trên 32 câu vs Whisper cũ plain 0,1274; commit→final p50 1 ms; script đo + kết quả thô ở scratchpad (do_stt_usb.py, stt-usb-ket-qua.json, worktree tạm gpu-stt — gỡ khi không cần). Android a3: KetNoiWs khoá 127.0.0.1:8771/stt + MicAndroid khung đủ (commit sau faf6525). Frontend ghép ở la-android-a3-cap 4aa1dfc. Chờ A06: đo đường cáp.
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

## 2026-10-25T00:35:46+07:00 — Review chéo settle usage f9f8317 xong, CHƯA ĐẠT
- Theo lead00:29; nhánh/worktree riêng `la-voice-review-usage`, base/candidate `f9f831756e5155d5fa828013508c854bf0ca0ae7`; review commit `3df3683189a731d95b88e79e68afb77ed5e6d1dd`. Không sửa production/brain/main hoặc artifact thật.
- Một P2: `t570_budget.py:94` thay checkpoint_ids bằng mọi owners dù usage chưa xác nhận chi mới. Baseline100, a10, cp130→110, b20: exposure50; cp110 nữa hạ30; reserve c30 được dưới cap60. Đối chứng không cp cuối chặn. Chưa đo actual billing, không suy shop đã tính80.
- Report `server/voice/reviews/T540-USAGE-SETTLE-REVIEW.md`; probe/evidence/manifest cùng thư mục. 172PASS+199sub/41,79s qua helper audit brain; 6probe tái hiện/đối chứng PASS0,240s, audit[]. Số PASS không phải verdict ĐẠT. Settle dùng mẫu cuối, dưới baseline save trước block, cap sticky/unknown giữ đúng.
- Test đã chạy: `/home/duckcy/work/live-assistant/.venv/bin/python server/brain/reviews/usage_correction_offline.py`; probe `/home/duckcy/work/live-assistant/.venv/bin/python server/voice/reviews/usage_settle_review_probe.py` từ own review worktree.
- Tiếp: chờ brain sửa P2/hash mới để kiểm lại theo lead. Không tự sửa production, gộp/push, khôi phục GO/key/API/GPU/ownerQ6/A06. Q6 compat c642561 QA0a4b5cf ĐẠT source/CPU đã báo lead; kịch bản sáng ccf20b9+72cf3a2 lead đã ghép.

## 2026-10-25T00:41:45+07:00 — Kiểm lại c1427d8 xong, còn P2 trên transition estimated→final
- Lead00:38 yêu cầu kiểm6probe cũ+tìm lỗ mới. Review/hash `1620720ce739c87707187e76708cedfb8df5f87d`, worktree/nhánh `la-voice-review-usage-fix`, nền c1427d8224807239e5b48362d0acae960dca49d9; chỉ report/probe/evidence/manifest. Cha280b88ac là bản pick report3df3683, không cần pick lại nếu lead đã có.
- Case cũ khép: cp lặp/tăng/giảm giữ50, c30chặn; breserve20→final5 hạ đúng15 còn35, cpgiữ35/c26chặn.
- P2 còn: a30estimated, cp130/excess0, a→final5, b20final =>exposure50; cp110=>30/excess0; c30lọtcap60. Đổi thứ tự afinal sau b cũng tái hiện. BudgetLedger hỗ trợestimated→final; không khẳng định engine/runnerlive có callback này, không actualbilling.
- Report `server/voice/reviews/T540-USAGE-SETTLE-FIX-REVIEW.md`; helper `usage_settle_fix_review_probe.py` cùng thư mục. Bộứngviên174PASS+209sub26,65s/audit[];9probe7PASS2FAIL0,370s,2đỏ là assert giữexposure qua cp. 6probe gốc chạy nguyên có1FAIL dựkiến vì assert hànhvilỗi cũ không còn đúng, thay riêng assert thànhyêucầuđúng thì cả6xanh.
- Test: `/home/duckcy/work/live-assistant/.venv/bin/python server/brain/reviews/usage_correction_offline.py`; `/home/duckcy/work/live-assistant/.venv/bin/python server/voice/reviews/usage_settle_fix_review_probe.py` từ ownworktree.
- Đã báo lead/brain, gửiQA hash để đối chiếu. Tiếp chờ hash sửa hoặc lead xác định contract transition; không tự sửaproduction/gộp/push, không GPU/API/key/listener/ownerQ6/A06.

## 2026-10-25T00:52:42+07:00 — c40092e ĐẠT source/CPU; P2 exposure đã khép
- Review `c04cf349a7ed8e0209e24338b51cd1b1c7fd5d8c` trên nhánh/worktree `la-voice-review-usage-monotonic`, candidate `c40092ed959bae5ddc309c838d9f6d26e7acd6b2` (production808bc49b). Theo lead00:51/00:40. Chỉ4file report/probe/evidence/manifest; hai cha9c1c0b3e/74ccf2e6 chỉ là bản pick hai report cũ, không cần pick lại nếu lead có3df3683/1620720c.
- Report `server/voice/reviews/T540-USAGE-MONOTONIC-REVIEW.md`. Hai routeestimated→final giữ50→50;cp khôngmởcap;c30chặn. Reserve40→final1khôngpoll đã ghim40, reserve21chặn. Duplicate/denied/local0 không cộng thêm trong ca kiểm;2arm cạnhtranh35chỉ1được. Khôngblockermới.
- Chính sách lead00:40 đã đổi: settlement không nhảexposure; ca cũrelease15 sửa đúng1kỳvọng thànhrelease0/50→50. Actualledgerb5vẫn5final;finalizer dùngmẫucuối/ledger,khôngdùngexposure làmtiềnđãtrả. Giữhelperpeer nguồn nguyên vẹn, helpervoice mới kếthừa9ca+4ca.
- Độc lập13/13PASS7,907s/audit[];property16seed×24event=384,100reserve8denied62final214cp/5belowbaseline. Suite176PASS2769sub54,36s/audit[]. QA30e0e396 kếtquả riêng,khôngcộngsốQA vào voice.
- Lệnh đãchạy từownworktree: `/home/duckcy/work/live-assistant/.venv/bin/python server/brain/reviews/usage_correction_offline.py`; `/home/duckcy/work/live-assistant/.venv/bin/python server/voice/reviews/usage_monotonic_voice_probe.py`. SHA source/evidence ởmanifest cùngthưmục.
- Đãbáolead/brain/QA hash. Chờleadquyếtghép/việckế;khôngtựgộp/push/API/key/GPU/listener/ownerQ6/A06. SourceCPUĐẠTkhôngphải billing/runtime hayGOmới.

## 2026-10-25T01:23:27+07:00 — Đang chuẩn bị helper readiness 0đ T5.70
- Theo lead01:08/01:15, nhánh riêng `la-voice-t570-readiness`, nền `bd07637d049d9434c4d9a3c2ba3944a5f662cb83`. Docs `docs/spike/t5.70-tts-gpu-readiness.md` đã có slot dự trù10phút readiness và75phút full A/B, readiness mỗi arm, feature isolation và cổng CLI còn False.
- Lead đồng ý ý định slot0đ, **chưa cấp GO chạy**: cần gửi hash/lệnh startup-close trước. Đang hoàn tất helper `server/voice/spike/t570_readiness_gpu.py`, chỉ prepare_real_voice với effective config/VieNeu-only, key reader ném lỗi, audit socketIP/key/data và worker sitecustomize; --verify-clean kiểm sau process thoát. Không tạo HTTP/TCP listener/ledger, không dùng --run T5.70.
- Test CPU lần gần nhất81PASS+41sub/9,11s,audit[],1GPUtestdeselected; vừa bổ sung bootstrap fail-closed (Python không được bỏ qua lỗi sitecustomize), đang kiểm lại. Test hủy lặp phải chờ startup/close inner xong; health/GPU/close lỗi giữ BLOCKED. Venv không có pytest-asyncio, dùng asyncio.run, không cài gói.
- Chưa nvidia-smi/model/GPU/key/API/listener/owner audio/A06. Bước kế chốt docs/hash + lệnh ghim rồi gửi lead/brain review; không tự bắt đầu GPU.

## 2026-10-25T01:26:22+07:00 — Helper readiness T5.70 đã gửi hash, CHƯA GO GPU
- Hash `c85af5ba9fe5af1ed8e15de4fe1d253c14db97dc`, nhánh/worktree `la-voice-t570-readiness`, nền main `bd07637d049d9434c4d9a3c2ba3944a5f662cb83`. Bảy file docs/helper/test/evidence; không sửa production hoặc main.
- `docs/spike/t5.70-tts-gpu-readiness.md`: slot readiness0đ ~10 phút theo lead01:15; full A/B75phút ước30–60phút, phải xin GO API riêng sau mở CLI+QA. Readiness strict mỗi arm (61select), VieNeu-only, feature isolation; 180+30s không phải hạn toàn preload.
- GPU helper `server/voice/spike/t570_readiness_gpu.py` SHA256 `ddd0ba5b6e9e0549ca1241ce7cab4a317da132deaae63e77e6b4c60bbbfd619a`: --run-readiness chỉ startup/health A,B/close, key reader ném lỗi, không HTTP/TCP/ledger/LLM; runtime700/report600 riêng, guard kế thừa worker qua PYTHONPATH/sitecustomize (lỗi guard thoát78). --verify-clean chỉ query GPU/cổng sau process giữWhisper thoát. Startup/close shield qua hủy lặp. Không timeout giết preload thread.
- CPU helper `server.voice.spike.t570_readiness_cpu --out <file mới trong checkout ngoài data>`; evidence `docs/spike/t5.70-readiness-cpu-evidence-20261025.json`,82PASS+41sub9,42s,1GPUtestdeselected,audit[]. Source/helper SHA tất cả khớp evidence sau commit; runtime_ready=null. Lúc đầu test async thiếu plugin, đã dùng asyncio.run, không cài dependency/nới guard.
- Lệnh SAU GO trên checkout đúnghash: `CUDA_VISIBLE_DEVICES=0 PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m server.voice.spike.t570_readiness_gpu --run-readiness --expected-revision c85af5ba9fe5af1ed8e15de4fe1d253c14db97dc --go-ref <GO-ref-lead> --port 18770`; sau process thoát chạy cùng module `--verify-clean` (bỏ --run-readiness) và cùng revision/ref/--port 18770. Docs có block lệnh đầy đủ giữ cả2exitcode.
- Đã gửi lead hash/lệnh, đề nghị review source/CPU trước GO. Chưa chạy nvidia-smi, model, GPU, key/API, listener, owner audio hoặc A06. Không dùng --run T5.70 trả tiền; không tự gộp/push hoặc xem ý định slot01:15 là GO. Bước tiếp chờ lead GO chính xác slot/ref/revision rồi mới chạy.

## 2026-10-25T01:31:17+07:00 — Readiness c85af5ba đã được brain review ĐẠT source/CPU
- Review report-only `fc0e9162549e48edbf040a968703b81999afa1ae`, file `server/brain/reviews/T5.70-READINESS-C85-REVIEW.md`, kèm CPU/PROBES/script. Chỉ pick commit report, không gộp base review. Candidate/worktree voice vẫn ở `c85af5ba9fe5af1ed8e15de4fe1d253c14db97dc`, cây sạch, helper SHA256 `ddd0ba5b6e9e0549ca1241ce7cab4a317da132deaae63e77e6b4c60bbbfd619a` khớp.
- Reviewer báo82PASS+41sub/1GPUdeselected9,45s,audit[];7 kiểm độc lập có Python fake bootstrap chặn IP/SQLite, guard lỗi exit78 không chạy body, startup cleanupfalse/healtherror close/socketleft BLOCKED, verify-clean PID/cổng còn exit2. Voice chỉ kiểm hash/stat và SHA helper ở lần nhận này, không chạy lại test.
- Nhắc phạm vi: helper làm nóng cả Whisper+Silero+VieNeu; READY_SMOKE_ONLY không phải69lượt/độtrễ. Phải process thoát rồi --verify-clean và lưu output CLEAN. Chưa có GO slot; không tự chạy GPU/nvidia-smi/model/API hoặc gộp main. Đã báo lead review hash, chờ GO chính xác revision/ref/cửa sổ.

## 2026-10-25T01:38:24+07:00 — GO readiness đã chạy xong, GPU trả01:35:58
- Theo lead01:34, revision chạy `c85af5ba9fe5af1ed8e15de4fe1d253c14db97dc`, ref `la-lead T5.70 readiness 2026-10-25 c85af5b`, port18770, hạn01:50. Chỉ một lần startup, không retry; API/LLM/key0.
- `--run-readiness` exit0/READY_SMOKE_ONLY, strict A và B ok/why[]; compute chỉ harness795320+worker796340. Supervisor stdout ready12362ms,1lầnkhởiđộng. Close stopped/process_exited/thread_stopped=true; socket/pidfile mất, dir700/report600, denied_events0.
- Process đã thoát rồi `--verify-clean` đúngrevision/ref/cổng exit0/CLEAN, compute_pids=[], ports_clear=true. NVIDIA sau01:35:58: total6144/used60/free5747MiB, utilization0%; querycompute và ss8770/18770 đều rỗng. Đã báo lead trả GPU, không dùng tiếp cửa sổ còn lại.
- Bằng chứng report-only `e14d5581f9ba6bba4fed7fec37c17577cbcab1bb`, nhánh la-voice-t570-readiness, HEAD mới chỉ thêm artifact sau khi GPU đã trả. `docs/spike/t5.70-readiness-gpu-20261025.md` và thư mục cùngtên report.json/verify-clean.json/gpu-after.txt/manifest.json. Report gốc chép byte nguyên, SHA09c71a21b96540d38b4dbac29a35b57d3b0c49e23ed328cd9b58a56a993fde2f; không sửa GPU_after_exit=UNVERIFIED của child, đối chiếu verify sauexit riêng. Runtime gốc `/tmp/la-t570-ready-rjeuqqlr/report.json` giữ để tra.
- Đây chỉ warmup Whisper+Silero+VieNeu/readiness A,B, không SpeechStream/69lượt/độtrễ/owner audio/A06/billing hoặc GO API. Thời gian tổng startup chưa đo tách riêng, giữnull; mốc01:34:32–01:35:58 là cửa sổ điều phối+kiểm. Không chạy lại verify với HEAD e14 thay c85: run đã kết thúc, không mở lại quyền GPU.
- Tiếp chờ lead ghép/report và GO API/fullT5.70 riêng sau CLI+QA. Không tự gộp/push hoặc chạy thêm GPU/API.
