# Review source và vector Android v1

Pin ứng viên `bce37132a73057f6920bb2e0baaf5751fbcc11e6`, toàn chuỗi từ main
`d7ebb29` + tài liệu port + ledger 4fa46d0 + oracle
`3b0495e402aef58fb6a06fd6c17f08a45eb67798`. Review trong checkout detached
`.scratch/av`, không merge peer và không sửa source/artifact của brain.

**CHƯA ĐẠT để dùng v1 làm oracle bàn giao Kotlin: còn hai P2 đã tái hiện CPU
và báo lead/brain lúc 23:09 ngày 23/10/2026.** Bộ nguyên bản khớp byte; phát hiện
ở các ca âm bên ngoài 36 vector hiện có, không phải tuyên bố 36 ca đã sai.

## P2-EXCHANGE — bước kiểm quỹ GO bỏ qua thay tỷ giá

`server/brain/android_vector_oracle.py:99` chỉ so day/key_ref; sau đó trừ hai
total_vnd. Snapshot có credit_to_vnd nhưng helper không so hoặc kiểm giá trị đó.

Probe sao chép fixture `go_fits`, chỉ đổi before_go.credit_to_vnd từ 3250 sang1:
helper vẫn trả `{team_day_vnd:"19000", headroom_ok:true, grants_go:false}`.
Hai tổng cộng dồn key đổi tỷ giá không cùng cơ sở để lấy chênh; thông tin đủ
quỹ cho lead có thể sai. `grants_go=false` giữ được ranh giới cấp quyền, nhưng
không làm đúng phép kiểm tiền.

Cần từ chối tỷ giá khác/không hợp lệ trước phép trừ, thêm vector âm và test.
Không coi việc sửa helper này là tự cấp GO hoặc đồng bộ ledger hai thiết bị.

## P2-MANIFEST — checker nhận metadata trần tiền bị sửa

`server/brain/export_android_vectors.py:74`–`:84` kiểm source SHA/git blob,
vectors SHA/expected bytes/count, nhưng không kiểm metadata policy trong manifest.

Probe mock `Path.read_text` của manifest, chỉ đổi caps.local_day_vnd 5000 thành
500000; không sửa file thật. `check()` vẫn nhận đủ36 vector/source102 và trả
manifest chứa trần500000. Người nhận có thể hiểu sai policy từ một manifest đã
được công cụ báo khớp. Không có bằng chứng admission Kotlin đã bị thay vì chưa
có Kotlin; đây là lỗi kiểm tính nhất quán gói oracle.

Cần kiểm schema/caps/platform_policy/money_encoding/network/runtime_proof và
các định danh cần thiết, hoặc nhận SHA manifest do người bàn giao đã công bố;
không chỉ xác thực vectors.json. Đổi luật/input phải xuất phiên bản mới theo
README, không âm thầm regenerate expected khi checker fail.

## Đã kiểm được gì trên bản nguyên

- SHA vectors `6feb7cd45340d39f20d6dc80921acc7915468cbfee42a6aa88945713ab1ffe95`;
  manifest `cea942732403174eb17b68ad4aca09103935a0c2a456886a3484f62406ef8679`.
- Checker chính: **OFFLINE_MATCH36**, 102 source SHA đối chiếu blob của oracle
  commit. Không export đè v1 hoặc lấy HEAD mới làm oracle.
- QA chạy test_android_vectors + test_tts_request_metadata: **13 pass +2 subtest,
  1,30s**. Không nhận số owner báo làm bằng chứng QA; đây là lượt QA riêng.
- **207 kiểm tra số học/cấu trúc độc lập pass** trên 36 vector: ID duy nhất,
  tiền ngày bằng tổng row đúng ngày, số hữu hạn không âm; giá token/cache bằng
  Decimal và tỷ giá3250, thiếu giá cache giữ null, reserve ≥240 output; đối soát
  giữ unknown/reserved và ngưỡng10% không làm tròn; prompt stream/max240/thinking
  disabled, initial_prompt riêng, không có Authorization trong body. Đây không
  phải 207 test runtime hoặc một oracle Kotlin thứ hai.

| Nhóm | Số vector | Phạm vi hiện có |
|---|---:|---|
| Ledger | 9 | Ngày5000, giờ7000 độc lập qua nửa đêm, biên3599/3600, số0, duplicate, unknown/settle, promote, reboot/clock lùi |
| Giá | 6 | Token/cache/zero/bool sai/thiếu giá, cận giữ chỗ UTF-8+history |
| Prompt | 8 | Bốn hồ sơ, cache opt-in, model có ngày, history/ảnh marker, hồ sơ sai |
| Đối soát | 9 | Khớp/đúng10%/vượt, unknown/reserved, zero, đổi ngày/key/counter giảm |
| Quỹ GO | 4 | Tổng key trừ mốc đầu ngày; team20000/local5000; luôn grants_go=false |

AndroidOracleLedger chỉ thêm hour7000 vào oracle, day5000 được truyền rõ;
ledger/cost_tracker sản phẩm trùng byte 4fa46d0 đã review trước. Không đổi runtime
PC và không tự đồng bộ quota với PC. Trần team vẫn cần lead kiểm shop/cấp GO.

## Giới hạn và bằng chứng

[Evidence JSON](results/ANDROID-VECTORS-REVIEW-evidence.json) lưu pin/SHA/mốc kiểm,
test và hai ca âm. Mọi input do fixture/mock tạo; SQLite tạm trong vùng checkout.
OFFLINE_GUARD chặn hai đường key thật, audit chặn connect/bind/sendto, subprocess
chỉ cho Git đọc show/rev-parse/ls-files; CUDA rỗng/HF offline. Không API/usage,
GPU/worker/server/listener, adb, Firefox hoặc dữ liệu G2/cá nhân.

Chưa có Kotlin/SSE-drain/session/frame lifecycle/Keystore/runtime. Ảnh chỉ marker
bốn byte để serialize, không phải JPEG hợp lệ hoặc phép đo capture/reserve ảnh.
Không dùng kết quả khớp JSON để nói các phần đó đã đạt. Chờ hash sửa hai P2 để
chỉ kiểm lại phần thay đổi; không sửa hộ code brain hoặc cấp GO.
