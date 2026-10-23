# Vector Android v2 — oracle Python, chưa Kotlin/runtime

Lead 23/10 22:55 chốt Android dev 5.000đ/ngày, 7.000đ/giờ luôn bật, độc lập
observe/memory. Team ≤20.000đ/ngày do lead kiểm shop usage (cả PC) trước mỗi GO;
không đồng bộ hai ledger. `before_go` chỉ kiểm số học, luôn grants_go=false.

Nền nhánh là main d7ebb29 + docs5522ef3 + ledger4fa46d0 đã QA review. Pin thực
sự nằm trong release manifest: oracle_revision là commit chứa generator và
input, source_sha256 gồm code brain (kể cả test), profiles, config và input.
Commit artifact sau đó không thay code. Không dùng HEAD tùy ý làm oracle mới.

## Phạm vi

38 vector: 9 ledger, 6 giá/giữ chỗ, 8 prompt, 9 đối soát, 6 quỹ trước GO.
Expected xuất từ Python, không tự viết golden Kotlin. AndroidOracleLedger chỉ
mở rộng BudgetLedger bằng cổng giờ luôn bật đã được duyệt, không đổi sản phẩm PC.
Cổng ngày cố định5000, giờ7000, bucket40, UTC+7 Asia/Bangkok. Clock đầu
2026-10-23T23:59:00+07:00, mono100000s. advance tăng cả hai, rewind_wall chỉ lùi
wall, reboot đặt mono0 và mở lại DB; unknown/reserved vẫn giữ bảo thủ.

Cơ sở thật: BudgetLedger/TurnBudgetGate, costs.estimate, usage_estimation.reserve_request,
profiles.load_profiles, providers.request_body. Hàm reconcile/before_android_go là
phép tính oracle offline riêng (không tuyên bố là endpoint/quy trình đo đã chạy).
Model H5.5 disabled, max output240 theo fixture đã ghim; prompt/profile đọc asset
thật của revision. initial_prompt tách ở expected.stt_initial_prompt, không chèn
vào body. Body image dùng 4 byte marker **giả để test serialization**, không phải
JPEG hợp lệ; không dùng vector đó làm chứng cứ decode ảnh/capture/reserve ảnh.
History là fixture hợp lệ, chưa test validation transport. Không chứa key thật,
ảnh/audio riêng tư hay dữ liệu G2. key_ref chỉ nhãn fixture không phải fingerprint.

Chưa xuất vector SSE/drain/session/frame lifecycle/Keystore/Android instrumentation.
Không gọi 38 ca này là toàn bộ brain hoặc nghiệm thu G2/G3. Chưa chạy Android.

## Dạng dữ liệu và so sánh

- inputs-v2.json: schema_version và cases. Mỗi case có id duy nhất, family và
  tham số. vectors.json: mỗi phần tử `{input: case, expected: kết_quả_Python}`.
- ledger steps: reserve/hedge(id,vnd), settle(id,vnd,status), unknown(id), promote,
  advance(seconds), rewind_wall(seconds), reboot. Các op chạy tuần tự, không
  mô phỏng race OS. Mỗi expected event gồm result hoặc error và snapshot sau op.
- Tiền/token rate là decimal string, quotaType/token count là int; giá được đổi
  Decimal trước gọi code. Không Float/Double cho phép tính. Null cache rate thiếu
  nghĩa chưa tính được, không zero. expected error là mã portable, không exception
  Python cần bê sang Kotlin. Nguồn snapshot rawSQLite, không làm tròn qua UI float.
- Reconcile: so trước/sau cùng day/key_ref/tỷ giá; ledger cộng TẤT CẢ row,
  reserved/unknown không bị bỏ; within10 so |ledger-shop| ≤ 0,1×shop, không làm
  tròn; shop0 chỉ đạt số học nếu ledger0. drain_clean tách riêng: pending rỗng,
  không reserved. ready_for_review không phải nghiệm thu hay cho phép GO; có
  unknown vẫn phải báo. duplicate ID bị lỗi, không đếm hai lần.
- before_go: tiền team hôm nay = before_go.total_vnd − day_start.total_vnd,
  cùng key/day. Kiểm thêm run_cap cả team20000 và Android5000. Không có mốc đầu
  ngày thì chưa dùng được phép tính; không coi tổng key kể từ khi tạo là tiền ngày.
- Kotlin so JSON theo giá trị/object key không phụ thuộc thứ tự, arrays đúng thứ
  tự; decimal chuỗi chuẩn không exponent, không tự đổi null/absent/false/0.
  UTF-8 và Unicode code point không tương đương String.length UTF-16.

## Tái lập offline

Dùng venv chung của repo; không cài gói, không app, không network/model/key.

```bash
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q \
  -p no:cacheprovider server/brain/test_android_vectors.py
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 .venv/bin/python \
  -m server.brain.export_android_vectors --check server/brain/android_vectors/v2
```

Xuất release mới chỉ sau commit generator/input sạch:
`python -m server.brain.export_android_vectors --export server/brain/android_vectors/<mới>`.
Exporter từ chối ghi đè release, từ chối source khác commit và output ngoài
android_vectors. --check kiểm pin với git blob của oracle_revision, hash file,
rồi chạy lại SQLite tạm và so nguyên byte JSON canonical. Không tự regenerate
expected khi fail; phải review thay đổi luật/input rồi cấp phiên bản mới.
Temp DB trong android_vectors được tự dọn, không mở data/ledger thật.

## Sửa hai P2 QA ở bce3713

Release v1 và inputs-v1 giữ nguyên để đối chiếu lịch sử (không dùng làm bản
đã sửa). v2 vẫn schema_version=1; thêm hai vector GO đổi/thiếu tỷ giá. Tỷ giá
trước GO phải đủ, hữu hạn, dương và bằng mốc đầu ngày (so Decimal); 3250 và
3250.00 cùng giá trị được chấp nhận. Sai scope không trả headroom_ok=true.

--check xác thực metadata trước khi đọc/replay oracle: đúng schema int1,
policy Android lead22:55, caps5000/7000/20000 dạng chuỗi, money_encoding,
oracle function, Python version, network=forbidden, runtime_proof=false;
kiểm shape/hash/source/vector_count, từ chối trường lạ, duplicate JSON key
và kiểu bool thay int. Không chỉ kiểm SHA của vectors.json. Interpreter Python
chạy --check phải khớp phiên bản manifest; Kotlin chỉ đọc golden, không cần
chạy Python. Thay metadata đơn lẻ không thể còn OFFLINE_MATCH.

Muốn kiểm v1 nguyên trạng phải checkout oracle3b0495e hoặc artifactbce3713;
code mới cố ý không nhận source pin cũ. Không tự sửa manifest/golden để qua.
