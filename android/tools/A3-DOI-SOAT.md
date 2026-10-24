# A3 — đặt GO và đối soát tiền

Theo lead 24/10 10:51/10:52; script **không gọi API, không đọc key**, không tự chạy câu hỏi.
`a3-doi-soat.sh` là entrypoint; dùng Python3 stdlib. Mặc định dry-run, `--apply` mới dùng adb.
Gói duy nhất `vn.live.assistant`, DB duy nhất `databases/brain-ledger-v1.db` + WAL.
Cần APK ghép RunBudget f39738e/binding frontend, schema SQLite2. Không dùng script làm GO.

## 1. Lead đặt GO sau khi nhận lượt A06

```sh
# Chưa đụng máy: in/lưu JSON version1, cap300, go_ref L-60, hết hạn đúng +2h.
android/tools/a3-doi-soat.sh go --run-id a3-20261024-1 --out .scratch/a3/go-dry.json

# CHỈ lead/người được giao lượt chạy sau review và cổng chuẩn bị L-60:
android/tools/a3-doi-soat.sh go --run-id a3-20261024-1 --out .scratch/a3/go-applied.json \
  --apply --serial R7AY70F3DPT
```

Hai ví dụ tạo JSON ở thời điểm gọi khác nhau; **dùng chính go-applied.json để đối soát**, không dùng go-dry.
Trước nửa đêm dưới2h thì từ chối, không tự rút hạn. File local O_EXCL/0600, không ghi đè.
Trên máy: `run-as`, umask077, ghi `.pending`, chmod600 rồi rename; readback phải khớp byte.
Từ chối nếu GO hoặc pending đã tồn tại/symlink. Không tự xoá GO cũ hoặc tái kích hoạt run.
Nếu đặt/readback lỗi: giữ bằng chứng local, báo lead kiểm app; không tự retry hoặc gửi câu hỏi.
Không truyền key qua tham số/env/adb. GO JSON chứa metadata công khai, không phải chữ ký mật mã.

## 2. Usage-before/after do lead chụp

Lead giữ PC HOLD trả tiền, xác nhận cùng key Live Assistant, cùng ngày Asia/Bangkok,
không có chương trình khác dùng key trong cửa sổ. Công cụ hiện tại trả tổng cộng dồn **cả key**, đơn vị cent credit;
ngày lấy theo sổ/baseline ngày đã đối soát, không lấy tổng cộng dồn làm tiền ngày.

Hai lệnh sau **gọi GET thật**, chỉ lead chạy khi có lượt đã cấp, không được chạy để thử script:

```sh
.venv/bin/python -m server.voice.spike.shop_usage --no-ledger --out .scratch/a3/usage-before.json
# ... 5 câu Chung/nhìn tắt, dừng phiên, chờ transport + settlement sạch, export ledger ...
.venv/bin/python -m server.voice.spike.shop_usage --no-ledger --out .scratch/a3/usage-after.json
```

Giữ riêng các snapshot nếu shop trả tiền trễ; lead chốt snapshot nào là after đủ, không coi khoảng đợi cố định là proof.
Script này KHÔNG thực hiện hai lệnh trên, không tải module shop_usage, không đọc key.

## 3. Sau lượt, export ledger

```sh
android/tools/a3-doi-soat.sh collect --run-id a3-20261024-1 --out .scratch/a3/ledger.json \
  --apply --serial R7AY70F3DPT --drain-clean
```

`--drain-clean` là **xác nhận của người giữ máy** rằng mọi transport/settlement đã xong; không lấy reserved0 làm bằng chứng EOF.
Không tự force-stop/kill để chụp. Nếu chưa sạch thì chưa dùng cờ này.

Không giả định máy có sqlite3. Qua run-as đọc đúng DB+WAL hai lần; khác byte hoặc WAL đổi trạng thái → BLOCKED,
không retry tự động. Bản tạm trong thư mục UUID0700, file0600 dưới `.scratch/a3-doi-soat/` của worktree.
Chỉ giữ JSON whitelist `id,day,reserved,amount,status,run_id,run_cap_vnd,wall_ms` của run được chọn;
không xuất bucket/câu chữ/ảnh/âm thanh/key, không pull cả thư mục app, không đọc noBackupFilesDir.
SQLite mode=ro, transaction snapshot/quick_check/schema2; WAL chưa checkpoint vẫn được đọc đúng.
Bản DB+WAL tạm chỉ chứa sổ tiền được xoá khi xong, đúng phạm vi lead10:52; không sửa sổ trên máy.

Hai bản byte-identical hỗ trợ kiểm ổn định khi chụp, **không thay cổng drain** và không chứng minh shop đã cập nhật.
Export vẫn ghi unknown/reserved để báo thật; không hạ tiền. `other_pending_count` cho biết còn reserved ngoài run.

## 4. Đối soát offline

```sh
android/tools/a3-doi-soat.sh compare --go .scratch/a3/go-applied.json \
  --ledger .scratch/a3/ledger.json --usage-before .scratch/a3/usage-before.json \
  --usage-after .scratch/a3/usage-after.json --out .scratch/a3/comparison.json
```

