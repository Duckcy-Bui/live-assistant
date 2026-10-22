# Bàn giao la-qa

Cập nhật: 2026-10-22T21:26:04+07:00

## Trạng thái hiện tại — L-31 HOLD
- DỪNG mọi API thật, kể cả LLM/TTS/thí nghiệm/đối soát. Chỉ offline/fake.
- QA không giữ server/GPU: đã Ctrl+C đúng terminal PTY75332, launcher exit0 lúc21:06:19; ss8770trống và nvidia-smi không compute process. Pid472575 đã dừng. Không dừng server của la-voice hoặc agent khác.
- Bản cuối32lượt **CHƯA CHẠY**. Chỉ tiếp tục sau khi lead cho phép API lại **và** gửi GO GPU mới/SERVER_REV. La-voice sửa T4.19/L30 và T4.20 bỏ Gemini; không tự suy đã được phép từ việc main đổi.
- Plan đã được lead review21:24, gộp def0e0f+5d0f1e0 vào mainb709dde. Giữ nguyên plan trong lúc chờ.

## Baseline16 lượt trước L-29 — đã xong
- GO GPU20:58; SERVER_REV=b514192, HEADstartup8ac4e3e có code server/config/profiles/web/bin giống b514192. BenchPTY31341exit0, không chạy lại.
- Báo cáo: bench/results/T4.12-BASELINE.md; JSONthô t4.12-selftest-20261022-16.json; meta t4.12-baseline-runtime.json; annotation+SHA256 t4.12-baseline-analysis.json.
- Key8lượt/7timing hợp lệ: p50/p90 final→byte TTS=6436/11047ms. Silence8/7:3143/6267ms. Missing/âm không thay0.
- N01:key turn5: L25hủy final+12s trước audio, total3/played0/failed_segs[]; 1lượt khôngaudio/3câu chưa phát. Tổng29câu/26played. Trace final_audio_timeout xác nhận. Deferred0, fallback7(key2/silence5), khớp logmetadata.
- G02:silence=-18ms, raw giữ nguyên; baselinev1 có sai lệch quy ướcAUDIO_IN±20ms, không coiâm làlatency0.
- GPUtranhchấp theo lead trong[21:04:03,21:05:26]+07. Lượt13–16 chắc chắn; lượt12gắn nhãn bảo thủ do chỉ biếtcậntrên kếtthúc từcasekế. N01timeout trước khoảngGPU này. Không loại số/không rerun baseline.
- Ledger546.60346→1087.7312225đ, delta541.1277625đ; unknown87.96372→259.3961825đ. Đây KHÔNG phảiusage shopđãđốisoát: L31phát hiện hủyGemini saubyteđầu cóthể1911–3822đ/lần. Không gọiAPIkiểmhoáđơn khiHOLD.

## Plan32 bản cuối — đã review, đang hoãn
- bench/T4.12-FINAL-PLAN.md, bench/plans/t4.12-final-32.json:15Enter+15silence+2think(vịtrí8/25), đủ20fixtureG2. Interval20s/case +min-duration600s, kỳvọng≥640s nếu đủ32; micro20ms/gói liên tục.
- Maxrun2000đ kiểmgiữalượt, trầnngày20000đ do runtime giữ; ledgerRO đọc lại sau khiđượcGO. Không dựa số lịch sử để cấpAPI.
- L30: chờđủ20msaudio rồi gửi; t_ms=giờgửi thực/cuốigói, giốngtrang. Đã cóunit testgói20/40ms, khôngclampclock.
- Thu case_started/finished, sampleTTS_OUT/ACKtừngseg, trạngthái health/WS, seg_status/unplayed_segs/reason; phânbiệtfailed/cancelled/pending khôngaudio vớipartial/unacked.
- Hai think phải kiểm modelSonnet thực. Piper từng bịWhisper nghe thành“Vĩ kĩ”; trượt thì ghi thấtbại nhậnlệnh, **không đổi text_in** hoặc tựgửi bù để làmđẹp số.
- 19testliênquan offlinePASS sauL30; trướcđó toànQA136PASS. KhôngAPI/GPU trongtest này.

