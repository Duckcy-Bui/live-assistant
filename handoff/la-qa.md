# Bàn giao la-qa

Cập nhật: 2026-10-22T22:44:33+07:00

## Trạng thái: HOLD API theo L-36
- Không gọi bất kỳ API thật nào, kể cả GET usage/1request thử, cho tới phép mới của la-lead. Hai phép T4.12/T4.29 đã dùng hết. Không suy main đổi thành phép chạy.
- QA không giữ server/GPU. T4.29: bench PTY8644 exit0; Ctrl+C đúng launcher PTY52318/server688008 exit0. Kiểm22:30:09:8770trống, nvidia-smi không compute process. Không khôi phục PID/slot cũ hoặc dừng tiến trình người khác.
- Chỉ test offline/fake, không Whisper/GPU/thiết bị thật. Nhánh la-qa, code worktree; TASKS/status/handoff luôn cây chính bằng đường dẫn tuyệt đối. Không merge WIP peer, chỉ merge main đã review.

## T4.29: báo cáo đã gộp, tiền FAIL
- Commit f28a94e + ea9815c, lead gộp main45257d0. Báo cáo bench/results/T4.29-REPORT.md; JSON thô t4.29-20261022-22.json + usage before/after/diff + runtime/watch + analysis + llm-trace + logTTSmetadata.
- SERVER_REV0b89d05, mainstartupcc1afa1 codeequal.22ca (20guidance10key/10silence+2think),2preludeL33 riêng,22session,513.208s.49+5segplayed,0lost/runtimeerror/deferred/Gemini.
- 1/20thường>6s: D01key6918ms. Keyp50/p905478/5704ms;silence1923/4323. Cả2think nhậntrigger/mởSonnetprimary nhưngHaikuwinner;C04=10361ms,N04=9810ms. STTnội dungvẫncósai,POđangchấmG2-04,khôngrunbù.
- Shop75474.7305→82315.2525đ = **6840.522đ**, vượttrầnrun2000. Ledger2117.53841→2573.909598đ=456.371188đ,unknownDelta0, lệch−93.33%/within_10pctfalse. Watchledgerkhôngthấyvượtnênkhôngchặnđược. L36HOLDđãbáokhẩn.
- Trace104event/29LLMends/3cancel;haiSonnetcancelusageinput/output/cache0,costestimated0,usage_basisusage/message_start. Chưaquychênhlệchchohairequest;rawSSEkhônglưu,chỉUsageđãparse. Trace SHA256 0e72e5660324b54ae87c58d4ea78d796ef7647cb11946ec19e983f298a789908.
- Chỉcóshoptrước/sautoànphiên, khôngbiếttiềnthậttừngca. KhônggọithêmAPIđểđiềutra,khôngsửaledger/artifactcũđểghiđạt.

## T4.34: chờ review e124b93
- bench/live_selftest.py schema5, bắtbuộc --shop-usage-before từsnapshotđượccấpphép. ShopGuard chụp1GETsau mỗi ca, kểcảpreludeA trướcB; ghi delta case/run vàsnapshot. Capđạt/vượt,lỗiGET/giátrị/bộđếmlùi =>dừng,khôngretry/khôngmởcatiếp,khôngGETtrùngchoBchưachạy.
- Tiềnshopthậtlàchốt song songledgerRO. Khônglogbody/exceptionHTTP. Keymodulechỉđọcđườngdẫnquyđịnh.
-42test runnerPASS;testspike6800d/ledgerthấpchặnnextcase,preludeblockB,MockTransportthậtexact1GET. Ghi chúbench/T4.34-NOTES.md.
- ChưachạyAPI/runtimebảnmới; kiểm sauca vẫn có thểvượttrầntrongmộtrequest,khônghứahardcapshop. LầnchạysauphảiđượcleadcấpphépcảsốGETmới(22ca+2prelude=24GETsauca,ngoàibaseline).

