# Bàn giao la-qa

Cập nhật: 2026-10-22T20:43:21+07:00

## T4.12 đang làm
- Đã nhận bench/live_selftest.py từ lead, merge mainfe36c3a. Code ở worktree la-qa, điều phối ở cây chính.
- Cập nhật PRE-08/các cap mặc định của test_brain_budget theo L-27 40đ. Ca cạnh tranh đổi24+24>40; unknown33 rồi8>40; cancel giữ14 rồi27>40. Các cap test đặt tường minh40, không còn ngầm20.
- Thêm ca actual SpeechStream + TurnBudgetGate40: LLMunknown32, TTS10.5 bị từ chối prefetch; promote phải giữ một câu, một call TTS và phí42.5. Trên main cũ test RED đúng lỗi completedTrue/played0; voice đã xác nhận PASS trên nhánh9a1d4e5, chờ lead gộp.
- Selftest mới có parseplan fixture-only; snapshot ledger read-only ở cây chính; checkpoint sau mỗi lượt; per-case deadline; dừng khi timeout để không trộn lượt; kiểm trần ngày20000 và giới hạn run2000 giữa lượt; tắt tasks trước rời WS. Piper chạy thread để mic20ms/gói không bị chặn.
- Thống kê theo key/silence p50 median/p90 nearest-rank, missing timing giữ riêng; failed_segs đếm mất câu, không dùng total-played để suy mất; metadata thiếu=>null. Đếm fallback notice, deferred riêng; ghi ledger trước/sau từng lượt và toànrun. Không ghi roundtrip0 giả; giữnull/playback_simulated=true.
- 5 unit test bench mới PASS offline; không WS/GPU/Piper/API. Chưa chạy live, chưa bật8770.

## Chờ / bước tiếp
- Chờ lead gộp T4.10 voice và T4.11 brain ec801af; không merge WIP.
- Sau merge chạy regression và bộ QA bằng venv chung. Chốt lệnh16 lượt(8key8silence), xin lead xác nhận slot GPU/server8770 trước khi bật. API live16lượt đã được giao nhưng server/GPU cần lead cho phép theo tin20:35.
- Voice có metadata deferred/failed_segs; brain T4.11 đã forward4field total/played/deferred/failed_segs. Main chưa gộp thì không gọi live để tránh đo bản cũ.

## T4.4 đã xong
c8f3037 được lead gộp main64e996d; tests124pass trênmain. Report cũ t4.4-main-e524d8f-final.json215pass, khôngskip; chưa nghiệm thu hardware/owner. Watchdog81b4800 đã cherry-pickec3367e, timer chạy bản đó.

## Lệnh offline
```bash
/home/duckcy/work/live-assistant/.venv/bin/python -m pytest -c tests/pytest.ini tests/test_live_selftest.py tests/integration/test_brain_budget.py -q
/home/duckcy/work/live-assistant/.venv/bin/python -I bench/live_selftest.py --help
```

## Cập nhật 2026-10-22T20:47:51+07:00
- Commit a948caf + db83c59 trên la-qa. Đã merge main T4.11 ec801af (main1e81a29). 131 test PASS, 2 parametrized regression RED/pending voice T4.10. Cap40 sửa đủ cả3ca cũ, tường minh cap40.
- Regression second_revision: reserve17.7896875+10.5 lọt40; LLM1settle7.26375; TTS1unknown10.5 + LLM2unknown17.7896875 =>35.5534375; TTS2phảihoãn. Ca full_reserved32 cũng giữ nguyên.
- 7test công cụ selftest PASS, gồm p50/p90, failed_segs không nhầm thiếuACK, ledgerROmissing khôngtạoDB, capngày chặntrướcWS, khôngghidèreportcũ, ratekhác24k.
- bench/T4.12-PLAN.md chứa lệnh16lượt và startup chínhxác. Đã xin lead cấp slotGPU/8770 sau khi gộpT4.10, chưa được xácnhận, KHÔNG tựbật. Cổng8770 đangtrống lầnkiểm20:45.
- Đang chờ T4.10 và slot. Chưa API/GPU/server mới, baselineledger327.24614/unknown68.39664.

