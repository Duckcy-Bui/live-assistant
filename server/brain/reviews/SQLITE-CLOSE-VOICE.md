# Đóng kết nối SQLite rõ ràng

Làm thay cho la-brain theo giao việc của lead ngày 25/10/2026. Nhánh `la-voice-sqlite-close` từ main `62d1e604bf96fe3eb63feacbde53e560402e03a2`; đối chiếu chẩn đoán QA `173b98eaf9ca30fb08e4de4280b44c1f156aa150`.

## Phạm vi

- `server/brain/t540_guards.py:25` và `server/brain/t570_entrypoint.py:57`: bọc `sqlite3.connect(...)` bằng `contextlib.closing`, đóng ngay sau khi đọc xong hoặc khi phát sinh lỗi. Giữ nguyên `path.resolve().as_uri() + '?mode=ro'`, `uri=True`, câu SQL, cách đếm reserved mọi ngày và phép tính tiền còn lại.
- `server/brain/test_observe_budget.py:152`: dùng `with closing(sqlite3.connect(legacy)) as conn, conn:`. Context `conn` bên trong vẫn commit/rollback trước khi context ngoài đóng connection. Kiểm tra connection đã đóng trước khi `BudgetLedger` mở DB legacy, giữ hai assertion quỹ/cửa sổ giờ cũ.
- Rà 73 file Python sản phẩm ở gốc `server/brain` bằng AST, nhận cả alias import SQLite/connect. Chỉ có bốn điểm mở kết nối: hai chỗ sửa trên; `ledger.py:47` và `recost_cancelled.py:72` đã có `finally: conn.close()` nên giữ nguyên. Các caller dùng `ledger._connect()` đã nhận vòng đời đóng từ contextmanager đó.

`sqlite-close-voice/source-audit.json` ghi bốn điểm mở, hash 71 file sản phẩm còn lại không đổi byte so với nền. Hai module sản phẩm đã sửa khớp toàn AST nền sau khi bỏ đúng một import `closing` và một wrapper `closing(...)` mỗi module. Không thay ledger/accounting, giá, caps, exposure, commit/rollback ledger, timeout hoặc retry.

## Hồi quy

`server/brain/test_sqlite_connection_lifetime.py` dùng SQLite thật trong thư mục tạm và subclass connection đếm `close`, mock constructor để kiểm nguyên URI/kwargs. Sau lời gọi còn giữ reference connection và thử SQL để chứng minh nó đã đóng, không dựa vào GC.

Mỗi reader có sáu ca: đọc thành công (reserved qua ngày, cả estimated/unknown, Decimal chính xác); lỗi ở query đầu; lỗi ở query sau; callback `day` lỗi; số tiền không đổi được sang Decimal; DB RO không tồn tại không được tạo file. Đường lỗi kiểm exception gốc được truyền ra; các connection đã mở phải close đúng một lần. Teardown đóng trực tiếp cả khi chạy bản cũ đỏ.

- Trước sửa sản phẩm: **10 FAIL, 2 PASS / 14,41s**. Cả mười đường đã mở connection đều có `close_calls=0`; hai ca DB không tồn tại vẫn PASS. Giữ nguyên stdout/JUnit đỏ.
- Sau sửa: **23 PASS / 7,47s**, gồm 12 ca mới và 11 ca observe budget, có fixture legacy đã commit và đóng.

## Sáu bộ CPU

Mã đã chạy: `4745fda9ef4f346118be7803cab8bfb9b7e1919a`. Mỗi bộ đúng một lượt, không retry; runner đã thoát exit 0.

| Bộ | Kết quả | Thời gian pytest |
|---|---|---:|
| brain | 799 PASS, 4 SKIP, 3.194 subtest PASS | 154,57s |
| app | 191 PASS | 68,11s |
| voice | 670 PASS, 4 GPU deselected | 138,72s |
| tests | 800 PASS, 81 subtest PASS | 37,58s |
| ops | 105 PASS, 27 subtest PASS | 0,30s |
| android-tools | 150 PASS, 22 subtest PASS | 5,30s |

Cả sáu exit 0, không FAIL/ERROR; audit `blocked_attempts=[]` từng bộ. Bốn SKIP brain là lịch fake dài 69/Q7/Q8/Q11 chưa opt-in `--run-l63-schedules`; không tính chúng PASS. Mười hai ca hồi quy mới nằm trong số PASS brain. Đối chiếu số lỗi JUnit, summary và SHA source sau lượt đều đạt.

Lệnh tái lập khi được giao CPU (đường kết quả phải chưa tồn tại):

```bash
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 \
  /home/duckcy/work/live-assistant/.venv/bin/python \
  server/brain/reviews/sqlite_close_voice_runner.py /tmp/sqlite-close-new-run
```

Runner ghim revision, chạy tuần tự brain/app/voice/tests/ops/android-tools, giữ stdout, JUnit và summary. `CUDA_VISIBLE_DEVICES=''`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`; bỏ GPU/live_api. Guard kế thừa fixture QA `cpu-repeat-54a9dda`, chặn đọc key/kho chính, kết nối ra ngoài và adb thật ở process pytest; cho phép IPC loopback phục vụ fixture. Bỏ node logger để tránh xung đột các test mock `Path.open`. Audit không tự kế thừa sang subprocess; không coi nó là sandbox của mọi process con.

Đây là sáu lượt thường, không tạo CPU hog hoặc nhận là lượt có tải. Đã nhận quy tắc mới của lead trong lúc chạy: lần có CPU hog tiếp theo phải có load average 1 phút từ `uptime` < 4, chỉ một agent chạy, ghi load đầu/cuối. Việc SQLite này không mở lượt có tải.

Đây là kiểm CPU/fixture, có Silero/Piper CPU và máy chủ loopback giả của bộ kiểm; không dùng GPU, Whisper/VieNeu thật, API shop/LLM, key thật, adb, thiết bị hoặc âm owner. Không phải nghiệm thu runtime.

## Giới hạn

Đây là sửa vòng đời handle mà QA tìm được. Chẩn đoán lỗi `database is locked` trước đó vẫn là **không tái hiện, chưa xác định holder**; không gọi thay đổi này là đã sửa nguyên nhân khóa. Không gộp main hoặc push.

Bằng chứng tại `sqlite-close-voice/`: stdout/JUnit nén gzip giữ nguyên bytes, `raw-bytes.json` ghim SHA trước nén; summary/command/source audit và manifest `SHA256.json` SHA256 **c170ba86496f68728c0117c9c0d5d604c4548eef6a024b885e1c6a13e76508f6**. Đã readback toàn manifest và giải nén đối chiếu từng SHA raw.