## T5.13: chờ review f0de83a
-47testcontroller/budgetobserve vớiApp/Brain/Engine/Ledger/Voice/SpeechStream thật,portprovider/frame/TTS/ACK+clockgiả;4testfixture. Gating,5/10squiet,60/180scooldown,12/6/24rolling,400đobserve/7000giờchung,hold/unknown/huỷ/restart/midnight/race,privacyoff,toggle vàthreshold/TTLbiênđãPASS.
- tests/fixtures/observe/:40ca(5nói5immỗihồsơ,20/20),44PNG+contactsheet,đápán/bảngchấmrỗng/hash/viewer/builder. TênIDOBS-A theoTASK, specgọibộmodel40caOBS-B;READMEphânbiệt. Metadata setupchưaphảisốđoFirefox. ModelUNRUN,chờchủdựánduyệtQ1–Q4+GOmới;observe=falsegiữ.
- Báocáotests/T5.13-REPORT.md. Khônglỗisảnphẩmmớitrongphạmvikỉểmnày;khôngcoilàOBS-B/D/EhoặcnghiệmthuG3.

## Test cuối
```bash
/home/duckcy/work/live-assistant/.venv/bin/python -m pytest -c tests/pytest.ini tests/ -q
```
**421PASS/6.05s** trênworktree cóe124b93+f0de83a, offline/API0/GPU0. KhôngruntestservercóGPUkhiagentkhácgiữslot. Khôngpush/mergevàomain.

## Việc trước đã hoàn thành
- T5.7af306af:150commandtestPASS;leadgộpfd9cbd5. ControlC1/C2đãT5.8sửa,testsccaaa37đãgộp06f4004.
- T4.25teste05627c:LLMestimated/TTSunknown6/reopenbucket40;leadđãgộp6f17301.
- T4.30/planL33377452f:coralpin/freshsession/preludeA;đãgộp0b89d05.
- T4.12e606f3eđãgộp06f4004:32ca676.184s,shop604.383đ/ledger695.6112đ(+15.09%FAIL),7Enter>6s,0/2SonnetdoSTT;khôngchạylại. Baseline16bc228degiữGPUtranhchấp[21:04:03,21:05:26]+07 vàrawâm−18ms.
- Watchdog81b4800đãcherry-pickec3367e, timerdoleadquảnlý;T4.4c8f3037đãgộp64e996d.

Bước tiếp: lead review/gộp e124b93 và f0de83a; chờla-brain ràT5.15/usage0 offline,POchấmG2-04; nhậnviệcoffline tiếp. GiữHOLDAPI,khôngchạylạibench.

## 2026-10-22T22:46:02+07:00 — giao việc mới sau gộp
Leadđãgộpe124b93+f0de83avàomainf1c54f8/421PASS. QAmergemain7f05f79. T5.20chuẩnbịharness≥60phútbrain/TTSgiả0đ+Whisperthật,ngắtWS/restartserver/tabnền/bảngtiền;CHƯẠCHẠYchờT4.33/T5.15/T5.16/T5.17+GPUgrant. T4.33attackcầninterfaceowner:hedgeloser/barge/stop/final12/close,streamđọcđếnEOFtrừ30/90s,maxdrain4khôngchặnlượtmới/settleđúng. Chỉoffline/APIHOLD.

## 2026-10-22T22:58:09+07:00 — T4.33 attack
Đãtestdetachedf2a1fec11ca7PASS4FAIL(3reasonlog+noticeunlimited),báoownerfix7b2f550;detached7b11/11PASS. Scratchproject .scratch/qa-t433-f2a1fec vàqa-t433-7b2f550 doQA tạo. Main57ab43eđãgộp7b+frontendselector02d1157,QAmergexong. tests/integration/test_brain_drain.py mới;5testbudgetcũđãđổiEOF,scratch7b12PASS. FullQAđangràkỳvọngstop/observercũđểkhôngđòiđóngHTTPngay. T5.20harnessđangchuẩnbịFirefoxBiDi+coralquaAudioWorklet,tabnềnthật/WSdrop/restartserver/bảngtiền __laTien;chưaexecute,chờT5.15+GO GPU. L36APIHOLD.

## 2026-10-22T23:03:17+07:00 — hash1403ec9
14drainattack+5budgetcũEOF+stop/observeQAtheodrain;toàn435PASS7.51s trênmain57ab43e. Đãgửileadreview. 2scratchđãgitworktreemovevàoworktreeQA/.scratch,pytestnorecursedirs.scratchđãcommit(ngăndouble--allow-live-api). T5.20codeharnessvẫnđangviết,chưaexecute. Frontendchốtselectors#bt-bangtr[data-session][data-turn],window.__laTien,ff.taoTab/kichHoat/lenh;tabnềnthậtBiDi,WSdropcóthểwrapper.close hoặcSTOP20s/CONTđúngPIDserverQA. L36HOLD/API0/GPU0.

