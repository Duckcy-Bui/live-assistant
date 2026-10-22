# Bàn giao la-qa

Cập nhật: 2026-10-22T19:44:59+07:00

- Đang T4.4 + T2.5b; đã merge main tới e69c704; source QA mới chưa commit (sắp WIP trước 30 phút).
- Quyết định mới L-17..22: silence5s, STT450ms, prepare>=700ms/chữ đổi, revision<=2attempt, session<=2LLM, turn<=4draft + final, prep<=20đ; no audio trước final, dropped vẫn tính tiền. L-18 duyệt ngưỡng; G3 heavy<=10s.
- bench/timing.py tính perceived=playback_start-turn_final+device_roundtrip theo L21; báo thêm playback-speech_end+roundtrip. Calibration thiết bị/điều kiện phải khớp; thiếu roundtrip thì cần cả input/output browser estimates; thiếu dữ liệu giữ null, không coi đạt. Test QA 99 pass.
- bench/calibration/ trang click cùng AudioContext, nguồn giữ RAM, không đổi thiết bị; nút fake không mic/loa. 6 test DSP pass. Chưa kiểm trang: browser plugin setup báo iab unavailable, đã theo troubleshooting; không dùng browser khác thay thế. Chưa mic/loa thật.
- .venv đã cài deps server/app, bộ server/app/tests ở bản gộp trước L17: 39 pass/10,60s, localhost fake voice/brain, khôngAPI. Có lỗi collection pytest QA lấn owner thiếunumpy sau merge; đã cấu hình norecursedirs server/ops và chạy lại QA99pass.
- Đã nhắn frontend timing/ping/unchanged, voice click (đồng ý đo trongbrowser; AECoff/inlatencyunknown), brain testpromote/discard/cost. Brain đang AsyncProvider/BrainEngine/BudgetLedger + orchestrator chưacommit; báo sẽ gửi API để QA test thật.
- Tiếp: updateplan L21/L22, mockreport + WIPcommit; rerun appfake trực tiếpmain; khi runtimecommitmerge thì viết/runtest integration thật, không dùng toy runtime làm proof.
- Commands: `.venv/bin/python -m pytest -c tests/pytest.ini`; `node --test bench/calibration/dsp.test.mjs`; `.venv/bin/python -m pytest server/app/tests -q`.
- Ownership tests/bench/watchdog la-qa; coordmain absolute; khôngkey/API/thiếtbịâmthanh/w1:pN/w2.

- Cập nhật mới: WIP QA `6a4b9dc` đã commit; merge `6eaad44` la-brain vào la-qa để chạy runtime/ledger injectable thật, không gọiAPI. 99QA+6DSP pass; 39WSfake trực tiếp main (10,59s). Đang thêm kiểm L22 TurnBudgetGate; chờ BrainSession promote/discard. Backend Browser iab khôngcó, chưatestHTML/thiếtbị thật.
