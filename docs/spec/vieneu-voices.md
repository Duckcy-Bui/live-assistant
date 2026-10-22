# Chọn giọng VieNeu

Giọng đọc chính theo L-37 là **Ngọc Huyền**. Bảng này có **25 giọng**, lấy từ đúng danh sách của gói VieNeu 3.8.3 mà engine đọc; tên giữ nguyên hoa thường và dấu tiếng Việt. Vùng miền và nam/nữ là nhãn của gói, chưa phải đánh giá nghe của chủ dự án.

| Tên giọng / ID dùng trong cấu hình | Vùng miền | Nam/Nữ |
|---|---|---|
| Adam bựa | Bắc | Nam |
| Trúc Ly | Bắc | Nữ |
| Thiện Minh | Bắc | Nam |
| Mai Anh | Bắc | Nữ |
| Hải Đăng | Bắc | Nam |
| Thùy Dung | Nam | Nữ |
| Thiền Tâm Đức | Bắc | Nam |
| Ngọc Huyền | Bắc | Nữ |
| Quang Sơn | Trung | Nam |
| Ngọc Trân | Trung | Nữ |
| Minh Đức | Bắc | Nam |
| Phạm Tuyên | Bắc | Nam |
| Thái Sơn | Nam | Nam |
| Xuân Vĩnh | Bắc | Nam |
| Thanh Bình | Bắc | Nam |
| Ngọc Linh | Bắc | Nữ |
| Đoan Trang | Bắc | Nữ |
| Thục Đoan | Nam | Nữ |
| Minh Triết | Nam | Nam |
| Mỹ Duyên | Nam | Nữ |
| Quỳnh Anh | Bắc | Nữ |
| Đức Trí | Nam | Nam |
| Kim Thanh | Nam | Nữ |
| Adam | Nam | Nam |
| Quốc Tuấn | Bắc | Nam |

Trong gói gốc, giọng mặc định là **Hải Đăng**; dự án chọn **Ngọc Huyền**. **Minh Quân** là bí danh của Hải Đăng, không phải giọng thứ 26. Sao chép đúng tên ở cột đầu khi đổi cấu hình; bí danh được gói hỗ trợ nhưng dùng tên chính sẽ dễ đối chiếu hơn.

## Đổi giọng

Phần VieNeu đang được tích hợp ở T4.40. Khi mục tương ứng đã có trong `config/config.toml`, tìm `[[tts.chain]]` với `engine = "vieneu_local"`, rồi đổi `voice`, ví dụ:

```toml
voice = "Ngọc Huyền"
```

Dừng phiên, đợi tác vụ nền kết thúc rồi dừng máy chủ, sửa tên giọng và khởi động lại để áp dụng. Nếu chưa có mục VieNeu thì chờ bản cập nhật; không thêm khóa mà loader chưa hỗ trợ. Đổi giọng VieNeu không tự đổi giọng shop hoặc Piper dự phòng. Theo L-36, chưa thử câu có API cho tới khi la-lead mở lại; xem [hướng dẫn sử dụng](user-guide.md#đổi-giọng-hoặc-model).

## Nguồn danh sách

La-voice cung cấp `docs/spike/vieneu-voices.md`, commit **18f2bf1** trên nhánh la-voice. Đã đối chiếu đủ 25 tên/vùng/nam-nữ với `vieneu/assets/voices_v3_turbo.json` trong gói **vieneu 3.8.3**, chính danh sách engine dùng. Thẻ model nêu 23 giọng, còn bản gói này có 25; bảng dùng dữ liệu của bản gói, không tự thêm tên từ mô tả chung. Model: [VieNeu-TTS-v3-Turbo](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo), nguồn [VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS).

SHA-256 của tệp danh sách đã đọc: `e1f13cd2c2e0d29fdab5e15bfd7a30f3d7b768e6132bb43dd2b853f8efefdce9`.

TTS VieNeu chạy trong máy; nếu shop dự phòng được gọi thì chữ câu trả lời được gửi ra ngoài để đọc. Nhãn vùng miền không bảo đảm chất giọng hợp tai: chủ dự án chọn sau khi nghe, trong phạm vi thử đã được phép.