`shop_delta_vnd=(after.total_usage_cents-before.total_usage_cents)/100 × vnd_per_usd`.
Lead đối chiếu tỷ giá với kế hoạch (hiện3250đ/credit); hai snapshot phải dùng cùng tỷ giá dương; endpoint đúng; thời gian tăng/cùng ngày; row đúngrun/cap300/ngày/cửa sổ usage.
Không dùng trường ledger PC có thể kèm trong snapshot, không cộng nhầm vào Android; không nhân trường vnd thêm lần nữa.
Tiền Decimal, tổng amount gồm unknown/reserved. Mức10% tính trên shopdelta, hai biên đúng10% được nhận.
Không có row/usage0/unknown/pending/quá5request/quá300đ/thiếu xác nhận drain → không kết luận thành công.

`within_10pct_arithmetic_only` chỉ là số học. `MATCH` cần các cổng dữ liệu nói trên, **vẫn không chứng minh cùng key,
PC HOLD hoặc shop hết cập nhật**: lead xác nhận từ vận hành. `BLOCKED`/exit2 giữ số thật và lý do, không chỉnh ledger.
Chưa đủ cả5lượt vẫn có thể đối soát tiền phần đã chạy; requests ghi số thực, không coi MATCH là nghiệm thu đủ5câu.

## Kiểm offline đã chạy

12 unittest PASS (0,142s) và bash syntax. DB SQLite giả + adb mock; ca WAL chưa checkpoint,
byte thay đổi, thiếu drain, unknown giữ tiền nguyên, biên10%, cap, rate/ngày/ID sai, duplicateJSON,
fileO_EXCL/0600, go readback và whitelist. Test không chạy adb/HTTP/đọc key.

Dry-run thật qua shell wrapper, `--adb /DO_NOT_CALL_ADB` và SQLite giả:
`fixtures/a3-doi-soat/` có GO/ledger/usage/report/SHA và stdout từng bước. Ledger32,5đ/shop32,50đ,
lệch0%, MATCH **chỉ fixture**. Run_id `fixture-offline-do-not-run` không được dùng làm GO trên máy.
Bản DB fixture không commit, không trộn vào sổ thật. Chưa thử đường adb này trên A06.

```sh
.venv/bin/python -m unittest discover -s android/tools -p test_a3_doi_soat.py -v
bash -n android/tools/a3-doi-soat.sh
```

## Tham số đối soát A4 (nhánh riêng, chưa thay bản A3 đang chạy)

`validate_go(go, *, expected_cap_vnd=300, max_requests=5)` và
`compare(ledger, before, after, go, *, expected_cap_vnd=300, max_requests=5)`
dùng cùng công thức/luật đối soát cũ. A4 truyền `expected_cap_vnd=1000` và
`max_requests` đúng số request được plan cho phép (gồm prelude nếu có); không
đồng nhất số câu hỏi với số HTTP nếu plan có nhiều attempt.

CLI `compare` có `--expected-cap-vnd 1000 --max-requests <số-theo-plan>`.
Hai tùy chọn không cấp GO, không sửa ledger, không nới admission của Android.
Trần phải dương và ≤5000đ, số request phải là int dương (không bool). GO vẫn
đúng schema L-60 và cap khớp giá trị đã khai; row khác run/cap bị chặn. Unknown,
reserved, drain/cùng ngày/tỷ giá và biên ±10% giữ nguyên. Vượt số riêng dùng mã
`more_than_max_requests`; mặc định 5 vẫn giữ mã `more_than_five_requests`.

Lệnh `go --cap-vnd 1000` tạo GO theo trần lead đã duyệt; mặc định vẫn 300đ.
Giá trị phải dương và ≤5000đ. Readback so toàn bộ byte JSON đã gửi, nên sai cap
(ví dụ đọc lại 300 khi gửi 1000) bị `go_readback_mismatch`. Tùy chọn không tự cấp
quyền chạy: mặc định dry-run, chỉ `--apply` khi lead giao máy và lượt. `collect`/whitelist/ADB không đổi. Không thay hoặc ghi lại artifact A3.
Test chứng minh bytes JSON/stdout `compare` mặc định khớp nguyên file
`fixtures/a3-doi-soat/report.json`; test A4 gồm 17 request giả, vượt số/trần,
unknown và sai scope. Con số 17 là fixture, không chốt quy mô A4 thật.

Kiểm CPU: 17 unittest PASS/0,215s (12 A3 cũ +5 nhóm mới). Lượt đầu fixture test
CLI ghi lại Decimal bằng JSON encoder mặc định bị lỗi; chỉ sửa serializer của
fixture, production không nới đọc tiền. Không ADB/API. Giữ trên nhánh riêng;
lead yêu cầu không gộp trước lần chạy A3 (bản A3 đã được QA 7b21c44).

Bổ sung lead 11:56: `go --cap-vnd` (mặc định 300), readback so chính JSON chứa
trần đã chọn. Kiểm 20 unittest CPU (12 cũ +8 nhóm tham số), bash -n: PASS.
Ca âm trần 0/âm/>5000/NaN/exponent bị chặn trước save/ADB; gửi 1000 nhưng
readback 300 bị chặn. JSON và stdout mặc định GO/compare so nguyên byte với
artifact A3 cũ, không cập nhật artifact. Chỉ adb giả; chưa dùng máy thật.
