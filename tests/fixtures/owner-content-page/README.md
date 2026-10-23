# T5.83 → reader T5.81: JSON hàm trang thật, hội thoại giả

Theo giao việc lead16:15 ngày23/10/2026. Producer là **`taoTheG2().banChep()` trong `web/g2-card.js` thật**
ở main **f0411b1f3364c29f5f32dd06a0c481207820ec21** (module SHA256
`204cbf1bee3524d1795c1c8228077944fb36f0f717f06e52bb5d84d07d2a51ed`). Không viết hàm xuất khác để giả dạng.
`JSON.stringify(banChep(), null, 2)` đúng cách nút Chép hội thoại(JSON) serialize, không thêm newline.

**Hội thoại, ACK máy chủ, marker và turn-log là dữ liệu giả tự tạo**. Chạy unit Node, không mở trình duyệt,
DOM/clipboard/server/WS/micro/loa/GPU, không API. Đây là kiểm format/hàm xuất→reader, chưa phải chủ dự án
đã dán clipboard hoặc trang/app thật truyền marker đúng qua socket; không thay smoke của frontend.

## Nguồn fixture

- `page-export.json`: **5 lượt/9 message**, được Node gọi hàm trang và ghi nguyên JSON; schema_version1,
  mỗi message đúng `{session_id,turn,role,text,acceptance}`; acceptance6 khoá hoặc null.
- `turns.jsonl`: companion T5.50 v1 **giả**, chứa acceptance và cờ ngắt/thiếu câu để đối chiếu; không có text.
- `provenance.json`: pin module/commit producer, SID/run, số lượt, giới hạn unit; `browser_executed=false`.
- `SHA256SUMS`: ghim ba nguồn trên; Node mặc định chỉ kiểm byte/hash, không sửa fixture.
- `reader-result.json`: ảnh kết quả metadata từ reader đã chạy, ghim SHA producer/consumer/nguồn;
  không chứa text câu hỏi/lời đáp. Test Python đối chiếu lại với kết quả hiện tại, không tự ghi đè ảnh này.

| SID `s_page_export_fixture`, run `g2-page-export-fixture` | Đầu vào từ hàm trang | Kết quả reader mặc định |
|---|---|---|
| turn4 / R1-A | hai lần cập nhật user, giữ final cuối; assistant_done đầy đủ | NEEDS_REVIEW, đúng marker/SID/turn, chưa tự chấm nghĩa |
| turn5 / R1-B | assistant_done bị nói chen, giữ nguyên `Đầu tiên bạn cần kiểm tra...` | NEEDS_REVIEW; human answer_complete=false vẫn chờ, không viết nốt |
| turn6 / UNMARKED | đã clear ACK, hỏi ngoài thẻ; acceptance=null | UNMARKED, không thừa kế R1-B, không tự FAIL/cộng30 |
| turn7 / auxiliary cancel | lượt phụ bị Hủy, kind=auxiliary, card_id=null | AUXILIARY_UNASSESSED, không dùng rubric30 thẻ |
| turn8 / R1-C | done thiếu text, chỉ có user; không lấy chữ đã stream | missing_answer, NEEDS_REVIEW, không tạo lời đáp |

Reader nhận **5 record**, **3 NEEDS_REVIEW / 27 UNRUN** trong bảng30 thẻ, **1 unmarked_exchanges** và
**1 auxiliary cancel** riêng. `summary.UNMARKED=0` đếm thẻ **đã biết mã**, không phải số lượt vô danh;
xem `unmarked_exchanges` để không hiểu nhầm. PASS=FAIL=0, acceptance=unassessed.
Test quyết định thủ công giả chỉ cho phép PASS1 khi ghim SHA và xác nhận nghĩa/setup/câu đủ;
đó không phải điểm nghiệm thu. Marker log đến muộn khác nhãn vẫn chặn PASS.

**Giới hạn:** bản chép không có cờ interrupted/sentences_played. Chữ assistant_done không tự chứng minh
đã nghe được; cờ ngắt/ACK phải lấy từ turn-log đã ghép đúng SID/turn, người duyệt xác nhận phần lời đủ.
Thiếu setup cửa sổ/con trỏ thực thì chưa chấm; không dùng fixture này để báo G2-04 đạt.

## Lệnh kiểm không ghi fixture

Từ root checkout QA hoặc main đã gộp bài test:

```sh
node --permission --allow-fs-read="$PWD" --test-isolation=none \
  --test bench/tests/owner-content-export.test.mjs

CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python - <<'PY'
from bench.run_g2_checks import OFFLINE_GUARD
exec(OFFLINE_GUARD)
import sys, unittest
def offline(event, args):
    if event in ('socket.bind', 'socket.connect', 'socket.sendto', 'subprocess.Popen'):
        raise RuntimeError('offline_fixture_only')
sys.addaudithook(offline)
suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name) for name in (
    'tests.test_owner_content', 'tests.test_owner_content_page_export'))
raise SystemExit(not unittest.TextTestRunner().run(suite).wasSuccessful())
PY
```

Python test **thật sự gọi `bench.owner_content.main()`**, sao chép JSON/turn-log giả vào tệp tạm0600
trong project, rồi dùng `--conversation ... --turn-log ... --session-id s_page_export_fixture
--run-id g2-page-export-fixture --out ...` mới. Kiểm output0600/hash/không text; tự dọn đúng tệp tạm của test.
Git không giữ mode0600 của file không thực thi, nên không đọc fixture0644 như hội thoại owner đã được phép.

Chỉ khi QA chủ động sinh lại nguồn producer, dùng:

```sh
LA_QA_REFRESH_EXPORT=1 node --permission --allow-fs-read="$PWD" \
  --allow-fs-write="$PWD/tests/fixtures/owner-content-page" \
  --allow-fs-write="$PWD/tests/fixtures/owner-content-page/*" \
  --test-isolation=none --test bench/tests/owner-content-export.test.mjs
```

Nếu producer/consumer đổi thì phải review lại pin/kết quả, không tự cập nhật hash để làm test xanh.

Kết quả chốt: **4 Node PASS/16,44ms** ở chế độ không cấp ghi; **44 Python PASS/0,069s**
(12 ca export→reader mới +32 ca reader cũ), dưới OFFLINE_GUARD và chặn socket/Popen. `git diff --check` sạch.
