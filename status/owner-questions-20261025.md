# Nháp hỏi chủ dự án ngày 25/10 — lead duyệt, chưa gửi

Trả lời một dòng: `Q1=đồng ý/chưa, Q4=giữ tắt/bật, Q5=giữ tắt/đo thêm rồi xét bật, Q6=đồng ý/chưa, Q7=đồng ý/chưa, Q8=đồng ý/chưa, Q9=đồng ý/chưa`.
**Q2/Q3 cũ đã thực hiện**, không xin lại GO cũ: cache 3 yêu cầu 16,93đ; A/B ba lần 545,55đ. B nhanh hơn nhưng **chưa đủ chọn làm mặc định**: hướng dẫn 19/20, giới hạn 9/10 + L02 chưa chạy; còn lỗi câu đầu/câu cụt.

**Q1 — Làm A4 trên A06, trần 1.000đ?** Đề xuất đồng ý có điều kiện: 10 câu hướng dẫn + 5 câu giới hạn, đúng bản cài đã QA, đường cáp sẵn sàng, tắt khung nổi, đủ bằng chứng khung gửi đúng ảnh và đối soát tiền trước/sau. Ảnh đã hiệu chỉnh 15/15, nhưng hỏi đáp A4 chưa chạy; nhận giọng cáp hiện sai 12,14%, chưa đạt ≤10%. Rủi ro: nghe/trả lời sai, trần không bảo đảm đủ 15 ca.

**Q4 — Giữ nhận giọng tạm sớm (`stt_hint`) TẮT khi dùng thường?** Đề xuất giữ tắt, 0đ API. Câu tổng hợp sớm hơn khoảng 0,2–0,3 giây nhưng tăng khoảng 27% lần nhận giọng; chưa chứng minh lợi với giọng thật/tải chung. Q8 chỉ thử bật có kiểm soát trong một điều kiện, không đổi mặc định. Rủi ro: dùng GPU nhiều hơn, có thể làm chậm lẫn nhau.
**Q5 — Có giữ khóa dùng chung GPU (`shared_lock`) TẮT?** Đề xuất giữ tắt. Đã đo 72/72 câu tổng hợp không treo/lỗi; chưa đủ chứng minh cần bật khi dùng thật. Nếu muốn xét bật, đo thêm tải thật trước (0đ API), lead/QA xem rồi quyết; khóa có thể làm hai bên phải chờ nhau và tăng độ trễ.

**Q6 — Đồng ý ghi âm 30 câu cáp lần tới để tìm lỗi giọng thật?** Thử 4 cách nhắc trên giọng tổng hợp chỉ sai 4,5–5,3%, 6 từ kỹ thuật không lỗi nên chưa tái hiện lỗi owner. Đề xuất đồng ý, 0đ API: chỉ lưu trên laptop, quyền 600, không gửi đi; xóa ngay sau phân tích. Nếu chưa phân tích, tự xóa tệp quá 7 ngày khi máy chủ chạy; PC tắt lâu thì xóa ở lần mở máy chủ kế tiếp, trước mọi việc khác. Rủi ro: giọng thật có thể nằm trên laptop quá 7 ngày khi PC tắt.

**Q7 — Chạy bù ca giới hạn L02 cho cả A/B?** Đề xuất đồng ý, dự kiến vài đồng; lead phải chốt trần và GO trước chạy. Mục đích khép ca thiếu, không xóa điểm cũ. Rủi ro: dịch vụ vẫn có thể lỗi/chậm; một ca bù không tự chứng minh B đạt toàn bộ hoặc nên bật mặc định.
**Q8 — Đo ba điều kiện B / B+cache / B+cache+nhận giọng tạm sớm, trần 3.000đ?** Đề xuất đồng ý sau khi khép chất lượng/có kế hoạch được QA và lead ghim; ước chi 450–650đ, trần 1.000đ mỗi điều kiện. So trên cùng bộ câu, chấm đủ ý; B hiện chỉ 9/19 lượt gửi bằng phím trong ≤3,5 giây. Rủi ro: cache không lợi thêm, GPU bận hoặc shop chậm; chưa phải nghiệm thu tiếng tại loa, không tự bật ba tùy chọn mặc định.
**Q9 — Đọc lại đủ 30 câu nhận giọng qua cáp trên A06?** Đề xuất đồng ý, 0đ API, giữ đủ câu khó/W19 và chốt mức micro trước đọc; không đọc lại chỉ vì nhận sai. Mục tiêu đo giọng thật ≤10% lỗi; số hiện tại 12,14% chưa đạt. Ghi âm chỉ khi Q6 được đồng ý; hỏi đáp A4 vẫn cần GO riêng Q1.

Quỹ trả tiền mới đề nghị: **≤4.000đ + trần Q7 cần lead chốt**; đã chi đêm 562,48đ, mọi khoản vẫn trong trần team 20.000đ/ngày và tính cả giữ chỗ. Chấp thuận đề nghị không tự mở chạy: lead cấp GO/slot riêng, mỗi lúc một lần; không dùng lại GO cũ.
Nguồn: main `79115f5e`, lead-checks tới 25/10 03:42, `server/brain/L57-NEXT-AFTER-RUN3.md`, L-57/L-61/L-62; điểm mù và kiểm mở nhãn PO `7f3e46b6`. Chưa gửi owner.
