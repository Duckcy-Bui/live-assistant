# A11y bfc712cb — ĐẠT review nguồn; build/JVM/lint chờ REVOKE Q11

Candidate **bfc712cb9e735cfc4888d6ab3daa1ac4cf9e0cae**, nền **fe76486e443fbd4a3daaf41e0f88304d2a0bcd88**, evidence frontend **01ea9538**. Reviewer chỉ đọc nguồn, đối chiếu văn bản và tính trên hằng màu; không chạy mã ứng viên, suite, Gradle, lint, GPU hoặc thiết bị. Main vẫn FREEZE tại **0c1082a96da92ad37866a5383986ba7e70e4d055** sau khi khôi phục terminal.

**Không thấy blocker mới trong phạm vi nguồn đã giao.** Đây chưa phải kết luận reviewer build/JVM/lint hoặc nghiệm thu trợ năng.

## Phạm vi đã đọc

Đọc toàn diff **9 file** từ nền đến candidate, không chỉ tip `bfc712cb` (tip chỉ đổi Ghi chú M4 và tài liệu). Chuỗi gồm `3b10554e`, `544691d4`, `3141dedd`, `14618158`, `bfc712cb`. Nếu tích hợp sau khi mở FREEZE, cần giữ đủ thay đổi của chuỗi/nhánh; review này không xác nhận chỉ pick tip là đủ.

| Nguồn | Đối chiếu |
|---|---|
| `MainActivity.kt:164–169,275,290` | Heading/root traversal group, gộp chip trạng thái; tiêu đề/trạng thái chuyển xếp dọc, không thêm chữ. Nút/dialog có ngưỡng chiều cao 48/52dp, dialog minWidth48; thêm safeDrawing/IME và cuộn nội dung dialog. |
| `CaiDatActivity.kt:69–78` | Nhóm `selectableGroup`, cả hàng có `Role.RadioButton`, chọn và nhãn tên/mô tả cùng hàng; radio con `onClick=null` và xóa semantics trùng. Hàng minHeight48, callback chọn/giá trị selected giữ nguyên. |
| `GhiChuActivity.kt:166–178` | Cả hàng `toggleable` có caption hiện có và `Role.Switch`; giữ điều kiện `!busy && (masterNow || rows.state.enabled)`. Switch con không action và xóa semantics riêng. Thân callback đổi vị trí từ Switch sang Row, không đổi thao tác controller. |
| `GhiChuActivity.kt:160–289,301–314` | Nút Ghi chú/form M4/dialog min48 cả hai chiều, trường full width/minHeight56; heading/insets/cuộn. Xác nhận/token/cổng20/nguồn Tự ghi và điều kiện bật/tắt giữ theo nền; không tự bật nhớ. |
| `NutXoaKeyHaiBuoc.kt:39–53` | Nội dung dialog cuộn, nút xác nhận/hủy min48; thân xác nhận/hủy và nhãn cũ không đổi. |
| `KhungNoi.kt:48–49` | Nút native đổi minHeight44→48 và minWidth48 theo density; phần kéo/onTouch giữ nguyên. Không coi giá trị nguồn là phép đo hit target thực trên máy. |

Nhãn dùng chữ hiện có, không thêm contentDescription trùng. Thông báo thao tác thêm liveRegion polite; spinner Ghi chú bỏ semantics riêng khi đã có chữ trạng thái. Source không thêm liveRegion tự đọc nội dung ghi chú. Thứ tự composition được giữ ngoại trừ nhóm title/status xếp dọc; focus/TalkBack thực còn phải kiểm trên thiết bị.

Không đổi file copy `Cau*`/resources, AndroidManifest, controller/ledger/model/cấu hình/GO trong diff này. `SecureFlagPolicy.SecureOn` của các dialog Ghi chú giữ nguyên; không lấy đó làm bằng chứng privacy/recents runtime.

## Copy và callback

