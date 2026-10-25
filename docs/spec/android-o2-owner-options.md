# O2: ba lựa chọn cho nguồn ảnh tự quan sát Android

Nháp để lead hỏi owner, **chưa có lựa chọn được duyệt**, không code/quyền mới/thiết bị/ảnh/POST. Ngày 25/10/2026. Đọc nghiên cứu frontend `851b4feb` (`docs/spec/android-o2-adapter-research.md`, đọc bằng `git show 851b4feb:docs/spec/android-o2-adapter-research.md`; chưa có ở nền main này), O1 `df53f60f` và L-67/AO1–AO5. Các API dưới đây xét phạm vi Android34/35; chưa thử firmware A06.

**Đề xuất của brain: giữ tự quan sát Android tắt ở giai đoạn này (phương án3).** Nếu owner cần dùng sớm, xem phương án2 như một chức năng gửi ảnh có xác nhận từng lần, không gọi đó là tự quan sát đã đạt O1. Accessibility là một hướng nghiên cứu thêm, chưa phải cách sửa đủ cổng hiện tại.

## Điều không được suy diễn

MediaProjection có chế độ chia sẻ một app, loại system UI khi thực sự chọn chế độ đó; consent phải được cấp cho mỗi phiên capture. Điều này không tự cung cấp cho app nhận ảnh một chứng thư package/window của từng JPEG. [Hướng dẫn MediaProjection](https://developer.android.com/media/grow/media-projection).

Nghiên cứu `851b4feb` xác định API34/35 đang dùng không có binding package/cửa sổ nguồn; 12/16 hazard O1 thiếu bằng chứng CLEAR tổng quát. Đây là kết luận API/source, không phải đã đo A06. Một app trên cùng, một app được owner đặt tên, hoặc danh sách app cho phép đều không tự chứng minh app đó chính là nguồn projection. M2 chỉ lọc chữ, không che JPEG. Không đổi UNKNOWN thành CLEAR hoặc giả origin FIXTURE_HARNESS để mở cổng.

## So sánh để owner chọn hướng

| Phương án | Có thể đem lại | Quyền và dữ liệu mới | Rủi ro / giới hạn | Phải chốt trước khi làm |
|---|---|---|---|---|
| **1. Nghiên cứu AccessibilityService, có chủ đích và giới hạn** | Thêm tín hiệu package/window tương tác, sự kiện đổi cửa sổ; tăng khả năng chặn khi chuyển app hoặc gặp trường nhạy cảm được khai báo. | Owner phải bật dịch vụ trợ năng trong Settings; để xem cửa sổ cần capability đọc nội dung cửa sổ. Chỉ xử lý metadata cần thiết trong máy; không lưu text/tree, không dùng thao tác tự bấm. | Quyền rộng hơn MediaProjection, có thể tiếp cận nội dung app khác. Không bao trùm mọi cửa sổ/lớp nổi, không chứng minh sạch OTP/note/key trong pixels. Không ràng buộc chắc chắn cửa sổ trợ năng với JPEG đã chọn. | Chỉ duyệt một spike fixture để đo khả năng, chưa duyệt tự gửi. Cần chấp nhận quyền mới và xác định dữ liệu được đọc; nếu vẫn thiếu proof thì giữ O1 đóng. |
| **2. Xác nhận nguồn mỗi phiên; xác nhận ảnh cụ thể trước mỗi lần gửi** | Không cần trợ năng. Owner chọn nguồn, xem đúng ảnh tĩnh dự kiến gửi và chủ động đồng ý; không gửi tiếp ảnh mới bằng một xác nhận cũ. | Giữ consent MediaProjection, thêm thao tác xác nhận/copy riêng tư. Preview chỉ RAM, bảo vệ màn xem, không history/recents/log ảnh. | Xác nhận **chỉ đầu phiên** không bảo vệ các ảnh sau: owner có thể mở màn đăng nhập/OTP trong cùng app. Con người có thể bỏ sót bí mật. Đây là luồng có người duyệt, không còn tự quan sát khi im lặng. | Owner phải chấp nhận đổi phạm vi sản phẩm và rủi ro của ảnh tự chọn. Cần contract riêng `owner_confirmed_frame`; không gán16hazard CLEAR. Giữ cùng SHA/seq/epoch từ preview tới POST, đổi ảnh/nguồn thì hủy xác nhận. |
| **3. Hoãn tự quan sát app bất kỳ; chỉ tiếp lõi offline/nguồn hợp tác** | Giữ đúng cổng O1 hiện tại và tránh xin quyền rộng. Có thể tiếp policy/quota/TTL và thử app fixture do team kiểm soát; app nguồn hợp tác cung cấp dữ liệu có cấu trúc là hướng nghiên cứu sau. | Không quyền mới, không tự gửi ảnh. Các chức năng hỏi chủ động hiện có giữ phạm vi đã duyệt riêng. | Chậm có tính năng tự quan sát Android; fixture/app hợp tác không chứng minh dùng được trên app bất kỳ. | Owner xác nhận hoãn O2 live, vẫn làm các lát offline độc lập. Không coi kết quả fixture là proof runtime của MediaProjection. |

## Vì sao Accessibility không tự khép O1

`AccessibilityService.getWindows()` trả các cửa sổ người dùng có thể tương tác, không phải mọi cửa sổ; cần `canRetrieveWindowContent` và `FLAG_RETRIEVE_INTERACTIVE_WINDOWS`. Vì vậy không được chuyển inventory đó thành `windowsComplete=true` cho ảnh projection. [API AccessibilityService](https://developer.android.com/reference/android/accessibilityservice/AccessibilityService#getWindows()).

Node cung cấp `getPackageName()` và `getWindowId()`; đó là danh tính của node/window accessibility. **Suy luận thiết kế:** chưa có binding nguyên tử từ danh tính ấy sang đúng frame MediaProjection. Hơn nữa, thiếu node hoặc thuộc tính password không chứng minh ảnh không chứa bí mật. [API AccessibilityNodeInfo](https://developer.android.com/reference/android/view/accessibility/AccessibilityNodeInfo#getPackageName()).

Nếu owner chọn1: trước hết chỉ fixture, không mạng, kiểm app/display picker, split-screen, IME, overlay/dialog, secure view, khóa/thu hồi, callback trễ, cùng package nhưng đổi nội dung và ảnh chờ trong queue. Kết quả phải chỉ rõ tín hiệu nào đủ chặn, tín hiệu nào vẫn UNKNOWN. Không cần và không đề xuất root, đọc extra riêng của hệ thống hoặc quyền OEM.

## Câu hỏi ngắn để lead đưa owner

“Trên A06, quyền chia sẻ màn hình hiện chưa cho ứng dụng xác minh đủ nguồn ảnh và màn nhạy cảm để tự gửi an toàn. Anh/chị chọn: **(3) hoãn tự quan sát, tiếp việc offline**; **(2) xem và xác nhận từng ảnh trước khi gửi**; hay **(1) cho nghiên cứu thêm quyền trợ năng, chưa tự gửi ảnh**?”

Nếu chọn2: “Anh/chị đồng ý việc xác nhận mỗi ảnh thay cho tự quan sát liên tục, và ảnh được chọn có thể gửi ShopAIKey?” Nếu chọn1: “Anh/chị đồng ý quyền trợ năng có thể đọc thông tin cửa sổ/app khác chỉ để nghiên cứu trên fixture; nếu chưa chứng minh đủ thì tính năng vẫn tắt?” Copy cuối do PO chốt, các ô quyết định vẫn để trống.

Không phương án nào tự đổi trần12xem/6nói/24xin khung, quỹ400đ/giờ trong7000đ, hold20đ, GO hay ledger pending/unknown. Thiết kế nguồn và phê duyệt riêng tư phải được chốt trước khi nối mạng; kế hoạch này không lập GO.

## Kiểm tài liệu

Đối chiếu source nghiên cứu851b4feb + API chính thức ở ba link trên; phân biệt nguồn có tín hiệu với proof đủ, và đề xuất với quyền đã duyệt. Chỉ tài liệu; không JVM/build/adb/MediaProjection/Accessibility runtime. Main Q11 đang freeze, commit này ở nhánh riêng, không gộp.
