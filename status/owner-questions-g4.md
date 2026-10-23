# Chọn cách tính ba ngày dùng thử GĐ4

**T5.62 — 23/10/2026. **Đã chốt L-56 (23/10 22:18): Q1=a, Q2=b, Q3=a, Q4=a, Q5=b.**** Mời chọn một chữ cho mỗi câu; các đề xuất dưới đây chưa có hiệu lực. Nguồn: [cách đo GĐ4, mục 6](../docs/spec/g4-acceptance-method.md#6-câu-hỏi-để-la-lead-gom-cho-chủ-dự-án).

**Đã chốt, không cần chọn lại:** ba ngày làm việc liền, mỗi ngày ít nhất **60 phút dùng thật và 30 lượt**, có dùng tính năng nhìn; không khởi động lại tay để cứu app. Mạng có lại thì app phục hồi trong **30 giây**. Vẫn giữ ngưỡng độ trễ, độ đúng, tiền và riêng tư đã duyệt.

## Q1 — Ba ngày nào được tính?

| Chọn | Cách tính và ảnh hưởng |
|---|---|
| a | Ba ngày làm việc kế tiếp, đăng ký trước; bỏ qua ngày nghỉ. Cần ít nhất ba ngày làm việc, có thể kéo qua cuối tuần; dễ sắp lịch hơn. |
| b | Ba ngày lịch liên tiếp. Nhanh nhất ba ngày lịch, nhưng nếu vướng ngày nghỉ thì vẫn phải dùng đủ mẫu hôm đó; khó sắp lịch hơn. |

**Đề xuất a:** đúng nhịp làm việc, không phải làm thêm ngày nghỉ. Không được tự bỏ một ngày làm việc có kết quả xấu.

## Q2 — Khởi động lại máy hoặc mất điện có làm mất chuỗi ngày không?

| Chọn | Cách tính và ảnh hưởng |
|---|---|
| a | Mọi lần khởi động lại máy hoặc mất điện đều làm đứt chuỗi. Khắt khe nhất: kể cả tắt/bật máy bình thường cũng phải đo lại ba ngày. |
| b | Giữ chuỗi nếu do dùng thường, cập nhật hệ điều hành hoặc mất điện, rồi app tự trở lại đúng, không cần cứu. Khởi động lại máy để cứu app vẫn không đạt. Ít phải đo lại vì việc ngoài app. |

**Đề xuất b:** kiểm khả năng tự trở lại trong đời sống thật. Nếu app cần người cứu thì vẫn phải có ba ngày hợp lệ mới sau khi sửa.

## Q3 — Tải lại trang hoặc mở lại thành phần để cứu app thì sao?

| Chọn | Cách tính và ảnh hưởng |
|---|---|
| a | Tải lại trang, mở lại Firefox hoặc khởi động lại bộ nghe/đọc để cứu app đều tính là cứu bằng tay. Khó đạt hơn; có lần cứu thì đo lại ba ngày sau khi sửa. |
| b | Cho tối đa một lần tải lại/mở lại trang mỗi ngày; khởi động lại máy chủ hoặc bộ nghe/đọc vẫn không đạt. Dễ hơn: một lần cứu trang không buộc đo lại, nhưng người dùng vẫn phải can thiệp. |

**Đề xuất a:** phù hợp mục tiêu dùng liên tục mà không phải tự cứu app. Số “một lần” ở b chỉ là phương án xin chọn.

## Q4 — Có cập nhật app hoặc đổi cấu hình trong ba ngày không?

| Chọn | Cách tính và ảnh hưởng |
|---|---|
| a | Giữ cùng một bản app và cấu hình trong đợt thử. Nếu đổi thì bắt đầu ba ngày mới trên bản mới; có thể kéo dài sau mỗi lần đổi, nhưng biết rõ bản nào đã đạt. |
| b | Cho thay đổi đã đăng ký trước, không phải để cứu lỗi; giữ ngày đã đạt. Ít phải kéo dài đợt thử, nhưng cần kiểm lại phần đổi và kết quả thuộc nhiều bản; thời gian kiểm tùy thay đổi. |

**Đề xuất a:** chứng minh đúng bản sẽ dùng hằng ngày. Chỉ giữ ổn định bản đang dùng thử, không ngăn team làm bản tiếp theo.

## Q5 — Chấp nhận bao nhiêu lỗi app tự hồi phục?

Chỉ tính trục trặc làm gián đoạn sử dụng; mọi sự cố vẫn phải ghi lại. Cảnh báo đúng khi chạm trần tiền không tự coi là lỗi app.

| Chọn | Cách tính và ảnh hưởng |
|---|---|
| a | Không có lỗi app gây gián đoạn, kể cả tự hết. Khó nhất: một lỗi nhỏ cũng khiến phải có ba ngày hợp lệ mới sau khi sửa. |
| b | Tối đa hai lỗi tự hồi phục/ngày, mỗi lần không quá 30 giây, tổng không quá một phút/ngày; không có lỗi nghiêm trọng ảnh hưởng công việc. Dễ hơn a: lỗi thoáng qua trong mức này không kéo dài đợt thử. |

**Đề xuất b:** cho phép trục trặc thoáng qua có giới hạn, nhưng không coi lỗi lặp nhiều là ổn định. Các con số ở b là đề xuất mới; mốc phục hồi mạng 30 giây đã duyệt vẫn giữ riêng.

**Cả năm lựa chọn cùng áp dụng.** Không lựa chọn nào miễn lỗi mất/sai dữ liệu hoặc vi phạm riêng tư. Nối lại tự động không phải cứu bằng tay, nhưng gián đoạn vẫn tính theo Q5. Luôn ghi cả sự cố được miễn; thời gian sửa lỗi chưa biết, “ba ngày mới” chỉ là thời gian cần đo lại.

Có thể trả lời một dòng: **Q1=…, Q2=…, Q3=…, Q4=…, Q5=…**. Nếu đồng ý toàn bộ đề xuất: **Q1=a, Q2=b, Q3=a, Q4=a, Q5=b**. Chưa có câu trả lời thì giữ trạng thái **chưa chốt**.