Đối chiếu riêng năm file UI: **37 token literal** giữ nguyên byte và **31 thân callback đặt tên** bằng nhau sau bỏ whitespace/comment: Main3, Cài đặt5, Ghi chú19, Xóa key4, Khung nổi0. Callback switch vẫn dùng tham số `value` ở cả nền và candidate; chỉ chuyển thuộc tính callback `onCheckedChange` sang `onValueChange` của Row.

Kết quả nằm ở `a11y-bfc712cb-voice/source-analysis.json`, có SHA từng nguồn và hash các thân đã đối chiếu. Đây là kiểm lexical có phạm vi kết hợp đọc diff, **không phải Kotlin AST hoặc chứng minh mọi hành vi/semantics runtime**; các lambda không đặt tên không được tính trong số31. Phần kéo Khung nổi được đọc qua diff riêng, không nằm trong số callback đó.

## Tương phản từ hằng màu nguồn

Tính độc lập từ RGB đục, không gọi helper Kotlin hay chạy test ứng viên:

| Cặp | Tỷ lệ |
|---|---:|
| Chữ nút cũ E8EAED / 2F8F84 | 3,236679:1 |
| Chữ nút mới 101214 / 2F8F84 | **4,812062:1** |
| Viền68717D / nền101214 | 3,796339:1 |
| Viền68717D / khối15181B | **3,603971:1** |
| Chữ phụ A3AAB4 / khối15181B | 7,609058:1 |
| Nhãn7FD8CC / ô1A1D21 | 10,145280:1 |

Các giá trị này hỗ trợ ngưỡng thiết kế trong nguồn cho cặp active đã đọc. Không thay bằng kết quả render/pressed/disabled/alpha/high contrast/system theme; độ tương phản toàn ứng dụng chưa được kiểm từ các hằng này.

## Còn chờ, không được nâng thành PASS runtime

- **Reviewer archive build, toàn JVM và lint: CHƯA CHẠY, chờ lead REVOKE Q11.** Sau REVOKE mới tạo archive đúng candidate, đối chiếu9 file rồi chạy các lệnh ở `android/tools/TRO-NANG.md`; lưu riêng report lint full và lint-a11y để tránh ghi đè artifact.
- Frontend báo 448 JVM test, lint full0error/9warning/1information và lint-a11y0error/3warning trong evidence01ea9538. Đây là số **producer gửi**, không phải lượt reviewer. Reviewer chưa kiểm lại archive/APK/JUnit/lint đó.
- Ba warning ClickableViewAccessibility tại các TextView kéo Khung nổi là giới hạn nguồn đã có từ nền; không sửa cử chỉ hoặc thêm click giả trong scope này. Cần kiểm thao tác với TalkBack trước khi kết luận về khả năng kéo/focus.
- TalkBack thứ tự/nhãn/đọc trùng/action, font200% ở360dp/landscape/IME, vùng chạm/tương phản render, privacy/recents/FLAG_SECURE/A06: **UNRUN**. Source có cuộn/insets/min bounds không chứng minh giao diện không vỡ.
- APK producer dựa trên fe764, chưa có pin schema2 `11820f87`; không dùng APK đó thay bằng chứng cho main đã có pin-time.

Review/report ở nhánh riêng `la-voice-review-a11y` từ freeze0c1082a9; không commit hoặc gộp main, không sửa production peer. Q12 chỉ dry-run trước đó, cấu hình đang dùng chưa được voice đổi sang3s; chờ Q11 xong và route lead riêng. Không API/key/adb/GPU/model/listener/CPU hog hoặc công việc nặng trong giai đoạn review nguồn.

Manifest nguồn `a11y-bfc712cb-voice/SHA256.json` SHA256 **75a67f9fe470cadf3d02ad5f56577c3573a256cea19e6ca537a91e99d4c3f20f**; đã readback SHA9 file candidate và5 file nền sau khôi phục, không chạy lại kiểm thử.
