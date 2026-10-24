# Nháp báo cáo sáng 25/10 — lead duyệt trước khi gửi

## Đã xong tối 24/10

- **A3 trên A06: chủ dự án chấm 5/5 câu ĐẠT (L-62).** Có 7 yêu cầu vì hỏi lại, tốn 28,46đ, tiền khớp shop khoảng 0,003%; công cụ vẫn chặn kết luận vì vượt kế hoạch 5 yêu cầu.
- **Ảnh A4 đã hiệu chỉnh 15/15 ca trên A06**, các khung sau vẽ thu được khớp ảnh mẫu 1,0. Đây là kiểm ảnh, chưa phải hỏi đáp A4.
- **Nhận giọng qua cáp: sai 12,14% (46/379 từ), chưa đạt ≤10%.** Có chữ ở 29/30 câu; W19 bị loại vẫn tính vào điểm. Bỏ W19 còn 9,0% chỉ để tìm lỗi.
- Đã sửa mã nhận diện và bước kết nối cáp; cần kiểm lại với bản cài cuối trên A06. La-voice/la-frontend đã chuyển sang Codex, bàn giao giữ nguyên.

## Kết quả trong đêm — main `79115f5e`

| Việc | Kết quả | Giới hạn cần nhớ |
|---|---|---|
| W19 và từ kỹ thuật | Thử 4 cách nhắc trên giọng tổng hợp: sai 4,5–5,3%; 6 từ kỹ thuật không lỗi. | Không tái hiện lỗi giọng thật; giữ cách nhắc hiện tại. |
| PC và điện thoại dùng chung GPU | 72/72 câu tổng hợp, không treo/hết giờ/lỗi. | Chưa thay tải dùng thật; khóa xử lý chung (`shared_lock`) vẫn tắt. |
| T5.40: dùng lại nội dung đã nhớ (cache) | Ngày 25/10: **3 yêu cầu, 16,93đ**; đọc cache thật 2.556/2.531 token ở lần 2/3; chữ đầu từ model sau **2,4–3,0 giây**. Tiền lệch shop khoảng 0,024%. | Không phải thời gian nghe ở loa. Bản chạy gốc dừng ở khâu chốt khi shop giảm số tiền; cách xử lý đã sửa trên main. Lần 24/10 chặn do giá đổi: 0 yêu cầu/0đ. |
| T5.70: A/B lần 1 | **0đ**, lỗi chuẩn bị dữ liệu, chưa gửi yêu cầu. | Đã sửa trước lần 2. |
| T5.70: A/B lần 2 | **120,16đ**, dừng sớm vì dịch vụ trả lời chậm. | Không coi là bộ đo đầy đủ. |
| T5.70: A/B lần 3 | **425,39đ**, 58/60 lượt có câu trả lời; 1 lỗi, 1 chưa chạy. Tiền khớp shop. | Giữ cả lượt lỗi/chưa chạy, không tự chấm đạt. |
| Tốc độ A/B lần 3 — 19 cặp gửi bằng phím | B: p50 **3,59 giây**, p90 **4,03 giây**; A: **4,02/5,70 giây**. Trong ≤3,5 giây: **B 9/19**, **A 4/19**. | Từ chốt lượt tới byte âm đầu ở máy chủ, chưa phải tiếng tại loa; p50 là mốc nửa số lượt, p90 là mốc 90%. |
| Chất lượng chấm mù, đã kiểm lại mapping | Hướng dẫn: **B 19/20**, A 18/20; giới hạn: **B 9/10 + L02 chưa chạy**, A 9/10. | **Chưa đủ chọn B**: cần 10/10 giới hạn; B còn câu cụt D01 và đoạn đầu chưa có ích C04/D01. |
| Tổng tiền đêm ngày 25/10 | **562,48đ** = 16,93 + 0 + 120,16 + 425,39. | Đây là tiền các lần chạy đã báo; lead kiểm cả khoản giữ chỗ trước GO mới, trong trần team 20.000đ/ngày. |

## Cần chủ dự án khi thuận tiện

1. Cho chạy bù L02 cả A/B (dự kiến vài đồng) và đo ba điều kiện **B / B+cache / B+cache+nhận giọng tạm sớm**, trần **3.000đ**, ước chi 450–650đ. Đây là đề nghị, chưa cấp GO hoặc bật B mặc định.
2. Cắm lại A06 để chuẩn bị **A4: 10 câu hướng dẫn + 5 câu giới hạn**, trần đề nghị **1.000đ**; đọc lại đủ **30 câu cáp** (0đ API) để đo giọng thật. Đủ bản cài, đường cáp và điều kiện ảnh rồi lead mới cho chạy.
3. Trả lời [các câu hỏi còn chờ](owner-questions-20261025.md), gồm xin phép ghi âm 30 câu để phân tích trên laptop; chưa đồng ý thì không ghi âm.
4. Khi không thử, **tắt USB debugging và bật lại Auto Blocker**. Mỗi lần trả tiền cần GO riêng của lead; mỗi lúc chỉ một lần chạy.

Nguồn: main `79115f5e`; L-62; lead-checks tới 25/10 03:42; báo cáo T5.40, run3 và điểm mù/kiểm mở nhãn PO `7f3e46b6`; tải GPU `2f76c687`. Chưa gửi chủ dự án.
