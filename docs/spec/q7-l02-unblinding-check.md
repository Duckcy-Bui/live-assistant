# Q7 L02 — kiểm độc lập phép mở nhãn

**ĐÚNG — không có chỗ lệch**, 62/62 phép đối chiếu khớp. Kiểm lúc 2026-10-25T10:43:21+07:00, bởi la-po, trên brain `d50f1ca4faad01219c564957d3b9a56f04f0629f`.

- Điểm khóa `df095141`, SHA `abc6b99c8612562c0875a74974b37bd3d9c873f907bd18dca935b9ec5355d6e6`, bản sao mở nhãn nguyên byte, file PO vẫn 0600.
- Mapping SHA `9c8791896a28cd5b1c805d8d54940938d61737f843703b04eb87db4b87a66927` đúng cam kết; **P=A, Q=B**, đúng pair 18/L02. Packet SHA `5ceed505a303bd089aefbee8d45a66e91e151315efdf31ce47b6e4aeb04ef29a` khớp.
- Toàn bộ object điểm/nguồn L02 giữ nguyên: A và B đều **2/2, đạt**, không critical, đoạn đầu có ích, không cụt. Bảng tổng thay **cả hai L02**, không ghép B mới với A cũ; 29 ca khác nguyên object run3.
- Tự cộng từ điểm: hướng dẫn **A 18/20 (36/40 ý), B 19/20 (39/40)**; giới hạn **A 9/10 (19/20), B 10/10 (20/20)**. D05 chặt: A 17/20 (35/40), B 19/20 (39/40). D01 phụ: A 18/20 (36/40), B 20/20 (40/40); tổ hợp phụ D01 + D05 chặt: A 17/20 (35/40), B 20/20 (40/40).
- Không mất ý A → B quan sát được, kể cả D05 chặt; đủ **29/30 cặp hai câu DONE, 25 cặp trong số đó khớp lịch sử**. Cặp còn thiếu là N05, A vẫn FAILED; không chuyển thiếu đầu ra thành bằng chứng prompt tốt hơn.
- Cờ giữ nguyên: B/C04 và B/D01 đoạn đầu chưa có ích, B/D01 cụt; A không có ca bị đánh dấu cụt. L02 mới có history khác chữ; không quy khác biệt riêng cho prompt. Ngữ điệu/loa thật vẫn UNRUN.

**Giữ kết luận CHƯA ĐỦ ĐỂ CHỌN B**, không bật mặc định. Hai ngưỡng điểm số đã đủ, các điều kiện còn lại chưa đủ; không sửa rubric hoặc điểm để xóa chặn. Điểm run3 SHA `6f6ab38b…` và điểm Q7 vẫn nguyên byte sau kiểm.

Kiểm độc lập bằng Python stdlib chỉ đọc JSON/điểm khóa và thư mục mở nhãn; không dùng công cụ brain, không chấm lại, không đọc raw/plan/latency. Không API/key/GPU, giữ HOLD Q8.

[Bằng chứng JSON](q7-l02-unblinding-check.json), SHA256 `83d70604c283a82fe799ce1e897d551f9ced61dad9a9aa2f6ad1914cac05eee2`.
