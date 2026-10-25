# Rà chữ M3 Android — nguồn 404b8a71

**Cập nhật kiểm lại:** E-01 **ĐÚNG và khép ở mức nguồn** trên `923d68b7` + `0f3d2059`, HEAD bằng chứng `1a3ee976`; xem phụ lục cuối. Kết luận SAI bên dưới giữ nguyên cho bản cũ `404b8a71`, không phải verdict của bản đã sửa.

Nguồn ghim `404b8a71f107a6ecbf40300a58d39d49e269df5e`, nhánh frontend `la-android-memory-ui`. Đối chiếu nguyên văn PO `a4ac31116c33aed0bab502ab24c3ff3754b0c254`, `android-ui-copy.md` mục 6.7; ba câu bổ sung xem nguồn `73482fc1`. Nhánh report từ main `0d42ef3ec1176c7d9492eeed4019d8f28fc604e3`. Chỉ đọc Git và đối chiếu văn bản; không build/test/app/A06/API.

**Kết luận: SAI một điều kiện hiển thị (E-01) của mục 6.7.1. Phần nguyên văn các câu 6.7 là ĐÚNG; không thấy câu hứa tạo tóm tắt hoặc gửi dữ liệu.** Cần frontend sửa điều kiện hiển thị câu rỗng rồi gửi hash để rà lại. Đây là phát hiện nguồn, chưa chạy tái hiện UI.

## E-01 — câu rỗng cũ vẫn hiện khi đang đọc lại hoặc đọc lỗi

Tệp `android/app/src/main/java/vn/live/assistant/nho/GhiChuActivity.kt`, số dòng tại commit ghim:

- Dòng **130–143**: chỉ cần `listing` còn tồn tại, `selected == null`, `rows.notes.isEmpty()` là vẽ **“Chưa có ghi chú.”**. Chưa có điều kiện lần đọc hiện tại đã thành công/không lỗi/không bận.
- Dòng **179**: bấm **Thử lại** xóa lựa chọn và thông báo, gọi `chay { tai(profile) }`, nhưng giữ `listing` cũ.
- Dòng **82–94**: `chay` đặt `busy=true`, nhận lỗi thành thông báo; không làm mất kết quả danh sách cũ. `tai` ở **98–100** chỉ thay `listing` sau khi đọc trả thành công.

**Tình huống suy từ đường nguồn:** lần đầu đọc thành công được danh sách rỗng → bấm Thử lại → lần đọc mới đang chờ thì câu rỗng cũ vẫn đủ điều kiện hiện; nếu lần đọc đó ném `storage_error`, thông báo lỗi đã được gán nhưng danh sách rỗng cũ vẫn đủ điều kiện hiện cạnh lỗi. Mục 6.7.1 chỉ cho câu rỗng khi đọc thành công, đồng thời dặn không dùng câu trống khi đọc lỗi/chưa đọc xong.

**Đề nghị:** quản lý rõ trạng thái/kết quả của lần đọc hiện tại; chỉ dùng câu rỗng khi xác nhận thành công của chính lần đó. Nếu giữ dữ liệu cũ trên màn, đừng dùng nó để kết luận lần đọc mới rỗng. Không tự thay chuỗi đã chốt hoặc biến lỗi thành danh sách trống.

**Ca cần frontend/QA kiểm, PO chưa chạy:** từ kết quả rỗng cũ, giữ tác vụ đọc lại chưa xong → không có câu rỗng; tác vụ lỗi → có lỗi đọc và không câu rỗng; tác vụ thành công rỗng → mới hiện câu rỗng. Giữ ca ban đầu chưa có danh sách và ca đổi hồ sơ. Đây là yêu cầu kiểm có ý nghĩa về trạng thái, không phải đề nghị chạy API hoặc cài A06.

## Các phần nguyên văn và phạm vi đã đúng ở mức nguồn

