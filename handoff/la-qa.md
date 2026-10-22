# Bàn giao la-qa

Cập nhật: 2026-10-22T20:19:29+07:00

## Trạng thái
T4.4 đã hoàn thiện phần QA và chuyển review. Hash bàn giao **c8f3037** trên nhánh la-qa; working tree sạch. Đã merge main tới **e524d8f**, gồm T4.1/L-26, adapter app/JPEG1280 và voice. L-23 đã thỏa; không merge thêm WIP của agent khác.

## Thay đổi và bằng chứng
- Bộ đo L-21: playback_start_ms − turn_final_ms + device_roundtrip_ms; ghi thêm số từ speech_end_ms. Giữ riêng output_latency_ms, không cộng hai lần, thiếu input/roundtrip không tự thay 0. Chỉ dùng mốc đã quy về clock server.
- Click bench cùng AudioContext cho click/AudioWorklet, PCM chỉ RAM, không upload. Tắt AEC/NS/AGC khi đo và ghi điều kiện. Không gán click roundtrip thành riêng output latency. DSP6pass; chưa kiểm trang/thiết bị vì Browser iab unavailable.
- 8 ca tests/integration/test_app_brain.py kiểm AppSession + BrainSession + Engine + AsyncProvider + Ledger thật qua HTTP MockTransport, voice/page giả: cache xác nhận qua tuổi 5s, promote không gọi lại LLM, không phát trước final; missing/wrong seq/timeout bỏ ảnh + notice; resume hủy wait trước HTTP/tiền; pause không xin ảnh; phí bản bị bỏ giữ nguyên, final chỉ tính một lần; clock app đi vào bench.
- tests/integration/test_brain_budget.py: trần20đ chung LLM/TTS, unknown không refund, trần ngày sau promote, HTTP401 không hedge, stream aclose khi hủy. Ca truncated1attempt tắt hedge riêng; owner runtime có test hedge/loser.
- Runner có --qa-root để dùng QA chưa gộp với runtime main. Assert module server import thuộc root được kiểm; ghi riêng HEAD QA/main, dirty flag, executable/version, tree app/brain/voice/config/profiles, failed case ID không payload. TMPDIR nằm trong project, Python test chặn key thật/socket ngoài loopback.
- Report **bench/results/t4.4-main-e524d8f-final.json**: QA124 + app50 + engine11 + session15 + config7 + adapter2 + DSP6 = **215 PASS, không skip**; source_stable=true, main source clean và các tree không đổi.
- Dùng venv chung có sẵn. App50 gồm VAD Silero CPU trên fixture + voice/brain thật; STT scripted, TTS/LLM/provider/page giả. Không micro/loa/API thật.

## Điểm cần biết
- Giữ report main5068ac0 có app49pass/1fail; runner cũ không giữ ID lỗi. Chạy lại app trên main e524d8f50/50 và detached5068ac050/50; lỗi lịch sử không tái hiện, nguyên nhân chưa rõ. Không xóa/đổi report lỗi thành PASS. Report recheck đã commit.
- Scratch chỉ đọc do QA tạo: /home/duckcy/work/live-assistant/.worktrees/qa-recheck-5068ac0, detached5068ac0; không chứa nhánh WIP.
- G2-01..05 vẫn UNRUN/UNASSESSED: chưa browser/portal/con trỏ thật, chưa click loa/micro, chưa phiên owner10phút, chưa chất lượng model/Whisper giọng thật, chưa đối soát usage shop. T4.6 tiếp tục các phần này. API bổ sung **0đ**, không đọc key, không đổi thiết bị, không đụng w1:pN/w2.

## Lệnh tái hiện
```bash
/home/duckcy/work/live-assistant/.venv/bin/python -m bench.run_g2_checks --root /home/duckcy/work/live-assistant --qa-root /home/duckcy/work/live-assistant/.worktrees/la-qa --output bench/results/t4.4-review-rerun.json
.venv/bin/python -m pytest -c tests/pytest.ini tests -q
node --test bench/calibration/dsp.test.mjs
```
Sau khi lead gộp QA, --qa-root có thể bỏ để toàn bộ lấy từ cây chính. Không tự bật thêm timer/dịch vụ/API.

## Commit liên quan
- dc1f8dd: tích hợp app/brain + L21/L26 và report main40efb13.
- 9e9a6a3: runner venv chung, metadata nguồn, report lỗi lịch sử.
- c8f3037: report215pass và tài liệu chốt.
- Watchdog81b4800 đã được lead cherry-pick ec3367e; timer chạy bản đó, 76 test main đã được lead xác nhận. Các task T1.6/T0.2/T0.2b/T2.5 đã bàn giao trước.
