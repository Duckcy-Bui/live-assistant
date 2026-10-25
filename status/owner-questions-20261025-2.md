# Nháp Q10 — đã điền Q8, lead duyệt trước khi gửi chủ dự án

**Q10 — Có đổi sang cách câu đầu ngắn làm mặc định?** Trả lời: `Q10=giữ hiện tại/BC có điều kiện/BCH có điều kiện`.

- **Run3:** tốc độ B p50/p90 **3,59/4,03 giây**, A **4,02/5,70 giây**; p50 là mốc nửa số lượt, p90 là mốc 90% số lượt. Sau bù L02: B **19/20 hướng dẫn + 10/10 giới hạn**, A **18/20 + 9/10**.
- **Run3 còn vướng:** đoạn đầu B/C04 và B/D01 chưa có ích, B/D01 cụt; N05/A lỗi nên chỉ 29/30 cặp có đủ hai câu. Không mất ý A có mà B thiếu đã quan sát, nhưng chưa đủ toàn bộ điều kiện chọn B.
- **Q8 là lần đo riêng:** mỗi điều kiện chỉ **10 câu hướng dẫn + 10 câu giới hạn**, không ghép với run3 để đủ bộ 20 hướng dẫn. Tiền bên dưới gồm cả lượt mồi/dạo đầu; **tổng shop 450,34đ**.
- Tốc độ là chốt câu hỏi → byte âm đầu ở máy chủ, **chưa phải tiếng nghe tại loa**. Các mốc Q8 dưới đây tính bằng **ms**; 1.000 ms = 1 giây.
- **B — câu đầu ngắn:** p50/p90 **3.789/6.495 ms**; ≤3,5 giây **6/20**; đúng **9/10 hướng dẫn, 8/10 giới hạn**; ledger **181,05đ**.
- **BC — B + dùng lại nội dung đã nhớ (cache):** **3.641/6.277 ms**; ≤3,5 giây **7/20**; đúng **9/10 hướng dẫn, 10/10 giới hạn**; ledger **137,06đ**. C01 trượt vì thêm lệnh kiểm tra sai dù đủ hai ý.
- **BCH — BC + nhận giọng tạm sớm:** **3.553/5.833 ms**; ≤3,5 giây **9/20**; đúng **10/10 hướng dẫn, 9/10 giới hạn**; ledger **132,19đ**. L09 mất cách làm rõ chữ nhỏ; D01 cụt mới.

**Đề xuất: giữ hiện tại, chưa đổi mặc định.** Nếu vẫn muốn đổi có điều kiện: **BC** giữ đủ ca giới hạn trong mẫu nhưng còn lệnh sai C01; **BCH** nhanh nhất trong mẫu nhưng mất ý L09 và cụt D01. Chủ dự án cần chấp nhận rõ lỗi còn mở; lead ghim cấu hình, không ghi là đã đạt đủ rubric.
**Rủi ro:** nhanh/rẻ hơn không bù ý mất hoặc lời hướng dẫn sai; cả ba chưa đạt mục tiêu tốc độ qua đủ lượt, chưa kiểm loa thật. Kết quả mẫu không bảo đảm giọng thật; lần đo trả tiền mới vẫn cần GO riêng.
Nguồn: run3/Q7 đã kiểm PO `d930289f`; Q8 ANALYSIS `461fe399`, report `2d6e1dfd` (số do lead cung cấp), mở nhãn PO `b6fd0886` + QA `9a34a31f`, rubric `d69eefc`. Chưa gửi chủ dự án; điểm đã khóa giữ nguyên.
