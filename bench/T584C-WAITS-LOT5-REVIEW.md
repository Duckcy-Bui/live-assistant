# Review lô 5 — chờ fixture brain

Ứng viên `91a55f086922b0bb973c3486159582d710ab2166` + helper `3326411f86fb489ebd93ae5353705c616696de87`, nền `2ba116c993235b0201458caf37318e11ad914e0e`. **ĐẠT phần sửa source/helper; hai suite QA chưa đồng thời xanh vì một ca hedge không đổi bị timeout.** Lượt tải bắt đầu trước quy tắc load mới, không đủ điều kiện dùng làm lượt tải theo quy tắc đó. Không thay lỗi bằng lần chạy lại.

## Rà độc lập

- Năm file test giữ nguyên **326 method assertion/fail và 1 câu Python `assert`**, gồm cả đối số, số lần xuất hiện và biểu thức. Mọi lời gọi `Policy`, `SessionPolicy`, `replace` trong năm file giữ nguyên AST.
- `test_after_text_deadline.py`, `test_fallback.py`, `test_t570_full_schedule.py` chỉ thêm chú thích; toàn AST giống nền. Poll 1 ms vẫn nhường CPU cho worker/queue; không đổi lịch dài opt-in, outer 30/10/180 s hoặc timeout nghiệp vụ.
- `test_runtime.py:84`: dùng `ManualTimers`, chờ primary đã vào provider và hedge timer 40 ms đã đăng ký rồi tiến 41 ms/chờ hai active trước cancel. Giữ kiểm unknown 40 → 0, tổng `.975`, không giao chữ, cả hai request đóng. Barrier lỗi vẫn cancel/gather; không thay provider pause 10 s hoặc policy 40/200/400 ms.
- `test_runtime.py:182–211`: tín hiệu `HangingStream.reading` chỉ tới sau ping, trước chờ byte; cancel khi đã tới trạng thái đó, cuối cùng gather/đóng generator. Giữ kiểm hủy và stream đóng.
- `test_session.py:252–270`: chờ chính watcher âm đầu hoàn tất; vẫn kiểm speech bị hủy, notice timeout, provider/drain và ledger. Không nới `final_audio_timeout` 30 ms.
- `test_session.py:271–302`: đồng hồ cố định chờ đăng ký hạn 400 ms, tiến 100 ms, promote rồi tiến 301 ms. Hạn gốc phải hết, hạn bị reset thành 500 ms chưa hết. Giữ kiểm lỗi `first_text_timeout`, một lời gọi và unknown 5; teardown/release giữ nguyên.
- Diff không đổi production, ledger, fixture policy, nhịp byte provider, skip hay assertion nghiệp vụ. 16 file ngoài lô không bị sửa.

## Helper phản ví dụ

Checker gốc `91a55f08` lần QA đầu báo `AssertionError: []` tại `check_waits_lot5.py:59`: watchdog probe 1 s hết trước hai bước tiến đồng hồ. Đây là lỗi của helper chẩn đoán dưới tải, không phải bằng chứng reset hạn đã được bắt. Ghi quan sát tool output trong `initial-checker-note.json`; lần đầu không lưu stderr thành file, không nhận đây là raw log.

QA chạy bản sao **chỉ đổi watchdog probe 1 → 10 s trong RAM**, giữ nguyên assertion, hạn 400/500 ms và bước 100/301 ms. Bản đúng PASS, giả lập reset bị watchdog chặn; cả hai đều thực sự đi qua `.1/.301` (10,421 s tổng). Commit helper `3326411f` đúng một thay đổi source đó; SHA thân hàm trùng bản QA đã thực thi; năm file test nguyên byte so `91a55f08`. Không sửa worktree peer hoặc nguồn đang được full suite ghim. Không chạy lại hai suite chỉ vì helper đổi.

## CPU QA

Checkout detached `/tmp/ql5` ghim `91a55f08`; controller `run_waits_lot5.py` và audit `check_t584c_offline.py` đã có trước khi chạy. Một lượt thường, một lượt cùng hai worker số học chia sẻ 4 CPU với pytest. `CUDA_VISIBLE_DEVICES=`/`PYTHONDONTWRITEBYTECODE=1`; audit chặn key/data thật/socket trong tiến trình pytest. Không khẳng định audit toàn máy hoặc tiến trình khác.

| Lượt QA | Kết quả | Thời gian pytest |
|---|---|---|
| Thường, không CPU hog do QA tạo | **786 PASS / 1 FAIL / 4 SKIP / 3194 subtest PASS** | 166,04 s |
| Tải hai worker / 4 CPU | **787 PASS / 4 SKIP / 3194 subtest PASS** | 142,00 s |

Cả hai audit `blocked_attempts=[]`. Bốn skip lịch dài đã có từ nền, không thêm skip. Controller exit1 phản ánh đúng lượt thường có FAIL. Hai worker sống hết lượt tải, dùng CPU 142,37/142,30 s, terminate/wait exit0, không forced kill; mọi tiến trình QA đã thoát.

Quy tắc mới của lead (chỉ CPU hog khi `uptime` load1 <4 và một agent tại một lúc) tới khi lượt tải đã hoàn tất. Mẫu `/proc/loadavg` đầu quan sát 14:34:16 là **7,59/7,13/5,65**, cuối 14:36:28 là **5,17/6,53/5,63**; không có mẫu `uptime` trước khi suite bắt đầu. Kiểm `uptime` sau tin mới 14:36:46: **5,09/6,40/5,61**. Không suy có slot độc quyền hoặc load đầu <4 từ lượt này; **không gọi lượt này đạt cổng tải mới, không mở lại CPU hog**. Ghi nguyên kết quả như bằng chứng bổ sung trước quy tắc; lượt thường không bị giới hạn bởi quy tắc đó.

Lượt thường ghi một FAIL tại **`server/brain/test_runtime.py:72–74`**, `RuntimeTests.test_hedge_winner_loser_closed_and_estimated` (method nguyên byte so nền): `ProviderError: total_turn_timeout`, policy thật của fixture tổng 400 ms (`:51–52`), log pump mất 147 ms. Chưa xác định toàn bộ khoảng trễ từ traceback; không quy lỗi cho SQLite, tiền hoặc thay đổi lô5. Còn phụ thuộc wall ở ca này; đề nghị owner tách admission/timer/provider bằng sự kiện + clock giả, giữ nguyên phép kiểm winner/loser/cost. Không sửa deadline/assertion để chạy xanh, không rerun full để xóa lỗi. Hai suite không phải số đo latency sản phẩm hay chứng minh toàn repo hết flake.

Evidence/probe QA: `bench/results/brain-waits-lot5/`, `tests/fixtures/brain-waits-lot5/`. Không API/GET, key thật, GPU, adb, model/loa, merge/push hay sửa peer.
