# Hậu kiểm sau buổi G2 bù

`python -m bench.g2_retake_after` chạy **một chuỗi**, mặc định fixture/0 GET:

1. T5.89: ledger chỉ đọc (cả WAL), trace/turn-log/cohort ghim SHA; pending rỗng, reserved=0,
   không NULL chưa gán/thiếu nguồn/xung đột trong phạm vi SID và mốc usage-before.
2. In giờ/cổng sạch, request ID/trạng thái/lý do/tiền và SHA report. Khi **live**, chờ người chạy
   tắt đúng launcher bằng Ctrl+C và dọn worker của mình. Nhập `SHUTDOWN <16 ký tự đầu SHA>`.
   Đọc `/proc/net/tcp{,6}` và `/proc/<pid>` để xác nhận cổng/PID đã dọn; **không tự kill,
   không mở socket hay tự chọn PID**. Ledger đổi sau gate thì BLOCKED trước GET.
3. `shop_usage.snapshot`: đúng một lần thử GET after, không retry; ghi ảnh after mới0600.
4. `shop_usage.diff`: giữ đầy đủ tiền/unknown, không dùng chỉ known để chấm khớp.
5. `owner_turns.collect(..., allowed_sessions=[SID])`: mốc theo phiên; mapping xác nhận và
   calibration nếu có. Không ghép thẻ theo thứ tự, không suy calibration thiếu thành0.
6. `owner_content.assess`: hội thoại0600, ghép marker với log; chỉ lập phiếu/chấm theo quyết định
   người duyệt đã ghim. Không keyword tự PASS, không commit chữ hội thoại thật.
7. Đọc `LLM_DRAIN_SUMMARY` của SID: nhóm theo cohort, chỉ cộng dòng cuối drained/incomplete,
   không cộng stopping hoặc bản sao trùng. Thiếu/mâu thuẫn/dòng cuối chưa sạch thì BLOCKED.
   Tổng kết này **chỉ LLM**, không thay cổng LLM+TTS của bước1 hoặc loại tiền TTS unknown.
8. In bảng G2-01..05 **nháp**, lưu `result.json` cùng nguồn/SHA và các bước đã hoàn thành.

Đây là mã dùng các hàm sản phẩm, không gọi subprocess, không khởi động/dừng server, không GPU,
không Firefox và không phát tiếng. Không sửa `server/voice/spike/shop_usage.py`.

## Chạy thử offline

Từ cây đã có công cụ, chọn thư mục output **chưa tồn tại**, nằm trong project:

```sh
CUDA_VISIBLE_DEVICES= .venv/bin/python -m bench.g2_retake_after \
  --dry-run --out-dir data/acceptance/qa-after-fixture-01
```

Mặc định đọc `tests/fixtures/g2-retake-after/manifest.json`. `--dry-run` có thể bỏ vì là mặc định;
CLI tự cài OFFLINE_GUARD khi không có `--live`. Mọi nguồn dry-run phải nằm trong tests/fixtures,
ghim SHA. SQLite giả và bản hội thoại giả0600 được tạo riêng trong output. Không đọc DB/log/key
thật. Fixture5lượt/9message từ hàm xuất trang T5.83; có câu dở, UNMARKED, lượt phụ, thiếu đáp.
Một LLM recovered-known3,25đ và một TTS unknown4đ: diff7,25đ vẫn giữ unknown4đ.

## Chạy theo GO riêng của lead

**Chưa chạy live để kiểm công cụ này.** `--live` không tự tạo GO. Lead cấp phép buổi, trần và xác
nhận chỉ một lần chạy dùng key. Không dùng grant cũ hoặc file ví dụ làm thông tin buổi thật.

Chuẩn bị manifest của **đúng buổi**, pin SHA của chính manifest rồi gọi:

```sh
CUDA_VISIBLE_DEVICES= .venv/bin/python -m bench.g2_retake_after \
  --live --manifest data/acceptance/BUOI/after-manifest.json \
  --manifest-sha256 "$SHA_MANIFEST" --max-run-vnd "$TRAN_GO" \
  --out-dir data/acceptance/BUOI/after-01
```

