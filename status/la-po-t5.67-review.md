# Review chéo T5.67 theo cách nghiệm thu GĐ4

Cập nhật: 2026-10-23 14:50:02 +0700. Chỉ đọc, không chạy script/test hoặc sửa code.

Nguồn: bddbfb5 + e4697bc; đối chiếu main6325950. Nội dung bench/g4_daily.py giống nhau ở e4697bc và6325950, Git blob4dc076609851ec56d315c23811d2e2eb0799cc21. Đọc cả tests/test_g4_daily.py và bench/T5.67-NOTES.md, đối chiếu docs/spec/g4-acceptance-method.md mục1–6. Không có dữ liệu ba ngày thật; 30test PASS là số QA báo, không chạy lại ở review này.

## Một điểm cần sửa trước khi tin trạng thái ngày

**P2 — dòng kết thúc lượt có mã lượt sai bị bỏ qua mà không báo nguồn hỏng.** Ở bench/g4_daily.py:61, read_logs chỉ kiểm type và session_id cho log turns, chưa kiểm turn của assistant_done. Sau đó dòng136 bỏ qua turn không phải số nguyên dương. Ví dụ đầu vào đề nghị QA thử: một dòng assistant_done đúng v/at_ms/session_id nhưng turn="31" hoặc turn=null. Dòng này được nhận như log hợp lệ rồi biến mất, không vào source_issues, không tăng incomplete_turn_evidence. Khi30lượt khác cùng phút/bằng chứng/chính sách đã đủ, nhánh status ở dòng320 vẫn có thể cho ngày “đạt” dù còn bản ghi không đối chiếu được. Đây là phân tích mã, CHƯA tái hiện bằng test.

Đề nghị: kiểm định danh cho assistant_done và báo invalid_source_lines hoặc mục thiếu bằng chứng tương đương khi không hợp lệ. Phân biệt cost cập nhật tổng có thể không gắn lượt để không đánh nhầm mọi turn=null thành hỏng. Thêm ca âm cho assistant_done thiếu turn, turn dạng chữ/bool/0; kiểm không tự cho đạt và không in nội dung dòng. La-qa sửa, la-po không sửa code.

## Phần đã đối chiếu thấy đúng hướng

- Phút thật lấy marker đã đóng, hợp các khoảng/trừ gián đoạn/cắt ngày; không lấy giờ phiên bật. Khoảng quên Nghỉ hoặc bị dừng giữ chưa xác nhận.
- Đếm SID+turn, không đếm dòng tiền/request; tách có phát với đúng nội dung, ngắt/lỗi và thiếu mốc; không tự chấm độ đúng.
- Restart máy chủ bằng tay là vi phạm; reboot/tải lại/đổi bản xét Q2–Q4 đã nhập, không tự chọn. Không có policy thì Q1–Q5 chưa chốt.
- Nối lại là tín hiệu sức khỏe, không tự coi đã phục hồi; đo mạng từ lúc mạng có lại, giữ gián đoạn không biết.
- Tiền từ chốt sau drain, giữ unknown và dữ liệu thiếu; không cộng lại cost.today hay tiền bỏ; không suy ngân sách còn từ việc không có notice.
- Chỉ kết luận có điều kiện một ngày; acceptance=unassessed, không tự chọn/ghép ba ngày đạt. Notes người dùng không được xuất sang báo cáo.

Kết luận: **cần QA xử lý P2 trên**; chưa xác nhận nghiệm thu hoặc runtime. Riêng shop=ledger=0 được code đánh within=true (dòng314); đây không phải phép đo tỷ lệ dương của G2-03. Nếu dùng báo cáo này đối soát buổi trả tiền, QA phải kiểm phạm vi/số shop dương theo luật hiện có, không dùng cờ này thay phép G2-03.
