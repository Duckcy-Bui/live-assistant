# Thứ tự gộp report Q7

**ĐẠT kiểm áp chuỗi và rà artifact.** Ghim nền main `ce79d1ef3ede5d0ee990d4d3c1712c56ee9094ba` lúc review11:09; không tự merge/cherry-pick main. Sáu commit đều chưa có các path kết quả tương ứng trên nền này.

Đề xuất cherry-pick theo thứ tự:

1. `80c90cfa85de7bffb760f9a93edb941109fab55c` — report/raw/artifact Q7.
2. `efa30fba620a8cc043231271387580a9570d4b07` — exporter/gói mù/commitment, cập nhật manifest trên80c90cf.
3. `df09514177ab0797dca10c073143f5d82eec08a8` — điểm PO khóa trước mở nhãn.
4. `d50f1ca4faad01219c564957d3b9a56f04f0629f` — mở nhãn, bản sao điểm/map, dẫn xuất run3+Q7 và5test.
5. `d930289f3aab8fbabe3d0b99f85dc015c7d5f655` — PO kiểm độc lập phép mở nhãn.
6. `643e48a8e10993882ee05cc7f30c154412cd42f8` — review/checker/evidence QA.

Quan hệ gốc: brain80→efa→d50; POdf→d930; QA643 có cha db93 nhưng thay đổi chỉ bốn file review Q7 mới, không cần kéo commit Q8 cha theo. POdf xen trước d50 giúp giữ lịch sử đọc bằng thứ tự khóa điểm→mở nhãn. POd930 phải sau df; d930 và QA643 độc lập nhau sau d50, có thể đảo hai bước cuối.

QA dùng **GIT_INDEX_FILE riêng trong .scratch**, nạp tree nền rồi `git apply --cached --check` và áp từng patch chỉ vào index tạm: cả sáu bước qua, không xung đột; không tạo commit tích hợp hoặc sửa index/worktree main. Helper run3 cần cho exporter/unblind và artifact run3 đã có trên nền, bytes không đổi. HEAD main trước/sau giữ nguyên.

Rà toàn bộ blob mới/sửa của chuỗi, gồm giải nén rawgzip:

- Không có file key/token/audio PCM-WAV/DB hay private mapping được thêm. Không thấy mẫu Bearer token, sk-key, private-key block hoặc giá trị api_key/password/access_token trong JSON đã kiểm. Không đọc key thật để đối chiếu và không gọi mạng.
- Hai PNG bằng nguyên byte fixture general-01/05; bốn câu Q7 đều nguồn **coral**, question đích L02 và prelude cố định. Không đưa WER/raw chữ owner/A06 database/ảnh màn hình cá nhân vào chuỗi.
- Điểm PO trong docs và bản sao unblinded cùng SHA `abc6b99c…`; revealed map đúng commitment `9c879189…`, chỉ công bố sau khóa điểm/ủy quyền đã review. File private mapping ngoài Git không được mở. Report/điểm có câu trả lời model của fixture và số tiền dự án theo phạm vi commit artifact đã giao.
- Source mới chỉ helper/test dưới reviews; không thay runtime/tiền/giọng/cấu hình sản phẩm. Các cờ “chưa đủ chọn B”, N05 FAILED, C04/D01, D01 cụt và lịch sử khác vẫn giữ. Git không giữ quyền0600; mô tả quyền file gốc của PO không phải cam kết quyền checkout.

Đây là kiểm phạm vi artifact/pattern và provenance fixture, không khẳng định quét bí mật toàn repository hoặc bảo đảm không có dữ liệu nhạy cảm theo mọi tiêu chí. Không push, không GPU/API/key/ADB, không chạy lại paid run hay broad suite. Review dẫn xuất trước đó `643e48a8` đã có5PASS+3sub; lượt kiểm thứ tự này không lấy số đó làm test mới.

[Checker](../tests/fixtures/q7-merge-review/qa_check.py), [evidence thứ tự/path/blob SHA](results/q7-merge-review/check.json). Index tạm đã giữ trong `.scratch/q7-merge-review/index`; không tự xoá dữ liệu người khác. Lead thực hiện gộp khi chọn, Q8 analysis chờ hash riêng.