`BUOI`, `SHA_MANIFEST`, `TRAN_GO` là chỗ điền, chưa phải nguồn/quyền đã xác nhận. Chạy ở terminal
tương tác để trả lời sau gate, dùng terminal khác tắt **đúng** launcher. Không chạy qua pipeline
không có TTY hoặc nhập sẵn xác nhận trước khi dọn. Kiểm tất cả PID: launcher/server/worker thuộc
buổi, không chỉ PID uvicorn. Không xác nhận khi còn tiến trình hoặc request mới đang sinh.

Manifest JSON có:

| Trường | Nội dung |
|---|---|
| schema_version | 1 |
| mode | `live` (fixture dùng `fixture`, không được lén nâng thành live) |
| session_id / run_id | SID và mã buổi do lead xác nhận; bản đầu hỗ trợ một SID |
| requests_stopped_confirmed | true: người chạy đã Dừng phiên/ngừng sinh lượt mới, **giữ server sống** tới gate |
| ledger | Đường dẫn SQLite thật trong project; đọc RO, không tạo/sửa |
| live | `{go_ref, config, port, pids}`; config đúng cây chạy, port/PID đúng buổi, trần ở CLI |
| sources | Mỗi nguồn là `{path, sha256}`. Đường dẫn tương đối với manifest hoặc tuyệt đối trong project |

`sources` bắt buộc: `trace`, `turns`, `conversation`, `before`, `server_log`.
Tùy chọn: `cohort`, `mapping`, `calibration`, `review`.

- `trace`: snapshot JSONL đầy đủ T5.89, có start/end và metadata effective-header nếu có.
- `turns`: snapshot T5.50 có cost.last.llm_attempts/acceptance; **0600** khi live.
- Từ producer `4fa46d0`, reader còn lấy `cost.last.tts_requests` để bind ID với
  SID/kind TTS, không cộng tiền array lần nữa. Array/ID/engine/vnd/status phải
  đúng schema không nullable; tiền và trạng thái vẫn đọc từ ledger. Bản cũ thiếu
  trường hoặc array rỗng không đủ để suy row NULL/không kind là không có TTS;
  cổng vẫn giữ dòng thiếu bằng chứng. Không sửa ngược log/ledger buổi cũ.
- `conversation`: bản JSON chép từ trang, **0600**, regular/nlink1/owned/nofollow;
  không tự chmod hoặc copy hội thoại thật. JSON mẫu chỉ được copy vì là fixture tự tạo.
- `before`: snapshot usage trước của buổi, gồm ledger/day/by_status/total/unknown. `at` có múi giờ
  làm mốc T5.89. Thiếu tổng ledger, sai ngày, counter lùi, số không hữu hạn đều chặn.
- `server_log`: snapshot có mọi cohort của SID, gồm dòng cuối. Không trỏ file đang ghi rồi đổi SHA
  để che nguồn thay đổi. Nếu chưa có dòng cuối, chờ theo luật drain và chụp lại nguồn; không suy0.
- `cohort`: schema confirmed của T5.89, chỉ bổ sung ID TTS/NULL đã xác minh. Không tự đoán SID.
- `mapping`: list binding owner_turns `{owner_id,session_id,turn,confirmed:true,...}`;
  **0600** khi live; calibration/device binding phải khớp điều kiện thiết bị thật.
- `review`: phiếu người duyệt từ owner_content, ghim source/answer/reference, **0600** khi live.
- `calibration`: JSON click thật có device_id/conditions_match_session và chứng cứ phù hợp;
  thiếu thì số L-21 vẫn null/estimated theo parser, không tự tính đạt.

Fixture có thêm `ledger_rows`/`after`; **live không dùng chúng thay GET hoặc ledger thật**.
Key trong config live phải là `~/.config/shopaikey/live-assistant.key`; không dùng key chung cũ.

