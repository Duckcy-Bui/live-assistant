# T5.84c — review chéo frontend

Ứng viên: `141c9212bb5cb8f417b89adcf30f2f8757c2dc20`, nền `7e4c3cc0e5ebc07ae2a1dc44078c8d64416e0d71`. Cherry-pick sạch trên main `daa0e091dbf39b3db665e89a9b15557a4c8e2038` thành `4e54803249d4244eefbda9addde16e5c5d6f020b`.

## Phạm vi và kiểm độc lập

- Chỉ ba file test hiện có đổi hành vi fixture: `test_session.py:122,139`, `test_memory_runtime.py:49,65`, `test_fallback_metadata.py:41,139`. Các file khác của ứng viên là tài liệu, công cụ review và bằng chứng. Không đổi code sản phẩm, tiền, GO hoặc CLI.
- So AST giữ nguyên 218 assertion trong thân test: session 94, memory 86, metadata 38. Mọi lời gọi Policy/SessionPolicy/replace trong ba file giữ nguyên.
- `draft_ready` chờ end của đúng stream hoặc lỗi generation; sau đó chờ TTS, không chờ promote. `final` bao cả on_voice_event/draft/TTS bằng outer 10s. Cleanup thu hồi waiter do helper tạo.
- ManualTimers chỉ thay nguồn timeout ở fixture nhớ/fallback không đo latency; test timing session vẫn dùng RealTimers và giữ các deadline; FakeClock TTL xác nhận/circuit không đổi.
- Bốn probe riêng kiểm: phải chờ TTS nhưng không chờ promote; lỗi generation trước end phải bị bắt; outer timeout bao cả on_voice_event; ManualTimers chưa hết hạn ở 0,99s và hết hạn ở 1,00s.

## Bằng chứng

**ĐẠT source/CPU**, không có góp ý cần sửa ứng viên.

| Lượt | Kết quả | Thời gian pytest | Audit |
|---|---|---|---|
| Thường | 787 PASS + 3194 subtest, 4 skip, 0 fail/error | 114,97s | [] |
| Cùng một core với một worker CPU | 787 PASS + 3194 subtest, 4 skip, 0 fail/error | 347,92s | [] |
| Probe độc lập | 218 assertion + 4 probe PASS | không dùng runtime | [] |

Bốn skip là lịch tích hợp dài đã có sẵn trong `test_t570_full_schedule.py`, cần `--run-l63-schedules`; không thêm skip. JUnit báo 3985 gồm 3194 subtest, không gọi đó là 3985 test độc lập. Worker CPU PID2145805 chạy cùng core11, user206,27s/system0,08s, được terminate/join (exit -15) sau khi pytest kết thúc.

Lượt tải đầu 786 PASS/1 FAIL: `GoTests::test_slot_replaced_by_other_owner_is_never_removed` báo `runner_changed_since_plan` do tôi sửa probe review trong lúc suite đang chạy. Guard ghim nguồn đã bắt đúng thay đổi; không sửa guard. Sau khi cố định nguồn: chạy riêng ca đó dưới tải PASS rồi chạy lại toàn bộ suite như bảng trên. Giữ bằng chứng lượt đầu; không tính lượt đó là PASS.

Lệnh thường: `CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m server.brain.reviews.check_t584c_offline <output-moi>`; lượt tải dùng bản controller lưu tại `t584c-frontend/cpu-controller.py.txt` (đổi ROOT/OUT sang checkout/output mới). Probe: cùng env, chạy `server/brain/reviews/check_t584c_frontend.py <output-json-moi>`.

Bằng chứng kèm ở `server/brain/reviews/t584c-frontend/`: log/JUnit nén, audit, tải CPU, probe, SHA256. Log ở `/tmp/la-frontend-t584c-*` là bản gốc lượt chạy.

## Giới hạn

Đây là source/CPU fixture. Không chạy API thật, đọc key, GPU, adb hay máy Android. Audit chỉ thuộc tiến trình pytest/probe, không tuyên bố kiểm soát hệ điều hành cho mọi tiến trình con. Chỉ lấy commit review này; ứng viên cần gộp riêng theo la-lead.
