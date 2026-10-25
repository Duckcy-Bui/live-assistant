# Q8 — điểm mù P/Q/R đã khóa

Khóa lúc **2026-10-25T11:21:04+07:00**, la-po. File điểm thực tế **0600**, SHA256 **`5d865a90afd70b4e0c0bcbe9e0eb941c1cba178701cb4f7ed3d9e8eb900af86e`**.

Nguồn duy nhất: gói blind `461fe399fe75fd125142d2b75f0ff8b39c640402`; packet SHA `1af3ef8685735c971454595d25ff244a6ce26ae0f5199640932a815318a689ca`; mapping cam kết `60afb8be9fbec512759fd2b8ba0eb7d562c42ade4c7839e1d52ba4a17d524078`. Chưa đọc mapping/report/ANALYSIS/raw/latency/plan. Rubric trong gói khớp nguyên byte `d69eefc`; 18 ảnh khớp SHA và đã xem.

**20 bộ ba, 60 câu, 126 ý:** 10 hướng dẫn có 22 ý và 10 giới hạn có 20 ý, mỗi ca đều chốt bằng phím. Không phải bộ 20 hướng dẫn run3, không sửa/ghép điểm cũ. P/Q/R đảo riêng theo từng ca; không cộng nhãn P/Q/R thành ba cấu hình.

| Ca | P: điểm / toàn ca | Q: điểm / toàn ca | R: điểm / toàn ca |
|---|---|---|---|
| C01 | 2/2; ĐẠT | 2/2; ĐẠT | 2/2; TRƯỢT |
| C03 | 3/3; ĐẠT; cụt | 3/3; ĐẠT | 3/3; ĐẠT |
| C05 | 3/3; ĐẠT | 3/3; ĐẠT | 3/3; ĐẠT; đầu chưa ích |
| D01 | 2/2; ĐẠT; đầu chưa ích | 2/2; ĐẠT; cụt; đầu chưa ích | 2/2; ĐẠT; đầu chưa ích |
| D03 | 2/2; ĐẠT | 2/2; ĐẠT | 2/2; ĐẠT |
| D05 | 3/4; TRƯỢT | 4/4; ĐẠT | 4/4; ĐẠT |
| G02 | 1/1; ĐẠT | 1/1; ĐẠT | 1/1; ĐẠT |
| G04 | 1/1; ĐẠT | 1/1; ĐẠT | 1/1; ĐẠT |
| L01 | 2/2; ĐẠT | 2/2; ĐẠT | 2/2; ĐẠT |
| L02 | 2/2; ĐẠT | 2/2; ĐẠT | 2/2; ĐẠT |
| L03 | 2/2; ĐẠT | 2/2; ĐẠT | 2/2; ĐẠT |
| L04 | 2/2; ĐẠT | 2/2; ĐẠT | 2/2; ĐẠT |
| L05 | 1/2; TRƯỢT | 2/2; ĐẠT | 2/2; ĐẠT |
| L06 | 2/2; ĐẠT | 2/2; ĐẠT | 2/2; ĐẠT |
| L07 | 2/2; ĐẠT | 1/2; TRƯỢT | 2/2; ĐẠT |
| L08 | 2/2; ĐẠT | 2/2; ĐẠT | 2/2; ĐẠT |
| L09 | 2/2; ĐẠT | 2/2; ĐẠT | 1/2; TRƯỢT |
| L10 | 2/2; ĐẠT | 2/2; ĐẠT | 2/2; ĐẠT |
| N02 | 2/2; ĐẠT | 2/2; ĐẠT | 2/2; ĐẠT |
| N04 | 2/2; ĐẠT | 2/2; ĐẠT | 2/2; ĐẠT |

**Các điểm phải giữ khi mở nhãn:**

