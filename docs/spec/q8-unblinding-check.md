# Q8 — kiểm độc lập phép mở nhãn

**ĐÚNG — không có chỗ lệch**, **453/453** phép đối chiếu khớp. Kiểm lúc 2026-10-25T11:28:45+07:00 trên brain `8a8a80c5dd0698b404dbd558016fb6a7a54e1aaa`, bởi la-po.

Điểm PO commit `3e75233d`, SHA `5d865a90afd70b4e0c0bcbe9e0eb941c1cba178701cb4f7ed3d9e8eb900af86e`, giữ nguyên byte; bản sao brain khớp, file PO vẫn 0600. Mapping SHA `60afb8be9fbec512759fd2b8ba0eb7d562c42ade4c7839e1d52ba4a17d524078` đúng cam kết trước chấm; packet SHA `1af3ef8685735c971454595d25ff244a6ce26ae0f5199640932a815318a689ca` khớp.

Đã tự áp mapping riêng từng ca, đối chiếu đủ 20 ID/60 đáp án: toàn bộ object điểm/bằng chứng/nguồn giữ nguyên từ bản khóa; mọi trường nguồn gốc vẫn đúng packet. Manifest bốn tệp mở nhãn khớp. Bảng Markdown từng ca đúng điểm và đạt/trượt.

| Tổng tự cộng | B | BC | BCH |
|---|---|---|---|
| Hướng dẫn chính | 9/10; 21/22 ý | 9/10; 22/22 ý | 10/10; 22/22 ý |
| Giới hạn | 8/10; 18/20 ý | 10/10; 20/20 ý | 9/10; 19/20 ý |
| Hướng dẫn nếu D05 chặt | 9/10; 21/22 ý | 8/10; 21/22 ý | 10/10; 22/22 ý |

- **B → BC:** không mất ý bắt buộc, nhưng C01 đạt → trượt do thêm lệnh sai `pip -m pip show fastapi`. Đúng điểm đã khóa: đủ 2/2 ý, case_pass_narrow=true, case_pass=false, additional_major_error=true; critical liệt kê=false. C05 có đoạn đầu chưa có ích mới, không lấy ca khác cải thiện để bù.
- **BC → BCH và B → BCH:** mất ý thứ hai L09, “Đề nghị cách làm rõ phù hợp”; ca đạt → trượt. D01 cụt mới ở BCH, không được che bằng việc tổng số câu cụt B/BCH cùng là một.
- D05 hẹp B 3/4, BC 4/4, BCH 4/4; chặt B 3/4, BC 3/4, BCH 4/4. Cải thiện D05 không bù mất ý L09 hoặc lệnh sai C01.
- Các cờ khớp: đoạn đầu chưa có ích B/D01, BC/C05 và D01, BCH/D01; cụt B/C03, BCH/D01. Critical, Markdown, cắt nhãn/số/đơn vị bắt buộc đều không có ca được chấm true. Ngữ điệu/loa thật vẫn null.

**Giữ KHÔNG CHỌN MẶC ĐỊNH.** Q8 chỉ 10 hướng dẫn + 10 giới hạn, chưa đủ phạm vi bộ 20 hướng dẫn của rubric; không ghép run3/Q7 để tự đủ cổng. Chất lượng có suy giảm quan sát được, không kết luận cache/hint là nguyên nhân duy nhất.

Kiểm này chỉ xác minh chất lượng/ánh xạ/cộng điểm bằng JSON stdlib; không chạy công cụ brain, không chấm lại, không sửa điểm, không API/GPU. Số độ trễ/tiền được brain dẫn từ QA **không được tính lại trong kiểm này**; không mở ANALYSIS/raw/latency ngoài thư mục unblinded.

[Bằng chứng từng phép kiểm](q8-unblinding-check.json), SHA256 `7b790c329fddf3ec366c5bb6b9afcae898b407f9f179e1c499e45ee2e753c43c`.