| Nguồn tại 404b8a71 | Kết quả đối chiếu |
|---|---|
| `nho/CauNho.kt:5`–`33` | 29 chuỗi hằng: **28 khớp nguyên văn mục 6.7**. Hằng `HAN` là câu giữ 30 ngày/xem không gia hạn/dọn khi mở lại đã có nguyên văn trong review PO `73482fc1` mục 3; không phải câu mới chưa rõ nguồn. |
| `nho/CauNho.kt:34`, `45`–`48` | Sáu nhãn Tên việc/Mục tiêu/Việc đã ghi nhận/Việc còn dở/Bước tiếp theo/Điều chưa chắc và ba nhãn nguồn khớp. Không biến “Trợ lý đã nói” thành “Bạn đã xác nhận”. |
| `nho/CauNho.kt:36`–`44` | Mẫu hồ sơ đang xem, hạn, lưu/xóa thành công, khóa hồ sơ, tiêu đề/nội dung xác nhận xóa khớp 6.7. Hai hàm `bat`/`tat` tại dòng 35/40 kế thừa câu bật theo hồ sơ và tắt vẫn giữ bản cũ trong `73482fc1`; không hứa tạo note/tóm tắt tự động. |
| `nho/CauNho.kt:50`–`58` | Lỗi đọc/lưu không xác minh, nội dung không hợp lệ, xung đột và xác nhận hết hiệu lực dùng đúng câu, không echo mã lạ. Lỗi xóa được nhánh riêng ở Activity, không dùng lỗi đọc như thể xóa thành công. |
| `caidat/CaiDatActivity.kt:89`–`90` | Nút mở dùng `CauNho.MO`: “Xem ghi chú”. Hủy/Đóng dùng lại câu đã có của `CauCaiDat`, không có lệch dấu/chữ. |
| `nho/GhiChuActivity.kt:152`–`176`, `185`–`205` | Xóa một bản/toàn bộ có một hộp Xác nhận xóa/Hủy. Chỉ đặt thông báo thành công sau controller trả; nhánh lỗi dùng chưa xác minh/xung đột. Hồ sơ vẫn giữ lại; lời nhắc không thu hồi dữ liệu đã gửi không phải lời hứa sẽ gửi. |
| `nho/GhiChuActivity.kt:124`, `168`–`169`; `nho/QuanLyGhiChu.kt:21`–`27` | Cờ tổng tắt dùng câu cờ tổng; hồ sơ tắt dùng câu theo hồ sơ; nút sửa bị khóa theo cờ. Lưu kiểm lại cờ trước gọi kho, giữ bản cũ/nguồn đã đọc. Chỉ kết luận đường nguồn, chưa kiểm thay cờ/race trên UI thật. |
| `nho/GhiChuActivity.kt:209`–`229` | Hạn lấy từ `expiresAt` với ngày giờ địa phương. Form giữ nguồn mục cũ; mục mới thêm trong sửa bản hiện có là user_reported theo controller. Không có nút tạo note hoặc gọi model. |

`PHAM_VI`: **“Xem, sửa và xóa ở màn này chỉ diễn ra trên điện thoại, không gọi model.”** là câu phủ định gọi dịch vụ, khớp copy. Trong đường Activity → controller được đọc không có lời hứa/nút tóm tắt, tạo note, POST hoặc đọc thành tiếng; không lấy nhận xét này thay một cuộc rà đầy đủ mọi dependency hay nghiệm thu riêng tư end-to-end.

## Pin và giới hạn

- `CauNho.kt`: `453b276cd971d6e36fa1ace2af2c71339c8be63cb7514d1f4fe666b042e3d4da`.
- `GhiChuActivity.kt`: `74b55ab2407908bce454e66171d631cdb88da94cb9ff55d360a976d667d616f5`.
- `QuanLyGhiChu.kt`: `1209ab036a4b63252de437175bf2f8beda1ea94dda9a47b1f24ddf58544507cf`.