## Hash
- bc228de: baseline16, báo cáo/annotationGPU vàJSONgiữnguyên.
- def0e0f: côngcụ/plan32, trạngthái từngcâu, phút/cadence.
- 5d0f1e0: timestampL30 vàHOLDL31; HEADQAsạch. Lead đã gộp mainb709dde.
- T4.4c8f3037 đã gộp64e996d; report215PASS cũ. Watchdog81b4800 đã cherry-pickec3367e, timerdo leadquảnlý.

## Lệnh được phép lúc HOLD
```bash
/home/duckcy/work/live-assistant/.venv/bin/python -m pytest -c tests/pytest.ini tests/test_live_selftest.py tests/integration/test_brain_budget.py -q
```
Không chạy launcher/live_selftest/real-provider tests lúc HOLD. Lệnh live nằm trong plan và chỉ dùng sau phépAPI+GOGPUmới. Trước lầnchạy sau merge main đãreview, khôngmerge nhánhWIP.

## Đang chạy FINAL32 — 2026-10-22T21:43:34+07:00
PhépAPIriêngQA+GOGPU21:32, SERVER_REV5b4fff4; launcherPTY70506/server597653, benchPTY36655. Mainchạy805b41b codeequal5b4fff4. Usagebefoređãchụp ởcâychínhbench/results/t4.12-final-usage-before.json; JSONrun/livewatch/meta cũngởcâychính. Đang17/32, elapsed363.0s, khôngruntimeerror/unplayed/Gemini, think1trượtSTT/Haiku. Maxrun2000đ; ngoàiQA mọiagentHOLD. XongCtrl+C đúng70506, kiểm8770/GPU, chạyshop_usageaftervà--diff rồiHOLDlại. T5.7control WIPccaaa37tạmgiữ,2lỗiđãbáolead/owner, commandtests chưaviếtxong.

## FINAL32 ĐÃ XONG, HOLD LẠI — 2026-10-22T21:50:31+07:00
Run32/32, elapsed676.183885s. BenchPTY36655exit0; launcherPTY70506Ctrl+Cexit0 lúc21:49:00; ss8770trống/nvidia-smi0compute. Usagebefore21:35:15/after21:49:05,2GETtheophép, diffchỉlocal; KHÔNG thêmAPI. Shop604.383đ/ledger695.6112đ =>15.09%/within_10pctfalse, unknowndelta172.7988đ. Key5538/7069ms, silence1143/1961ms;2thinkđềunghetrượt/Haiku(0Sonnet),khônggửibù. Runtime32khônglỗi,segstatusđềupháthết,unplayed0,deferred0,fallback8,khôngGemini. Raw/meta/usage/diff/watchởcâychínhbench/results/t4.12-final-*.json(.jsonl); đangcopyvềnhánhQAđểcommit. TrởlạiL31HOLD. T5.7controlWIPccaaa37 cầnresumeoffline,commandtests chưaxong.

## 2026-10-22T21:57:54+07:00 — report đã commit
T4.12 e606f3e: đủ8artifact, đã gửi hash lead. Chưa đạt nghiệm thu vì lệch tiền15.09%,7key>6s,0/2Sonnet; không chạy bù. HOLD API/GPU. Đang tiếp T5.7 offline: kiểm fixT5.8 trên main review rồi thêm command tests. Lệnh: .venv cây chính/python -m pytest -c tests/pytest.ini tests/test_control_attacks.py tests/test_voice_command_attacks.py -q (file voice đang soạn).

