# Android unavailable — kiểm chữ nguồn theo mục 6.9

**ĐÚNG trong phạm vi câu chữ và đường hiển thị được rà.** Không thấy lộ nội dung/ID ghi chú hoặc lý do chặn chi tiết trong hàng mới hay hộp xóa; không có lệch nguyên văn cần frontend sửa. Đây là source-only, không phải nghiệm thu UI/Android FS hoặc khép toàn bộ chức năng retention.

Nguồn khóa: frontend **`2e310d2aef893a2da7028b2eee994ae9f02a575b`**, đối chiếu PO **`0e830b88cb42772fe2c5b409528f33e091a90df0`**, `docs/spec/android-ui-copy.md` §6.9 và phần xóa kế thừa §6.7.4. Đọc delta 5 tệp nguồn, controller xóa liên quan và test chữ/nhánh mới; không sửa code, không thực thi Kotlin/JVM/build/app/API/adb/GPU hoặc đọc note thật.

Các đường dẫn/số dòng dưới thuộc `android/app/src/main/java/vn/live/assistant/nho/` ở nguồn khóa.

| Điểm kiểm | Bằng chứng và kết quả |
|---|---|
| Nguyên văn mới | `CauNho.kt:36`–`39`: hai hằng và hai hàm mẫu khớp nhãn một hàng/nhiều hàng, mô tả một câu dấu chấm phẩy, câu đếm “Trong số này…”. Nút Xóa ghi chú dùng lại hằng dòng22, không tạo biến thể khác. Đã kiểm văn bản bằng Python stdlib, không gọi hàm Kotlin. |
| Đánh số, không in ID | `GhiChuActivity.kt:212`–`215`: số là `index+1` của danh sách hiện tại, chỉ thêm khi có nhiều mục. `key(n.id)` và callback xóa dùng ID nội bộ; không đưa ID vào Text, nhãn trợ năng hoặc chuỗi thông báo. Số thứ tự không thay ID xóa. |
| Chỉ nhãn/mô tả/xóa | `GhiChuActivity.kt:299`–`305`: composable hàng chỉ nhận thứ tự/cờ/nút/callback; chỉ vẽ nhãn chung, mô tả chung và Xóa ghi chú. Không nhận MemoryNote, title/content/scope/session/ngày; không có Xem/Sửa, nguồn hoặc Hết hạn cho hàng này. Không thấy thêm đường log/semantics lộ ID/nội dung trong delta. |
| Xóa hai bước | `GhiChuActivity.kt:115`–`123`, `271`–`293`: bấm Xóa mới mở một hộp, Xác nhận xóa mới gọi controller; Hủy đóng/xóa token. Tiêu đề/nội dung/phạm vi xóa/thành công/lỗi dùng lại §6.7.4; không lấy title hoặc lý do unsafe để đưa vào hộp. |
| Cùng tập/snapshot | `DanhSachGhiChu.kt:7`–`23`: tổng là hợp ID duy nhất của notes+unavailable, hàng unavailable loại trùng ID. Số tổng và số unavailable chụp từ cùng snapshot truyền vào token; nội dung toàn hồ sơ thêm câu đếm đúng sau câu chính, chỉ khi số unavailable>0. Không lấy danh sách mới đang tải hoặc dùng thiếu dữ liệu thành0. Controller `QuanLyGhiChu.kt:30`–`50` kiểm hồ sơ/ID, giữ epoch/xác nhận, không tự retry. Đây là đọc đường nguồn, chưa chạy kiểm race/ghi bền. |
| Rỗng/lỗi/tắt | `DocDanhSachGhiChu.kt:11` dùng tổng để xét rỗng, chỉ khi đọc thành công; bắt đầu/lỗi bỏ kết quả cũ. `GhiChuActivity.kt:203` không báo rỗng khi chỉ còn unavailable. Mục xóa không phụ thuộc cờ master/profile; vẫn không mở quyền xem/sửa của hàng này. Lỗi I/O/xóa chưa rõ dùng câu chung, không echo exception hoặc bí mật. |
| Giới hạn 20 | `TaoGhiChu.kt:18`, `GhiChuActivity.kt:195`–`196` đều dùng tổng có unavailable; câu đầy hiện có không bị đổi. Nhận xét này chỉ xác nhận cách nối nguồn theo copy, không thay QA probe tích hợp hoặc nghiệm thu kho. |

Không có lời hứa tóm tắt/gửi/khôi phục ghi chú bị chặn. Chỉ bản đọc được đi vào đường xem/sửa sẵn có; review không khẳng định bộ lọc bắt được mọi bí mật hoặc đánh giá lại toàn kho M1. Đã đọc `CauNhoTest.kt` và `GhiChuKhongHienThiTest.kt` để đối chiếu ca một/nhiều mục, snapshot, lỗi/rỗng, cờ tắt và tổng20; **PO không chạy các test**, không nhận số người làm thành số reviewer.

## Pin nguồn đã đọc

- `CauNho.kt`: SHA256 `29852a960000c54bf60490d10b8d3960b10aa6aff0553fa6927c2427c526002f`.
- `DanhSachGhiChu.kt`: SHA256 `5799c2f58ed8fe47e1963cea182ff903a173639a3783a528d97f17b46b3a969b`.
- `GhiChuActivity.kt`: SHA256 `ac6fa54ff054de53c979da0449c8c4ea6bbe962f0cb1cf366dc03b0222823685`.

Bước tiếp: lead/QA kiểm phần kho, count, tích hợp và quyết gộp; UI/đọc màn hình/recents/chụp thật trên A06 vẫn chưa kiểm trong lượt này. Không đổi cờ hoặc cấp GO từ verdict ĐÚNG về chữ.