## 2026-10-22T23:15:50+07:00 — T5.20 chuẩn bị
Đã fast-forward main a4a58e0 (T5.15 d283102 đã gộp, frontend cost shape có). Harness mới bench/soak_{core,g2}.mjs và soak_server.py đang kiểm offline, chưa execute. Phiên đo 60 phút tính từ trang sẵn sàng, WAV coral đi qua AudioWorklet/WS/VAD/Whisper thật; brain/TTS fake cố định, 0 shop GET. Fault WS 10 phút, nền 20 phút, restart 30 phút, foreground 40 phút. Chờ GO GPU mới. Bước tiếp thêm test hàm thuần, plan và hash để lead review.

## 2026-10-22T23:19:58+07:00 — T5.20 fc037fa chờ review/GO GPU
Đã commit bench/soak_g2.mjs +soak_core.mjs +soak_server.py, plan Markdown/JSON, tests Node/Python. Main a4a58e0 đã chứa T5.15 d283102, T5.16–T5.18 và T4.33; không merge WIP peer. 449 test Python PASS/7.04s, 19 Node PASS, node --check/dry plan và Python describe OK. Chưa mở Firefox/server/Whisper/GPU, API0/GET0.
Lệnh offline: node --test bench/tests/soak.test.mjs; /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -c tests/pytest.ini tests/ -q --tb=line.
Chạy sau review+GO mới theo bench/T5.20-PLAN.md từ cây chính có harness. 3600s từ trang ready, mỗi45s audio coral qua AudioWorklet tới Whisper thật; fake brain/TTS cố định và audit hook chặn connect ngoài loopback. WSdrop600s, background1200s, server restart1800s (đợi cũ exit/GPU0), foreground2400s. Bảng tiền đối chiếu session_id+turn và late cost; cần60done/10hidden done. RAM/VRAM báo trend sau warmup theo thế hệ, CHƯA có kết luận ổn định. Mặc định inhibit=suspend, không tự bật idle+suspend. Profile/log trong project/run-dir, chỉ cleanup PID sở hữu; kết thúc phải porttrống/GPU0.
Bước tiếp: lead review/gộp fc037fa rồi cấp GPU; chưa có GO thì giữ PREPARED/UNRUN và HOLD API. Scratch2worktree chỉ ở .worktrees/la-qa/.scratch, không nằm cây chính và không commit.

## 2026-10-22T23:33:11+07:00 — T5.20 biến thể L-37 cb82c48
Lead23:26 yêu cầu VieNeu thật thay TTS fake trong lần soak sau. Đã commit cb82c48 trên main0a14ba6, chỉ sửa bench/tests, không merge peerWIP. bench/T5.20-PLAN.md có biến thể và T5.20-vieneu-plan.json. Node --tts-mode vieneu thêm dependency T4.40; giữ fake mặc định, không cờ brain/shop thật.
Server giữ chain L37 từ config, cài registry ShopGuard trước warmup/VoiceBridge (đếm hedge, không key/client/audio, cost0), Piper thật giữ nguyên. Worker python được bọc bench/soak_worker.py cài audit hook chặn DNS/connect ngoài loopback như parent; socket/wrapper nằm trong run-dir dự án. Metrics nội bộ /soak-metrics theo dõi worker state/PID/restarts, guard calls, voice.cost engine có audio, lỗi/fallback/nonzero. GPU/RSS tính cả con do thread supervisor sinh, VRAM riêng Whisper/worker. Chờ cả Whisper/VieNeu ready, thời gian soak3600s không gồm startup.
455 test Python PASS/6.88s toàn tests; 20 Node PASS; sau bổ sung assert proxy event/metrics cùng test thì 20 test harness PASS/0.45s. Syntax +dry plan/describe đều PASS. KHÔNG chạy worker/model/server/Firefox/GPU, không API/GET usage. T4.40 mới đọc interface qua git show; phải gộp mới có module/chain để execute.
Lệnh sau GO: node bench/soak_g2.mjs --execute --duration-s 3600 --tts-mode vieneu --port 8770 --server-revision REV --gpu-grant GRANT --run-dir /home/duckcy/work/live-assistant/bench/results/RUN. Không thực thi khi chưa được lead cấp REV/GRANT mới. Vẫn UNRUN, không kết luận RAM/VRAM hoặc chất lượng VieNeu.
Bước tiếp lead review/gộp cb82c48 +T4.40, cấp GPU; QA giữ HOLD API và không giữ GPU/server.