## GIỮ theo lead — 2026-10-22T20:49:25+07:00
Bench db83c59/a1ac26c đã được lead review. Thứ tự main: T4.10 rồi nhánhQA để không đỏCI. Chờ đúng tin **GO GPU**, SERVER_REV là hashmain trongtinđó. Hiện la-voice giữ8770/GPU(pid446468); KHÔNG bật thêm/không dừng tiếntrìnhvoice. SauGO mới chạy launcher cây chính --no-browser; xongCtrl+C terminalQA, kiểm8770trống/GPUvề0 rồi báo. Prompt T4.15 main1adceb5 đãmerge. ChưaliveAPI, khôngsửamãđãreview tronglúcgiữ.

## Chờ tín hiệu tiếp tục — 2026-10-22T20:53:56+07:00
Giữ nguyên mã đã review, HEAD QA a1ac26c. Chưa nhận **GO GPU**, chưa bật8770, chưa chạy16lượt/API. T4.12 chưa hoàn thành phầnlive. Lead sẽ gộpT4.10 rồiQA và gửi hashSERVER_REV; khi nhận mới chạy launcher từcâychính, saukếtthúcCtrl+CterminalQA/kiểm8770vàGPU. Đã đọc tiếnđộla-voice20:52: owner cònhoànthiệnđiềukhiểnlượt; khôngcanthiệp.

## GO GPU — 2026-10-22T20:58:35+07:00
Lead đã cấp GO GPU20:58, SERVER_REV=b514192. Đã kiểm8770trống/GPUkhôngprocess; được bật đúng launcher từ cây chính và chạy16lượt baseline trướcL29. XongCtrl+C đúngsessionQA, kiểm8770vàGPUrồibáo. Không sửa config hay thiếtbị.

## Runtime đang hoạt động
2026-10-22T21:04:26+07:00: baseline đang 13/16, chi tăng 497.27đ; server472575 trongPTY75332, benchPTY31341. N01:key turn5 không audio/L25cancel, total3played0failed_segs[]; đã báo lead. Không sửa code/config trongrun.

## Baseline kết thúc — 2026-10-22T21:07:34+07:00
Bench16/16xong, PTY31341exit0. LauncherPTY75332Ctrl+C/exit0 lúc21:06:19; ss8770trống, nvidia-smi query-compute-apps rỗng. Không cònserver/GPUcủaQA. Báo cáo baseline t4.12-selftest-20261022-16.json, meta t4.12-baseline-runtime.json. Key6436/11047ms, silence3143/6267ms (7/8 timingmỗimode); N01key3câukhôngaudio/L25, G02silence-18ms rawinvalid. deferred0/fallback7; tiền546.60346→1087.7312225đ, unknown87.96372→259.3961825đ.
Lead báo cópytestGPUtranhchấp81s kếtthúctrước21:05:33; đangxinexactwindow đểgắnnhãn, giữrawkhôngrerun. Lead sẽcấpGPUvoice tựtestL29 trước; QAchuẩnbịplan≥30lượt/10phút trộnkey/silence+2nghĩkỹ, CHỜ GO GPUlầnsau.

## L-31 HOLD — 2026-10-22T21:23:17+07:00
DỪNG mọi API thật, kể cả LLM/TTS/thửnghiệm/đốisoát. QA chỉ offline/fake; khôngserver/GPU từ21:06:19. Plan32 đanghoãn tới leadcho phépAPIlại + T4.19/L30(góicuối20ms) + T4.20(bỏGemini) gộp + GO GPUmới. Ledgerbaseline1087.7312225đkhôngphảiusage shopđãđốisoát vìGeminihuỷcóthể1911–3822đ/lần. KhôngtựgọiAPIkiểmgiá.
