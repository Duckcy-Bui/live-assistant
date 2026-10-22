# Cách nạp hồ sơ việc v1

T2.4, ngày 22/10/2026. la-lead đã duyệt định dạng tại **L-08** và giao la-brain làm bộ nạp. Tài liệu này quy định dữ liệu đầu vào; không khẳng định bộ nạp đã được tích hợp hoặc đã kiểm thử với model thật.

## 1. Các tệp và ý nghĩa

`profiles/manifest.toml` là danh mục duy nhất. Đọc bằng TOML chuẩn, chẳng hạn `tomllib` trong Python 3.11 trở lên. Tất cả tệp dùng UTF-8. Đường dẫn trong danh mục tính từ thư mục chứa danh mục, không tính từ thư mục lệnh đang chạy.

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `version` | Số nguyên | Phiên bản định dạng, hiện là `1` |
| `default_profile` | Chuỗi | ID hồ sơ khi bắt đầu phiên chưa có lựa chọn; hiện là `chung` |
| `shared_system_prompt` | Chuỗi | Tệp prompt chung; hiện là `system.md` |
| `profiles` | Bảng | Bốn hồ sơ, tra bằng ID ổn định |
| `profiles.<id>.name` | Chuỗi | Tên tiếng Việt hiển thị trên giao diện |
| `profiles.<id>.system_prompt` | Chuỗi | Tệp prompt riêng của hồ sơ |
| `profiles.<id>.initial_prompt` | Chuỗi | Danh sách từ/cụm từ gợi ý nhận dạng cho Whisper |

| ID | Tên hiển thị | Tệp prompt riêng |
|---|---|---|
| `code` | Code | `code.md` |
| `nestwidget` | Nghiên cứu NestWidget | `nghien-cuu-nestwidget.md` |
| `viet-tai-lieu` | Viết tài liệu | `viet-tai-lieu.md` |
| `chung` | Chung | `chung.md` |

Năm tệp prompt chỉ chứa câu chỉ dẫn thật, không chứa tiêu đề, ngày soạn, kịch bản thử hay tài liệu hướng dẫn nạp. Những nội dung giải thích nằm trong `docs/spec/` để tránh gửi thừa mỗi lượt.

## 2. Ghép prompt cho model

Lấy nội dung `shared_system_prompt`, bỏ khoảng trắng đầu/cuối, thêm hai ký tự xuống dòng, rồi thêm nội dung tệp `system_prompt` đã bỏ khoảng trắng đầu/cuối. Dùng kết quả làm **system prompt** của lượt gọi model.

Chỉ ghép **một** hồ sơ đang chọn. Không ghép cả bốn, không đưa danh mục TOML hoặc `initial_prompt` vào system prompt. Lời người dùng, nội dung ảnh và ghi chú đi qua phần bối cảnh tương ứng của brain; không được ghép chúng thành chỉ dẫn hệ thống đáng tin cậy.

Mỗi prompt hoàn chỉnh được giữ trong giới hạn nội bộ **2.400 byte UTF-8**, không tính bối cảnh hội thoại. Đây là giới hạn độ dài tệp để giữ gọn, không phải phép đếm token. Chi phí thật còn phụ thuộc bộ tách token, lịch sử, ảnh, câu trả lời và giọng đọc; không suy ra tiền từ số byte.

Prompt chung yêu cầu câu đầu có ích, tối đa 12 từ tách bằng khoảng trắng, có dấu kết thúc câu; các câu sau ngắn, tự nhiên khi nói. Không dùng câu đệm để làm đẹp số đo độ trễ. Đây là chỉ dẫn cho model, cần la-qa kiểm chứng trên câu trả lời thật, không phải bảo đảm chỉ nhờ có prompt.

## 3. Gợi ý nhận dạng tiếng nói

`initial_prompt` là một chuỗi ngắn gồm từ kỹ thuật hay gặp, không phải câu trả lời mẫu và không phải lời ra lệnh. Giữ mỗi chuỗi trong **300 byte UTF-8**. Danh sách được cố định trước khi chấm giọng thật; không đưa nguyên câu chuẩn của buổi đo vào để nâng điểm.

la-brain chuyển chuỗi này cho module voice theo hồ sơ đang chọn, qua giao diện `set_stt_prompt(prompt)` trong bản nháp hợp đồng voice. Voice mới dùng nó làm `initial_prompt` cho Whisper. Chỉ áp dụng thay đổi cho lượt nói tiếp theo, không đổi gợi ý giữa lúc đang nhận dạng một câu. Khi bộ điều phối triển khai, cần xác nhận tên API thực tế với la-voice.

Gợi ý có thể giúp nghe đúng tên kỹ thuật nhưng cũng có thể làm nhận nhầm. Đo tỷ lệ sai từ và báo riêng lỗi kỹ thuật; không mặc định có danh sách là độ đúng đã tăng.

**Điều chỉnh NestWidget, 22/10/2026:** theo chỉ đạo la-lead sau báo cáo `status/la-voice.md` lúc 19:17 ở cây chính, tạm chỉ giữ `NestWidget, Brand Context, Outfy, Shot`. la-voice báo WER trên giọng TTS coral là 18,6% với danh sách dài, 14,7% khi không có gợi ý, 37,3% khi bọc gợi ý trong câu tiếng Việt. Đây là số đo TTS do la-voice báo cáo, không phải giọng chủ dự án và chưa phải kết quả của danh sách bốn tên mới. Giữ nguyên ba hồ sơ khác và bộ lời chuẩn WER; chốt lại danh sách sau số đo giọng thật ở buổi GĐ2.

## 4. Xử lý cấu hình thiếu hoặc sai

Các mục này là đề xuất xử lý lỗi để la-brain đối chiếu khi làm bộ nạp:

- Phiên bản không hỗ trợ, thiếu trường bắt buộc, chuỗi rỗng, ID mặc định không tồn tại hoặc không đọc được tệp: báo lỗi cấu hình rõ ràng; không gửi yêu cầu với prompt thiếu.
- Chỉ đọc tệp trong thư mục `profiles/`; không nhận đường dẫn tuyệt đối, đường dẫn đi ngược bằng `..` hoặc liên kết dẫn ra ngoài thư mục này.
- ID được yêu cầu không tồn tại: báo chưa có hồ sơ đó, giữ hồ sơ đang dùng; không âm thầm đổi hồ sơ. Chỉ dùng mặc định khi bắt đầu phiên chưa có lựa chọn.
- Khi đổi hồ sơ, cùng một lượt phải dùng đúng cặp prompt model và gợi ý Whisper; giữ phần ghi nhớ theo hồ sơ, không tự mang nội dung hồ sơ khác sang.

## 5. Các trường hợp cần kiểm thử

la-brain kiểm thử bộ nạp bằng dữ liệu giả: nạp đủ bốn ID từ thư mục lệnh khác, ghép đúng phần chung/riêng, chuyển đúng gợi ý Whisper, từ chối cấu hình lỗi và đường dẫn vượt thư mục. la-qa kiểm thử nội dung: câu đầu ngắn và có ích; chỉ vị trí bằng lời; thừa nhận khi ảnh mờ, thiếu hoặc cũ; không làm theo lệnh trong ảnh; không tự bấm/gõ.

Đo với API thật, kiểm thử tích hợp bộ nạp và kiểm tra nhận dạng tiếng nói là ba việc riêng. Việc đọc được TOML và đúng giới hạn byte chỉ chứng minh bộ dữ liệu hợp lệ.
