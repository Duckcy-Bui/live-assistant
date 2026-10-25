# T5.84c lô 3 — watchdog fixture, không đổi nghiệp vụ

Nền `e0d76c99`, nhánh `la-brain-waits-lot3`. Theo census voice pin `1a9356cd` trong status cây chính. Chỉ sửa năm file test bên dưới; không đụng `test_commands`, `test_cancel_cost`, `test_observe`, `test_money_pipeline`, `test_t570_entrypoint` thuộc lô 2 frontend.

## Phạm vi

| File / dòng sau sửa | Chờ gì | Thay đổi |
|---|---|---|
| test_finish_reason.py:65,70,71,84 | usage đã được đọc; task/physical EOF/drain | watchdog 5 → FIXTURE_TIMEOUT_S=10; engine/provider vẫn ManualTimers |
| test_t4100_review.py:45,53,66 | TTS vào hàng; watchdog brain kết thúc; session_stop | watchdog 5 → 10; các mốc giả 4/15,9/16,01 và deadline nghiệp vụ giữ |
| test_observe_cursor.py:38 | provider entered trước thay frame | watchdog 1 → 10; ManualTimers/FakeClock cũ giữ |
| test_tts_request_metadata.py:54 | Event báo hedge bị hoãn do bucket | watchdog 5 → 10; vẫn kiểm chưa có row trước promote và tiền/bucket sau |
| test_t570_stop.py:44,77,101,103 | watcher pipe EOF, process giả started/EOF/finish | watchdog async/thread 2 hoặc 5 → 10; vẫn giữ chưa thoát trước finish, cleanup/slot/tiền |

Các lệnh đã chờ Event/task, không cần thêm sleep hay đổi nhịp fake. 10 giây là watchdog chống fixture treo dưới tải, không phải SLA: không đổi clock/deadline/hedge, dữ liệu giả, ledger, bộ hẹn giờ sản phẩm hay chính sách tiền. Không tuyên bố toàn census đã hết flake.

## Bằng chứng

Checker [check_waits_lot3.py](check_waits_lot3.py) chuẩn hóa đúng import watchdog và 13 literal guard rồi so toàn AST với nền: **108 assertion và mọi logic còn lại nguyên**. Không chỉ so số lượng assertion. Probe CPU gọi helper cursor thật bằng Event/Future giả: frame chỉ đổi sau entered; thiếu entered vẫn bị watchdog chặn. Không provider/model/kho thật trong probe.

| Kiểm | Kết quả | Thời gian |
|---|---|---|
| Năm file tập trung | 26 PASS + 31 subtest | 1,83 s |
| Toàn brain thường | 787 PASS, 4 SKIP, 3194 subtest | 142,02 s |
| Toàn brain, một vòng tính CPU ghim cùng lõi 0 | 787 PASS, 4 SKIP, 3194 subtest | 275,19 s |

Audit key/data thật/socket trong tiến trình pytest và probe đều `[]`; không bao gồm subprocess Git. Bốn skip là lịch dài opt-in hiện hành, không thêm skip. Máy dùng chung: lượt thường không thêm tải chủ động, không khẳng định cả máy rảnh. Tiến trình tải riêng đã terminate/wait, `load_reaped=true`; không test owned còn chạy.

[Manifest/SHA](waits-lot3/manifest.json), log/JUnit nén, audit, source-probe và controller tải nằm trong cùng thư mục.

```bash
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python server/brain/reviews/check_waits_lot3.py /tmp/lot3-source-new.json
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python server/brain/reviews/check_t584c_offline.py /tmp/lot3-normal-new server/brain
```

Kết luận: **ĐẠT ở mức source/CPU của lô 3**, chờ review chéo. Không API/GPU/adb/model/key thật, không gộp main. Các file census còn lại và năm file lô 2 không được sửa trong commit này.