Đã đối chiếu chuỗi trực tiếp, mẫu chèn tên/ngày/số lượng, nhãn nguồn, các nhánh gọi thông báo và ví dụ trạng thái E-01. Không sửa code/frontend/worktree peer, không thực thi Kotlin, Compose, JVM, test, model hoặc dữ liệu thật. Chưa kiểm render tiếng Việt, chụp/recents, cờ/Prefs/kho Android thực, âm thanh hoặc A06. Report này chưa khép E-01; cần hash mới và review nguồn sau sửa.

## Phụ lục — kiểm lại E-01 trên bản sửa, 25/10/2026

**ĐÚNG — khép E-01 ở mức source-only theo 6.7.1.** Chuỗi sửa `923d68b7902c583810a67d512c0985e4463f75b0` → `0f3d205932965e59e3d0ad66a5dac12014b460e5`; HEAD bằng chứng `1a3ee9763ddae759f34082647b589be7e4fc9782`. Không sửa verdict lịch sử của `404b8a71`.

| Nguồn mới | Đối chiếu điểm E-01 |
|---|---|
| `DocDanhSachGhiChu.kt:9`–`12` | Tách chưa đọc/đang đọc/thành công/lỗi. `hienRong` chỉ true nếu trạng thái thành công và kết quả rỗng; bắt đầu đọc tăng số lần, bỏ kết quả cũ ngay. |
| `DocDanhSachGhiChu.kt:13`–`18` | Kết quả/lỗi chỉ nhận khi đúng lần và hồ sơ đang chờ. Lỗi xóa kết quả; callback cũ hoặc thành công muộn sau lỗi không biến thành rỗng. |
| `GhiChuActivity.kt:72`–`73`, `103`–`111` | Activity dùng kết quả từ state mới, gọi batDau trước chờ I/O, thành công/thất bại cập nhật đúng state. Không lấy listing cũ làm kết quả đọc hiện tại. |
| `GhiChuActivity.kt:83`–`99`, `137`–`139` | Thao tác mới xóa thông báo cũ; lỗi đọc chuyển state lỗi. Đổi hồ sơ xóa kết quả cũ và đi cùng đường đọc mới. |
| `GhiChuActivity.kt:154`–`155` | Chỉ vẽ “Chưa có ghi chú.” khi `!busy` và `docDanhSach.hienRong`. Đang đọc hoặc lỗi không có nhánh câu rỗng. |
| `CauNho.kt`, `QuanLyGhiChu.kt` | Hai tệp giữ **nguyên byte so với 404b8a71**. Không đổi câu đã chốt hoặc thêm lời hứa tóm tắt/gửi để chữa lỗi trạng thái. |

Đã đọc đủ **8 test hồi quy mới** trong `DocDanhSachGhiChuTest.kt`: ban đầu/đang đọc, retry từ rỗng đang chờ, retry lỗi, retry thành công rỗng, đổi hồ sơ, callback cũ cùng hồ sơ, lỗi đọc khác, thành công có note. Đây là đối chiếu nội dung test, **PO không chạy test**. Báo cáo frontend `android/evidence/memory-m3-e01-0f3d2059/README.md` ghi archive cuối 410 JVM/0 fail-error-skip, lint 0 lỗi/9 cảnh báo; các số đó là bằng chứng người làm, không phải số PO chạy độc lập.

Pin mới: Activity SHA256 `55788606a9109fabaa3d0f893bb71fde13d316ffcea667693890676d0d989dca`; state SHA256 `259b96bcd354dc6e4a9b9549a1dc522c3dcea4445bbc40ea8a5f5e150c2eb5c2`. APK frontend ghim `0892cab6ea76477568703031c31d0f0678a61297a516aefcfd3547ecc3121abc`, chưa cài/kiểm A06 trong lần rà này. Khép E-01 nguồn không phải duyệt merge, chứng minh render/recents/FS trên Android, cấp GO hoặc bật cờ. Không API/build/JVM/probe/thiết bị, không sửa code frontend.
