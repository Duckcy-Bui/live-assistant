# Lô 2 watchdog test brain — làm thay cho la-brain

Các guard fixture1–3s dễ hết hạn dưới tải dù công việc đang tiến triển. Lô này chờ completion/Event bằng watchdog10s chung; đóng SSE đợi tín hiệu thật thay vì poll100×1ms.

Nền main `ed66f9a68791806069065f2bed69b677bdc9a919`. Source gồm **e2960a9528fe7c71193572b8c3013448123ba9cf + 8d5c9f5cc4b7b499cd2568954574ee37577aa2ca**, cần lấy cả hai; chỉ đúng5file test. Probe riêng **13c9349f71a14aac17dab9a60496e02ceb291e87**; full tại HEAD probe này, sourceSHA kèm bằng chứng. Mọi commit ghi làm thay cho la-brain.

| File test | Guard≤3s trước sửa | Vị trí/hành vi |
|---|---:|---|
| test_cancel_cost.py | 6 | :30/:39 signal closed_event sau closed=True; :52/:69 guard drain/begin; :158 chờ closeEvent thay poll |
| test_commands.py | 7 | :98/:110/:404 command/drain/App.final có outer10s bao handler/task/TTS; command bao cả speech_start |
| test_observe.py | 6 | :267/:282/:338/:359/:430/:449 guard Event/task dùng FIXTURE_TIMEOUT_S |
| test_money_pipeline.py | 3 | :107/:115/:125 chờ SSE/TTS started |
| test_t570_entrypoint.py | 3 | :45/:55/:61 guard MemorySocket accept/recv/disconnect |

Tổng25guard +1poll. Lựa chọn theo census voice: ba file có nhiều guard nhất và hai file đồng hạng3. Giữ nhịp fake byte10ms, sleep20ms kiểm âm tính hedge, Policy/SessionPolicy/ObservePolicy, clock và ManualTimers.advance. Không dùng ManualTimers toàn bộ vì các test deadline/hedge cần timer nghiệp vụ hiện tại. Không sửa5file lô3 của brain.

## Bảo toàn và probe

Probe `server/brain/reviews/check_waits_lot2_frontend.py` xác nhận84test body/445assertion giữ (56/130/112/36/111 theo thứ tự bảng), chỉ canonicalize guard và đúng poll được thay. Helper command/drain/final giữ thứ tự các thao tác khi bỏ wrapper/shield để so AST; ControlledSSE chỉ thêm closeSignal; MemorySocket chỉ đổi watchdog. So Policy và mọi sleep khác nguyên.

Sáu probe Future/Event đạt: drain chờ control→draft→TTS; lỗi control đã xong phải ném ra; outer drain bắt TTS treo và không huỷ Future; outer command bao cả speech_start lẫn final; outer App.final bao emit. Probe không tạo engine/store/session; audit[] của tiến trình probe.

## Kiểm

Focused5file:84PASS+114sub/39,45s. Sau khi mở outer command bao cả speech_start, kiểm lại23ca command:23PASS+70sub/1,43s. Nhóm23lặp trong84, không cộng thành107unique. Audit[] cả hai.

| Lượt frontend | Kết quả | Thời gian pytest | Audit |
|---|---|---|---|
| Brain thường | 787 PASS +3194 subtest, 4 SKIP, 0 fail/error | 213,91s | [] |
| Brain cùng core11 với một worker CPU | 787 PASS +3194 subtest, 4 SKIP, 0 fail/error | 558,64s | [] |

Worker PID2331011 READY trước pytest, user171.63s/system0.07s; terminate/wait exit-15 sau suite. Bốn skip là lịch tích hợp opt-in đã có, không thêm skip. JUnit3985 gồm3194subtest, không gọi là3985test độc lập. Máy dùng chung có thể có tải khác trong lượt thường.

Lệnh chuẩn: `CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m server.brain.reviews.check_t584c_offline <output-moi>`. PYTHONPATH không đặt. Controller tải kèm bằng chứng (đổi ROOT/OUT cho checkout/output mới), worker báo READY trước pytest và được thu hồi sau. Probe: cùng env, chạy `server/brain/reviews/check_waits_lot2_frontend.py <json-moi>`.

Bằng chứng/SHA ở `server/brain/reviews/brain-waits-lot2/`. Đây là source/CPU fixture; chưa runtime/thiết bị/API/GO. Audit chỉ thuộc tiến trình pytest/probe, không bao mọi subprocess hay thay sandbox hệ điều hành. Không đổi sản phẩm/tiền/GO, không API thật/key/GPU/adb/tự merge/push.