## 2026-10-22T22:03:19+07:00 — T5.7 xong
Commit af306af trên nền main b4b7506: tests/test_voice_command_attacks.py + tests/T5.7-REPORT.md; 150 PASS/2.61s. 44 câu Dễ nhầm nguyên bản/NFD và tác động thực; VC12 chặn late voice/text/API và cancel pending; one-shot heavy qua partial/promote, profile/stop/disconnect. Không API/GPU. Control C1/C2 đã owner sửa, lead xác nhận185PASS, không retest riêng. T4.12 e606f3e đã gộp06f4004. Tiếp: la-brain yêu cầu cập nhật test_cancelled_llm_and_tts_both_keep_turn_reservations theoT4.25 estimatedLLM/unknownTTS6; đợi hash được lead gộp main, khôngmergeWIP. Lệnh kiểmvoice: /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -c tests/pytest.ini tests/test_voice_command_attacks.py -q. HOLD API.

## 2026-10-22T22:09:27+07:00 — T4.25/T4.29 và T5.13
T5.7af306af đãgộpfd9cbd5/335PASSlead. Main6f5d5d5 cóT4.25; testintegratione05627c:LLMestimatedusage/bound/UTF8/cache/TTSunknown/reopenbucket,162PASSgộp150voice+12budget. T4.29pland11ce5b gồm8Enter+4silence/240s,min2000đcap; chưaAPI/GPU, chờT4.28+GOmới. Enginecâuđầu logfallbackseg0,OpenAIlabelinferred nếuđủchain/log;thiếunull. TiếpT5.13offline: testObservefakeclock và40fixture(5nói/5immỗi4hồsơ),chưaapproveQ1Q4/chưađomodel.

## 2026-10-22T22:18:33+07:00 — T4.30 xong, plan22ca
377452f:bench/live_selftest.py schema4, --audio-source coral validate32wav(riêngneededplan)+sha/text/source/model/voice/WAV16k trướcWS;--fresh-session-per-case noresume/uniqueid/VC12ACKclose. C05/G05 theoL33: A+câu previous-image neutral tronglượtriêng, Bchấmsau;prelude_result riêng vàkiểmcapgiữalượt. Plan22(10key10silence2think)+2prelude(max24requestturns),22session,min440s,max2000đ. tests/360PASS/3.90s. HOLD_API/GPU,chờT4.31gộp+GO,S reportreadenginevia timestamp+session/turn/seg0. Khôngchạytrướccấpquyền. T5.13đangchuẩnbịoffline, chưa40fixture. Lệnh kiểm: .venv cây chính/python -m pytest -c tests/pytest.ini tests/ -q.

## 2026-10-22T22:20:45+07:00 — T4.29 đượcGO
Lead22:20 cấpAPIriêngQA+GPU,SERVER_REV0b89d05;maincc1afa1(đốichiếucodeequaltrướcbật),audio23entrypinPASS;8770/GPUtrống. Sẽrun22case+2prelude,results bench/results/t4.29-20261022-22.json,usagebefore/after;max2000đ. T5.13xenoffline nhưngchưaviếtcode/40fixture. XongdừngđúngPTYQA,usageafter+diff,rồiHOLD.

## 2026-10-22T22:30:56+07:00 — T4.29 XONG, CẢNH BÁO TIỀN/HOLD
Bench8644exit0,launcher52318Ctrl+Cexit0/server688008dừng;ss8770trống,nvidia-smi0compute22:30:09.22ca+2prelude,logruntime0error/unplayed0;SHOPbefore75474.7305/after82315.2525=>delta6840.522đ,ledgerdelta456.371188đ. VƯỢTcaprun2000đkhôngđượcthấyqua ledger;KHÔNGthêmAPI,đãbáolead. Artifact ởcâychínhbench/results/t4.29-*.json;đangcopytrace/logsafe/read-onlyđểphântích. Khôngrerun/khôngchụpusagelạilấyđẹp. T5.13ởQAuntracked:36controllerPASS+4fixturePASS,40fixtuređãdựngnhưngchưađomodel;chưađượcreview.
