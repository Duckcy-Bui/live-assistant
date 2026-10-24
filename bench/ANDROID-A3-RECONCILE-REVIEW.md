# Review tool đối soát A3 — 24/10

**ĐẠT phạm vi đọc mã + CPU fixture** cho
`554d9ce035ad92b61df1d2af75f0a3c9854627c3`, theo lead 11:08.
Không có phát hiện chặn sử dụng theo quy trình **một người giữ máy**, sau drain
được xác nhận. Đường adb thật vẫn UNRUN từ QA; báo cáo không cấp slot/GO hay
xác nhận shop đã cập nhật đủ tiền.

## Đã kiểm

- Entry shell chỉ `exec python3` script; không gọi shop_usage, HTTP hoặc đọc key.
  `collect` mặc định dry-run; `--apply` mới gọi adb. Probe cấm mọi subprocess ở
  dry-run vẫn đạt. Package/path cố định `vn.live.assistant` và
  `databases/brain-ledger-v1.db` + `-wal`; không pull thư mục/noBackup/logcat.
- `a3_doi_soat.py:138–147,183–200`: run-as chỉ đọc DB/WAL, kiểm symlink,
  giới hạn kích thước sau capture; hai lần byte-identical mới extract, WAL xuất
  hiện/mất/thay đổi đều chặn, không retry. Scratch UUID0700, bản sao0600; cleanup
  chỉ bản sao của lần chạy. SQLite mode=ro/query_only, transaction/quick_check và
  user_version2. Test WAL chưa checkpoint đọc được số mới.
- `:150–180`: SELECT whitelist tám cột; không đưa bucket/chữ/ảnh/key vào JSON.
  Chỉ xuất row của run đã chọn; reserved ngoài run vẫn đếm để chặn MATCH.
  Reserved/unknown phải bằng reserve, không hạ 0 hay bỏ số.
- `:87–111,127–136`: output local O_EXCL/O_NOFOLLOW0600; GO version1/cap300/
  refL-60/hạn+2h, qua nửa đêm bị chặn. GO remote/pending có sẵn hoặc symlink
  bị từ chối, readback phải khớp byte. Probe chạy chính shell lệnh đó trong cây
  giả riêng, không adb, xác nhận sentinel không bị sửa và GO mới0600.
- `:203–250`: đối chiếu cùng run/cap/ngày/cửa sổ, rate hai snapshot cùng dương,
  endpoint đúng, usage không giảm. Decimal tính **delta cents /100 × rate**;
  không nhân lại trường vnd hay cộng ledger PC kèm snapshot. Nhận cả hai biên
  ±10% theo mẫu số shop; unknown/pending/usage0/quá300/quá5request/thiếu drain
  không MATCH. Tỷ giá số lẻ và phần cent lẻ được probe riêng.

## Bằng chứng CPU

| Bộ chạy bởi QA trên bản ghim | Kết quả |
|---|---|
| `unittest discover -s android/tools -p test_a3_doi_soat.py -v` | 12 PASS, 0 fail, 0,169 s |
| Sáu probe QA độc lập | 6 PASS, 0 fail, 0,083 s |
| `bash -n android/tools/a3-doi-soat.sh` | exit 0 |

Probe ở `tests/fixtures/android-reconcile-review/qa_a3_tool_probe.py`: file local
exclusive/private; remote GO/pending/symlink; dry-run không subprocess; đổi WAL;
cent lẻ/unknown; pending ngoài run. Lượt probe đầu có một lỗi **assert của QA** so
chuỗi `32.500` với `32.50000`; đã sửa so Decimal theo giá trị. Không coi là lỗi
production. Không sửa source brain/tools.

[JSON bằng chứng](results/ANDROID-A3-RECONCILE-REVIEW.json) ghim SHA nguồn/probe,
kết quả và log sáu ca. Checkout tool riêng `.scratch/a3-tool-review` lấy từ Git;
không dùng WIP của peer. Tái lập probe:

```sh
QA_A3_TOOL_SOURCE=/duong-dan-checkout-ghim/android/tools/a3_doi_soat.py \
CUDA_VISIBLE_DEVICES= python3 tests/fixtures/android-reconcile-review/qa_a3_tool_probe.py -v
```

## Lưu ý vận hành, không phải bằng chứng tự động

1. `--drain-clean` là ACK của người giữ máy: reserved0 không chứng minh EOF,
   không force-stop để làm sạch. Hai snapshot byte giống nhau không chứng minh
   shop đã settle. Lead còn xác nhận cùng key, PC HOLD và chọn usage-after đủ.
2. `put_go` kiểm tồn tại rồi ghi pending/rename trong một lệnh shell; **không có
   khóa nguyên tử giữa hai operator cùng đặt GO**. ĐẠT theo quy tắc một người
   giữ A06; không chạy hai lệnh `go --apply` đồng thời. Nhu cầu nhiều writer phải
   bổ sung khóa/no-replace trước khi dùng cách đó.
3. Bản GO local được lưu trước adb; lỗi đặt/readback có thể để lại GO/pending
   trên máy. Giữ artifact, báo lead kiểm, không tự retry/ghi đè. Tool không ký GO
   mật mã; metadata chỉ có ý nghĩa sau cấp quyền của lead.
4. MATCH chỉ đối soát chi phí phần đã chạy, không khẳng định đủ năm câu hay đạt
   A3. Cap300 được kiểm ở tool/run; trần team 20.000đ và đối chiếu key vẫn do lead.

Không adb thật/GET/API/key/GPU/cổng/worker/đọc dữ liệu máy từ QA trong review này.

Tên fixture Python thủ công dùng `qa_*_probe.py` để pytest root không tự collect
khi chưa cung cấp đường nguồn ghim; nội dung/test đã chạy không đổi.
