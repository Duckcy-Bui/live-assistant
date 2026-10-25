# Q11 lượt5 — khóa điểm mù PO

- Chỉ đọc nội dung ZIP được giao, không đọc nhánh report/raw/analysis/mapping.
- ZIP SHA256: `87d4599a6b13ab36c39c628c1ac3087a8f86ca8a5c3f5825f96ce2999eb7cea2`.
- Packet SHA256: `37e2e219f849f7a8599066036c2e2f050301cb30215ae6c8278cb839a76c5cff`.
- Mapping commitment SHA256: `bf1b78040a582b7effcb2636bc597dcd97ee1a831fac641d9d754634593c56b1`.
- Rubric `d69eefc3192556b0ecae5920a5a497afa5107cc1`, SHA256 `2ef1eb10358b999684389c2578acfe9add4f7c3f6ad69f87c35bd6e71c903225`; đọc bản trong ZIP.
- Điểm: `q11-run5-blind-scores.json`; SHA256 **`4a95332cca717f212f37665d3afdcf46d993f33a76e8731ec7feddf7387d60a2`**; file trên worktree PO quyền **0600** (Git không bảo toàn quyền0600 khi checkout ở máy khác).
- Khóa lúc **2026-10-25T18:53:43+07:00**. Giữ nguyên bytes/điểm sau khi báo SHA; chỉ mở nhãn khi lead cho phép.
- 21 cặp P/Q đảo độc lập: 20 chung gồm10 hướng dẫn/22 ý và10 giới hạn/20 ý; **C04 riêng**, không cộng vào20 hoặc đủ bộ20 hướng dẫn.
- `grades.ideas` là mảng điểm0/1 theo `idea_labels`; `grades.evidence` ghim quote/lý do từng ý. D05 có thêm `D05_strict`. Thiếu ý không lấy câu hỏi/ảnh để bù.
- Khóa cả điểm, cờ critical, đoạn đầu có ích, nhãn/số/đơn vị bị cắt, câu cụt/Markdown và lý do. Tách mảnh TTS đầu chưa thành câu khỏi toàn đáp án bị cụt.
- STT từng cặp giống nhau; history khác byte ở C05/L02/L03, cùng sự kiện nền. Giữ câu thực nhận và hạn chế quy nguyên nhân riêng cho prompt.
- Ngữ điệu/loa thật **UNRUN**; DONE/played chỉ là bằng chứng cung cấp trong packet, không chứng minh âm thật.
- Đã kiểm SHA ZIP/packet/rubric/19 ảnh; bảo toàn question/STT/history/raw/say/setup/source của packet trong file điểm, đúng42 đáp án và số ý. Chỉ kiểm cấu trúc văn bản, không chạy test sản phẩm/API/GPU.
- Chưa mở nhãn, chưa tính kết quả theo BCH/B2 hoặc chọn mặc định. Phép áp mapping sau này phải nằm ở file khác, không sửa bảng mù.
