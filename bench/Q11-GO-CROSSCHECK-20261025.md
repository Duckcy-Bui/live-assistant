# Kiểm chéo GO nháp Q11 ngày 25/10

**ĐẠT nháp trên frozen `0c1082a96da92ad37866a5383986ba7e70e4d055`; chưa phải GO chạy.** Run dir `data/t570/20261025-154110-l65-q11-preflight`. QA chỉ đọc artifact/source và ledger SELECT RO; không GET/POST/key/GPU/ADB, không lấy slot, không chạy suite/Gradle.

| Pin | SHA đã kiểm |
|---|---|
| Plan canonical | `cc3aac089ddb7b8fb445dba40cb1f413417b0a57bd6b78f634948f57f94d7327` |
| GO raw | `27641579747fe007ca57803b274a39d22af014d8b84d8982d9e3882fbee2d522` |
| Pricing raw | `cad9a7512ce9d2b73fb295ddd564bddfdbf433dad19c4b82663cca38f4af2aed` |
| Selected-rates binding | `5f20050b2ca02240517a94c714513456b2593266276fa99f85c6ee2225b2a671` |

- Dựng lại `build_plan(study='q11')` → preflight → execution_plan bằng source main: toàn bộ plan khớp byte canonical. **477 source pins**, runner/payload/overlay pins, revision và schema GO/ngày 25/10 đúng. HEAD/bytes artifact giữ nguyên suốt kiểm. Tất cả file thường, owner đúng, nlink1, mode0600; thư mục0700.
- **50 payload:** 21 scored +3 prelude +1 mồi mỗi BCH/B2; 20 ca chung Q8 và C04 riêng, key mode. Mồi D02; prelude C05/L02/L03. Không suy 50 payload thành 50 POST bảo đảm; guard/revision/unknown có thể gây UNRUN.
- B2 dùng overlay PO **fdd6421194873eacae79cd4f8a625d851c54b6aa**, không dùng B2-ngắn. Hash tài liệu PO lấy từ Git và từng overlay khớp. Hai catalog/prefix đã ghim trong plan. Constructor RuntimeFactory/provider/voice **giả** xác nhận prefix đúng catalog trước provider, BCH max240/B2 max320 ở parsed+raw policy; cache=true/hint250 cả hai, hedge=false parsed+raw. Không nạp implementation provider/model/voice thật.
- History giữ 4 lượt/12000 ký tự, không cắt để giảm reserve. RAM observe/memory/voice_commands false; VieNeu-only, không fallback/hedge. H5.5; cấu hình sản phẩm không đổi. Key path cấu hình đúng `~/.config/shopaikey/live-assistant.key`; QA không mở key.
- Decimal độc lập cho từng payload: reserve=`(input_bound×1,25 + max_tokens×5)÷1.000.000×3250`; không giả cache hit. BCH **542,660625–1129,9153125đ**, B2 **626,0840625–1213,33875đ**; upper từng arm <1250đ, tổng **2343,2540625đ**, slack **156,7459375đ** dưới cap2500. Plan/GO/study cùng trần1250/2500. Reserve là bound, không phải hóa đơn dự đoán.
- Provider policy ghim không retry, dừng lỗi thứ3 gồm mồi/prelude; prelude lỗi làm đích UNRUN; guard tiền/key/transport/TTS/unknown không được nới. Settle0/30/120, shared slot giữ nguyên.
- Ledger live chỉ **URI mode=ro + PRAGMA query_only**: 2067 dòng, PC ngày25 **1053,33393750đ**, reserved mọi ngày0, khớp snapshot. Team **1082,96đ** theo lead (đã gồm PC/Android), không cộng PC lần nữa: headroom18917,04đ; sau cap2500 còn16417,04đ. QA không GET shop/đọc ledger Android; lead cập nhật tổng nếu có run mới.
- Output/fence/startup/parent và run-dir dẫn xuất SHA đều vắng, paths được `artifact_paths` xác minh trong checkout, slot chung vắng tại lúc kiểm. Không kiểm GPU/cổng thật: runner vẫn phải làm clean-before và lấy slot mới trước thực thi.
- GO **chưa published/chưa revoked** tại lúc kiểm; `ApprovalFile.verify` từ chối đúng `GO_not_published_or_revoked`. Chờ lead công bố SHA và GO riêng, kiểm lại ngày/HEAD/headroom/giá/slot trước chạy. Không tự chạy từ JSON có `decision=GO`.

[Checker](../tests/fixtures/q11-go-review/qa_crosscheck.py), [bằng chứng](results/q11-go-review/check.json), [SHA manifest](results/q11-go-review/SHA256.json). Checker exit0/0,783s; audit `blocked_attempts=[]`. Đây là kiểm chéo offline nhẹ, không phải kết quả Q11 hoặc nghiệm thu runtime/loa.

E01–E04 đã tạm dừng theo ưu tiên lead; bằng chứng WIP giữ nguyên ngoài commit này.
