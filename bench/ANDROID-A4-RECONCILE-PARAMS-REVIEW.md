# Review tham số đối soát A4

Pin **1bceb064610c7d01d92ff798a808806b0ae32984**, cần cha
**d1dd1b6f433d1e5f5189cf6b66e9cb99798f0672**, nền
12c9a258f5125595e763ee6e82c5184783a10d4f. **ĐẠT source/CPU để lead
gộp theo lịch sau A3; không cấp quyền ADB/API/GO.**

## Phạm vi và nguồn

Chỉ a3_doi_soat.py + test tham số + docs. `collect`, whitelist DB/WAL, schema
SQLite, cách lấy số, reserve/admission Android và công thức cents×rate/±10%
không đổi. validate_go/compare thêm expected_cap_vnd=300,max_requests=5;
GO/rowcap phải khớp cap khai, cap dương≤5000, limit int dương (không bool).
A4 phải truyền1000 và số request đúng plan (cả TTS0đ), không lấy15câu=15request.

`go --cap-vnd` mặc định300; JSON sinh ra/readback giữ nguyên toàn byte nên
đổi1000→300 bị chặn. Tùy chọn không tự phê duyệt quỹ hoặc mở admission.
`--apply` vẫn là đường cũ cần lead giao slot/máy; QA không gọi đường thật.
Cap biểu diễn có phần .0 cần dùng cùng biểu diễn ở --expected-cap-vnd vì
GO schema so chuỗi canonical theo tham số; lệnh A4 thống nhất `1000`.

## Bằng chứng QA

- Checkout detached riêng1bceb06, overlay13file QA từacfdbcc (tool/tests/fixture),
  không merge nhánh hay sửa worktree peer. Dùng dependency mặc định của chính
  checkout, không QA_A4_RECONCILE_MODULE/không stub công thức.
- **44 PASS +26subtest /0,44 s**:20test brain (12A3+8tham số) và24testQA A4,
  không skip. Audit chặn mở hai key thật, socket/DNS và subprocess.Popen;
  lệnh adb chỉ mock callable, không sinh tiến trình adb. `bash -n` PASS.
- **6/6 probe QA PASS /0,028 s**: A3 corpus đối chiếu bản cha, GO JSON+stdout
  byte EQ, miền cap chặn trước save/adb,17requestA4/limit/unknown, readback
  sai trần từ chối, CLI A4 dùng module mặc định trên nhánh thật.
- A3 report byte giống artifact cũ SHA256
  `4e7c79e914faec05f19cb30b74b563087dd3381c6c1de7f1c2274e9c0731e7d2`.
  Corpus đối chiếu cả unknown/reserved/drain thiếu/pending/ngoài run/cap/
  ngày/rate/usagegiảm; kết quả JSON hoặc mã Blocked giống bản trước.
- CLI A4 fixture: cả5ngưỡng PASS, output0600, không chữ hội thoại,
  `full_a4_acceptance=UNASSESSED`. Đây là dữ liệu tự tạo, không kết quả A4.

[JSON bằng chứng](results/ANDROID-A4-RECONCILE-PARAMS-REVIEW.json), probe
`tests/fixtures/a4-params-review/qa_a4_params_probe.py`. Raw trong
`.scratch/a4-params-1bceb06/.scratch/{qa-review-tests,qa-independent}.log`.
Bootstrap copy đầu dùng cwd nhầm, thiếu source và dừng trước collection;
đã sửa đường tuyệt đối, không tính là production/test FAIL. Không sửa artifact
A3, không đọc ledger/key thật, không GET/API/GPU/adb/cài/A06. Giữ PC HOLD13:09.

## Bước tiếp

Lead gộp cả d1dd1b6+1bceb06 sau A3, rồi ghép QA5715b88/aa9a463/acfdbcc.
Trước buổi A4 còn mapping/setup/khop_anh, hiệu chỉnh âm A06 và xác nhận GO/quỹ
riêng; source/JVM/fixture không thay nghiệm thu thiết bị.
