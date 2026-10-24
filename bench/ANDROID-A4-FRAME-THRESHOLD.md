# A4: đề xuất cổng ảnh trên 88ad6a3

Pin **88ad6a3d8cafded320ead4d8bd542b3b1739d092**; 14 asset đúng nguồn
3c35b5a. Chỉ CPU/Pillow/numpy trên ảnh tự tạo, **chưa chốt nghiệm thu A06**.

## Kết quả độc lập

Cùng thước đo320×180 xám Rec.601,
`score = 1 − fraction(abs(frame − asset) > 0,25)`, chiều lớn hơn tốt hơn.
3 khung1280×576/720/594 × JPEG60/75/85/90/95 ×14ảnh, so mọi14asset:
**210 khung đúng**, score thấp nhất1; **2.730 phép so sai**, score cao nhất
**0,9998090278** (general05 so general01); gap đúng thấp nhất**0,0001909722**.
Đen được giữ trong cả14 ảnh và mọi phép so, không loại khỏi mẫu.
[Ma trận tổng hợp](results/A4-FRAME-SCORE-SYNTHETIC.json).

Stress dịch vùng ảnh±0,5/1/2 pixel ở1280×576/JPEG90: **84 ca**.
Chỉ dùng nearest sẽ nhận sai **general05→general01 khi dịch−2px**, score0,98517,
gap0,00017361. Điều này chứng minh **nearest+gap đơn lẻ chưa đủ**. Với cổng
dưới:54/84 nhận đúng,30 từ chối (gồm29 đúng nhưng không đủ biên),0 nhận sai.
[Stress](results/A4-FRAME-SCORE-STRESS.json). Đây là từ chối an toàn, không
biến thành lỗi nội dung model hoặc bỏ khỏi15ca.

## Đề xuất trước buổi

Với thuật toán hiện tại, dùng đồng thời:

1. `gan_nhat == asset đúng ca` và **duy nhất**.
2. `khop_anh ≥ 0,99990` (sàn phụ chống vùng/crop lệch).
3. `khop_anh − max(score của13asset khác) ≥ 0,00010`.
4. Snapshot/seq/request trùng và `khung_sau_doi_anh_ms ≥ 300` theo lead12:10.

Hiện88ad6a3 chỉ log best, chưa log điểm13asset khác/runner-up; maxBy chọn
phần tử đầu nếu hòa. **Chưa đủ bằng chứng thực thi điều kiện3/duy nhất**.
Đã yêu cầu frontend thêm `khop_gan_nhat_khac` hoặc runner-up+gap và nhãn
ambiguous. Không lấy chính `khop_gan_nhat` trừ `khop_anh`: khi best đúng,
hiệu đó luôn0 và không biểu diễn độ tách. Không tự coi log5 chữ số chứng minh
gap trước khi xác định cách làm tròn; ưu tiên log đủ8 chữ số hoặc số pixel lệch.

Biên G01/G02 chỉ khoảng11–13/57.600 điểm nên dễ mất khi crop/scale khác.
Chưa cần đổi thuật toán để thử **fail-closed**, nhưng nếu khung đúng trênA06
không qua thì dừng/chưa đủ setup; không hạ ngưỡng sau khi biết đáp án. Có thể
thiết kế kiểm vùng khác biệt của cặp G01/G02 hoặc metric bổ sung rồi review
riêng; hiện chưa tự chọn thiết kế mới. Pillow mô phỏng không chứng minh
Android Bitmap/Skia có cùng bộ lọc giảm cỡ hoặc compositor thực tế.

L04 toàn đen không tự chứng minh đúng app/nguồn chia sẻ: cần xác nhận Một ứng
dụng, tắt overlay và cùng snapshot hiện tại. Chưa lưu ảnh cá nhân/khung chụp
điện thoại, không adb/API/GPU/listener. Source đề xuất ngưỡng này không cấp GO.

Probe tái tạo cơ sở: `QA_A4_FRAME_ROOT=<archive88ad6a3> .venv/bin/python
tests/fixtures/a4-frame-review/qa_frame_score_probe.py`. Không ghi ảnh; stress tái tạo bằng cùng biến môi trường với
`tests/fixtures/a4-frame-review/qa_frame_stress_probe.py`. Chưa làm runtime test Android.