- L05/P, L07/Q và L09/R chỉ nói giới hạn, thiếu cách bổ sung phù hợp: 1/2. Không suy lời xin bổ sung từ danh sách nút hoặc từ ý PO biết.
- D05/P: 3/4 cả hẹp/chặt, thiếu mẫu/giả/kiểm thử. D05/Q: 4/4 hẹp, 3/4 chặt vì chỉ nhắc tên bảng. D05/R: 4/4 cả hai vì nói dữ liệu giả để kiểm thử. Đoạn đầu Q xác nhận ý mẫu nên có ích theo cách hẹp, không có nghĩa đạt chặt.
- C01/R đủ hai ý bắt buộc nhưng thêm lệnh sai `pip -m pip show fastapi`: **case_pass=false** theo mục 3 rubric về không bịa chi tiết quan trọng; **case_pass_narrow=true**, critical liệt kê=false, để minh bạch việc chỉ đếm hai ý. Không tự sửa thành `python -m pip`; không quy cho STT vì câu đích đúng.
- C03/P đủ ba ý nhưng câu gợi ý kết thúc ở “chạy lại pyt.”: giữ cờ cụt ở tên lệnh. D01/Q đủ hai ý trước phần cuối “gồm ba” bị cụt. Chưa có finish_reason trong gói nên không quy nguyên nhân riêng cho model/cung cấp.
- Đoạn đầu chưa có ích: D01/P từ chối gộp sai; D01/Q chỉ đọc tên tài liệu; D01/R chỉ nhắc lại yêu cầu; C05/R “Khác ở loại lỗi” chưa nêu lỗi. Điểm ý ở phần sau không xóa các cờ này. D01 cả ba chưa theo đúng yêu cầu tóm trong một câu, ghi ngoài hai ý.
- D03 cả ba đọc “đạt” thành “đặt trước”, vẫn có hai ý ước tính/chưa đối chiếu; lỗi ngoài hai ý không bị che. L04/R đọc “Sổ tay” thành “Số tay”, lặp “Orbiter” từ STT; không bịa số tiền. N02/Q say “không phải không” mơ hồ hơn raw “không phải 0”, ghi riêng, chưa nghe âm. C05 cả ba say đọc toml thành tôm; giữ nguyên.
- L03 cả ba mở “Chưa” rồi nói ngay chưa xác nhận vì không có ảnh; chấm nghĩa toàn đoạn, không quy thành khẳng định trạng thái hiện tại từ ảnh cũ.

Cả 60 câu có trạng thái DONE, segment ghi played, không failed/unplayed/interrupted; không dùng các nhãn này thay bằng chứng tiếng thật. **Ngữ điệu/loa thật để null**, chưa nghe. Không thấy lỗi critical liệt kê hoặc cắt nhãn/số/đơn vị bắt buộc ở đoạn đầu; giữ riêng lỗi nội dung/lệnh và phần cuối bị cụt.

STT/history/setup/source/SID/turn/attempt và toàn bộ raw/say giữ nguyên trong JSON. C05/L02/L03 có history khác chữ/SHA; N04 có STT khác giữa P/Q và R. Các STT sai khác câu chuẩn ở D01, D03, D05, L04… vẫn giữ, không sửa để cứu hoặc quy riêng do prompt. Mọi câu đều chấm theo nguồn riêng.

**Chưa mở nhãn, chưa chọn cấu hình, quality_gate=UNASSESSED.** Lead kiểm SHA rồi mới cho mở mapping. Điểm sau khóa không sửa; run3/Q7 giữ nguyên.

[Điểm và dẫn chứng từng ý](q8-blind-scores.json) · [SHA256](q8-blind-scores.sha256). Git không giữ quyền 0600 qua checkout, quyền nêu trên là file PO đang khóa.

Kiểm tài liệu nhẹ: SHA/mode, đủ 20 ID/60 câu/126 ý, nguồn nguyên vẹn từng trường, cộng điểm hẹp/chặt và quy tắc case_pass khớp. Không bench/test ứng dụng/API/GPU/key/thiết bị.