Mọi nguồn được preflight và giữ bytes đã ghim trước gate. Nếu log cuối chỉ xuất hiện sau đó,
report sẽ BLOCKED ở bước7; giữ ảnh usage đã chụp, không gọi lặp công cụ live để “sửa” kết quả.
Gửi lead artifacts để phân tích CPU từ ảnh đã có; một GET mới cần chỉ thị mới. Đây không phải
công cụ theo dõi file liên tục hoặc chờ90/120giây máy móc.

## Dừng và đọc kết quả

- Exit0: **COMPLETE_DRAFT**, chuỗi đã xử lý xong; không có nghĩa G2 đạt. Dry-run ghi rõ FIXTURE.
- Exit3: BLOCKED ở bước nêu trong result.json; **không chạy bước tiếp**, không retry GET.
- Exit2: sai CLI hoặc output/phạm vi đã tồn tại; không ghi đè đợt cũ.
- Diff vượt10% là **bằng chứng không đạt**, giữ số và vẫn chạy các reader CPU. Còn sai nguồn,
  khác ngày, ledger delta không bằng tiền mọi request trong phạm vi SID (tolerance0,001đ),
  hoặc vượt trần buổi thì BLOCKED, không chạy reader tiếp. Tiền đã phát sinh không thể hoàn bởi tool.
- GET thất bại vẫn ghi `get_count=1` lần thử; không suy request đã nhận HTTP. Không log body/key/exception
  nguồn. Mọi file output0600, thư mục mới0700; chỉ fixture có file chữ tổng hợp để kiểm reader.

Các file `01-drain-check.json` đến `07-llm-drain-summary.json` và result.json giữ nguyên evidence.
Report hash các input và output từng bước. `before_baseline`/UNASSIGNED/7nhóm unknown/recovered-known
nằm nguyên trong01; bản trước baseline giữ riêng, không bị lặng lẽ hoàn tiền. Delta tiền của cả key
vẫn có thể ảnh hưởng bởi phiên cũ: nếu phạm vi không khớp thì chặn, không ép within_10pct.

Bảng nháp không tự chốt G2-01 bằng hai timestamp hay số lượt; cần health/thời gian liên tục/lỗi.
G2-02 giữ số thôp50/p90 và số lượt đủ hiệu chỉnh riêng (hiện thống kê mọi lượt trong SID, kể cả
lượt phụ; dùng bảng chi tiết để tách thường/nghĩ kỹ). G2-03 within_10pct=true vẫn là CHƯA CHỐT,
gồm unknown đúng luật. G2-04 giữ30thẻ/phiếu người duyệt, không thay bộ20+10 hoặc WER. G2-05 cần
kiểm cửa sổ/con trỏ/điều khiển/riêng tư thật. Không lấy fixture hoặc tool này thay người nghiệm thu.

## Test CPU

```sh
CUDA_VISIBLE_DEVICES= .venv/bin/python - <<'PY'
from bench.run_g2_checks import OFFLINE_GUARD
exec(OFFLINE_GUARD)
import sys, unittest
def offline(event, args):
    if event in ('socket.bind','socket.connect','socket.sendto','subprocess.Popen'):
        raise RuntimeError('offline_fixture_only')
sys.addaudithook(offline)
names = ('tests.test_g2_retake_after','tests.test_drain_check','tests.test_owner_turns',
         'tests.test_owner_content','tests.test_owner_content_page_export')
suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n) for n in names)
raise SystemExit(not unittest.TextTestRunner().run(suite).wasSuccessful())
PY
```

140test CPU PASS1,088s: 40test mới và100test các reader liên quan. Nhánh live dùng GET/cleanup giả,
SQLite thật tạm trong fixtures; không đọc key, không mạng, không GPU/browser/server/audio. Đã kiểm
thứ tự gate→cleanup→GET, pending/đổi ledger/0600/symlink/khác ngày/trần/GET lỗi không retry,
summary cohort dedup/thiếu cuối/khác phiên, unknown TTS vẫn giữ, dữ liệu chữ không lọt report.
