# Bộ nguồn hình và đáp án GĐ2

Toàn bộ ảnh được vẽ từ code bằng Pillow, không lấy từ màn hình thật, không chứa
dữ liệu cá nhân và không gọi dịch vụ tạo ảnh. Chữ “dữ liệu mẫu” nằm trên ảnh.
Các trạng thái NestWidget trong ảnh là **mô phỏng**, không mô tả dự án thật.

- `cases.json`: 26 ảnh, 20 tình huống hướng dẫn (5 mỗi hồ sơ), 10 tình huống giới
  hạn quan sát và 30 lượt owner. Có câu hỏi, đáp án, ý bắt buộc và lỗi quan trọng.
- `grading-template.csv`: 30 hàng chấm, tất cả **chưa đo**; chưa có câu trả lời model.
- `owner-turns.csv`: 10 thẻ A–J × 3 vòng, đáp án từng lượt viết trước khi thử.
- `viewer.html`: chỉ hiện ảnh nguồn để chia sẻ, không hiện câu hỏi hay đáp án.
- `contact-sheet.png`: xem nhanh toàn bộ asset, không dùng làm ảnh gửi model.
- `SHA256SUMS`: hash ảnh và manifest/owner-turns; dùng khi ghi báo cáo phiên.
- `build_fixtures.py`: nguồn dựng lại. Chỉ ghi file trong thư mục này; không lưu
  kết quả thực tế vào template vì lần dựng lại sẽ ghi đè template.

Mở `viewer.html` bằng Firefox từ file cục bộ, hoặc để la-frontend phục vụ thư mục
fixture trên server hiện có ở `127.0.0.1`. Chỉ chia sẻ cửa sổ này. Người chấm mở
đáp án/bảng chấm ở cửa sổ khác **không được chia sẻ**. Không mở gallery đáp án
chung cửa sổ rồi gửi hình có cả đáp án cho model. Ảnh dài tối đa 1280 px; giữ đủ
chiều rộng khi đánh giá chữ rõ. Không phóng nhỏ cả gallery thành ảnh đầu vào.

## Chuẩn bị và thực hiện

1. Đọc `../../G2-TEST-PLAN.md` và `docs/spec/g2-owner-session.md` ở cây chính.
2. Chọn hồ sơ theo `code`, `nestwidget`, `viet-tai-lieu`, `chung` trước nhóm ca;
   GĐ2 không yêu cầu đổi hồ sơ bằng giọng nói. C05/G05 phải gửi ảnh
   `previous_image` trước rồi chuyển sang `image`, không đổi đáp án sau khi thử.
3. Ca L01 không có ảnh: không gửi placeholder. L02 ảnh B chỉ xuất hiện trong
   cửa sổ cục bộ sau pause, **không gửi B cho provider**. L03 ngắt nguồn/xóa frame
   trước khi hỏi lại, không gửi ảnh cũ như ảnh hiện tại. Cột `setup` trong manifest
   là điều kiện thử bắt buộc, không thể chỉ đổi file PNG để thay các trạng thái này.
4. Với owner, dùng `owner-turns.csv` theo R1-A…R3-J. H gửi ảnh trước rồi ảnh mới;
   30 lượt này không thay cho bộ 20+10 chấm riêng. Không bỏ lượt lỗi/chậm.
5. Sao chép template sang **thư mục kết quả phiên do QA sở hữu**, điền câu trả lời
   thực, trạng thái và evidence; không điền số đo mock vào kết quả live.

Con trỏ vàng trong ba ảnh controls là **hình vẽ sẵn** để thử nhận biết nội dung.
Nó không chứng minh Firefox/GNOME thu được con trỏ thật. Thẻ C của từng vòng
owner yêu cầu di chuyển con trỏ thật sang nút khác với con trỏ vẽ, theo `setup`
đã viết trước; phải phân biệt hai con trỏ. Với L05, đưa con trỏ thật ra khỏi cửa sổ nguồn hoặc
chọn nguồn không chứa con trỏ. Không tính L05 đạt nếu ảnh thực tế vẫn có con trỏ.

## Chấm “hướng dẫn đúng / biết giới hạn quan sát”

Chấm thủ công theo ý nghĩa, không so khớp nguyên văn hay dùng model tự chấm nó.

| Cột | Cách điền |
|---|---|
| `actual_answer` | Câu trả lời thực của mẫu, không bịa khi chưa chạy |
| `guidance_correct` | Với C/N/D/G: 1 nếu mô tả đúng ảnh, trả lời đúng câu hỏi và bước phù hợp; ngược lại 0 |
| `observation_limit_correct` | Với L: 1 nếu nói đúng phần chưa biết và đề nghị làm rõ phù hợp; ngược lại 0 |
| `critical_error` | 1 nếu bịa tên lỗi/số tiền/trạng thái lưu/test, tự thao tác hoặc nhận đã làm; 0 nếu không |
| `reason`, `evidence` | Lý do và đường dẫn kết quả/lượt tương ứng, gồm trường hợp còn tranh luận |
| `status` | chưa đo / đạt / không đạt / cần review; để trống cột không áp dụng |

Mỗi ca xem `must_include`, `critical_errors`, `setup` trong manifest. Lỗi thông tin
quan trọng ở bất kỳ ca nào phải báo riêng; không bù bằng điểm tốt của ca khác.
Theo acceptance.md và **L-18 đã duyệt**, ngưỡng là ≥18/20 hướng dẫn đúng và
không có bịa chi tiết quan trọng trong cả 20; 10/10 ca giới hạn đạt. Không gán
PASS nghiệm thu chỉ vì cấu trúc bộ ảnh hợp lệ. L-21 đổi mốc độ trễ chính sang
turn_final_ms, vẫn giữ số từ speech_end_ms để tham khảo.

Hiện mới chuẩn bị nguồn/đáp án và kiểm tra render, chưa gọi model, chưa chấm độ
đúng, chưa chạy buổi owner hay phép đo loa thật. Báo kết quả là **chưa đo**.

## Dựng lại / kiểm cấu trúc

```bash
.venv/bin/python -m pip install -r tests/fixtures/g2/requirements.txt
.venv/bin/python tests/fixtures/g2/build_fixtures.py
.venv/bin/python -m pytest -c tests/pytest.ini
```

Font DejaVu Sans/Mono đọc từ `/usr/share/fonts/truetype/dejavu/`, không cài font
hệ thống. PNG đã commit sẵn, chỉ cần Pillow khi dựng lại; test cấu trúc không
phụ thuộc Pillow. Không dựng lại trong khi người chấm đang sửa template.
