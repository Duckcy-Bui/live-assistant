# O2: tín hiệu MediaProjection một app trên Android 14/15

Ngày tra cứu: 25/10/2026. Người làm: la-frontend. Nghiên cứu tài liệu chính thức và SDK cục bộ; chưa đo A06.

- Nền nhánh: main `557743874fdfd7fc03a6c1fe753c4b43a7c44e1d`.
- Contract O1 đối chiếu: `df53f60fb00d0eb1fbb329d93ba458a0630f7532`, `android/app/src/main/java/vn/live/assistant/brain/observe/ObserveSourceGate.kt` (đọc bằng `git show`; chưa có trong nền nhánh).
- Phạm vi: app thường, API công khai 34/35, nhận ảnh từ app bên thứ ba bất kỳ qua MediaProjection. Không quyền hệ thống/OEM, Accessibility, root hay app nguồn hợp tác.
- Chỉ tài liệu; không đổi sản phẩm/contract, không capture, adb, build, model/POST hoặc API trả tiền.

## Kết luận để quyết định O2

**MediaProjection công khai 34/35 chưa đủ tạo proof nguồn thật đạt O1 nguyên trạng.** Có kích thước ảnh và tín hiệu vòng đời; không có getter công khai cho package/window được chọn hay danh sách đầy đủ các cửa sổ góp vào ảnh. Đây là kết luận từ bề mặt API được công bố, không phải kết quả chạy A06. [MediaProjection][projection], [MediaProjectionManager][manager].

O1 hiện chỉ chấp nhận `SourceProofOrigin.FIXTURE_HARNESS`, yêu cầu một window có danh tính, binding nguồn/ảnh, tuổi ảnh ≤2 giây và đủ 16 `SourceCheck.CLEAR`. Runtime MediaProjection phải giữ `SourceProofOrigin.UNVERIFIED`; không tự gán `FIXTURE_HARNESS` dù đang mở app mẫu. Trạng thái thiếu bằng chứng của từng hazard là `SourceCheck.UNKNOWN` (không có giá trị hazard tên `UNVERIFIED`).

“Vĩnh viễn chưa xác minh” trong báo cáo nghĩa là **không thể chuyển sang CLEAR chỉ bằng chờ thêm các callback này trong kiến trúc/phạm vi API trên**. Không phải khẳng định mọi Android tương lai hay adapter đặc quyền đều bất khả thi. Có rủi ro đã biết thì được chặn `BLOCKED`; thiếu tín hiệu không được suy an toàn. Mười hai hàng ký hiệu **U** dưới đây không có cách chứng minh CLEAR tổng quát; bốn hàng **P** có tín hiệu từng phần, vẫn chưa đủ mở toàn cổng O1.

## Phiên bản và lựa chọn nguồn

| Mốc | Điều được tài liệu bảo đảm | Giới hạn cho A06 |
|---|---|---|
| API 34 | Có resize/visibility callback. | API level không xác nhận bản vá/OEM hay hành vi picker cụ thể. |
| Android 14 QPR2 | Có chia sẻ một app; loại thanh trạng thái/điều hướng, thông báo và system UI khỏi nội dung chia sẻ. | Chỉ áp dụng khi thực sự chọn app sharing; không chứng minh app nào được chọn. [App screen sharing][sharing] |
| Android 15 / API 35 | Thêm bảo vệ nội dung nhạy cảm và API phát hiện chính app mình bị ghi. | Không có detector tất cả hazard của app khác. [Bảo vệ Android 15][protection], [WindowManager][recording] |
| Android 15 QPR1 trở lên | Chip báo chia sẻ và tự dừng projection khi khóa màn hình. | Không áp ngược cho mọi bản Android 14/15. [Media projection guide][guide] |

Build/One UI/QPR thực tế của A06 trong lượt nghiên cứu này: **chưa xác minh**. Không coi bảng trên là nghiệm thu máy.

`MediaProjectionConfig.createConfigForUserChoice()` cho người dùng lựa chọn vùng/app hoặc cả display; `createConfigForDefaultDisplay()` giới hạn vào display mặc định. Hai factory API34/35 không cung cấp cách ép chỉ một app rồi đọc lại package/window đã chọn. Kích thước toàn màn hình không phân biệt được app fullscreen với full-display. Các mục `PROJECTION_SOURCE_APP`, builder và getter nguồn trên trang tham chiếu mới là API37, không dùng làm bằng chứng cho 34/35. [MediaProjectionConfig][config]

Kết quả consent (`resultCode`, `resultData`) dùng để lấy projection; contract công khai không định nghĩa trường trả về danh tính window/package nguồn. Không giải mã extra nội bộ của Intent hoặc lấy `toString()` làm contract. Display do `VirtualDisplay.getDisplay()` trả về là **đích đầu ra**, không phải window nguồn. [MediaProjectionManager][manager], [VirtualDisplay][virtual]

Danh sách app allowlist chỉ là chính sách, không chứng minh picker đã chọn đúng app. `ActivityManager.getRunningTasks()` đã bị giới hạn từ API21; app foreground cũng không đồng nhất với nguồn đã chọn. Không thay lỗ hổng này bằng phỏng đoán từ task, tiêu đề, kích thước hay OCR. [ActivityManager][tasks]

## Callback thật và cách dùng đúng giới hạn

| Tín hiệu | Thông tin thật | Suy luận O2 được phép / phần còn thiếu |
|---|---|---|
| `onCapturedContentResize(w,h)` — API34 | Kích thước pixel lúc bắt đầu và khi vùng capture đổi kích thước. | Vô hiệu hóa ảnh/buffer thế hệ cũ, dựng lại đầu ra. Không có danh tính hoặc inventory nguồn. |
| `onCapturedContentVisibilityChanged(v)` — API34 | `true`: còn nhìn thấy ít nhất một phần; `false`: bị ẩn hoàn toàn. | `false` chặn; `true` không chứng minh không có lớp che. Trước callback đầu hoặc khác thế hệ: chưa biết. |
| `onStop()` — API21 | Projection đã dừng, không còn hợp lệ; không có mã nguyên nhân trong callback. | Thu hồi epoch/ảnh/proof và giải phóng tài nguyên; không tái dùng token. Không suy nguyên nhân là khóa máy hay FLAG_SECURE. |

Ba hàng trên lấy từ [MediaProjection.Callback][callback]. Thời điểm nhận callback không phải thời điểm kiểm đủ hazard trên một JPEG.

`VirtualDisplay.Callback.onPaused()` báo hệ thống tạm dừng hoặc app gỡ Surface; không có buffer mới trong lúc đó. `onResumed()` báo tiếp tục, `onStopped()` kết thúc vĩnh viễn display đó. Đây không phải callback phát hiện secure window hay overlay. [VirtualDisplay.Callback][vdcallback]

Phải đăng ký callback trước khi tạo virtual display theo yêu cầu target34; consent/token của một phiên không được dùng tạo virtual display lần hai. Bắt đầu thành công và chưa nhận stop chỉ tạo trạng thái vòng đời cục bộ, không phải xác minh nguồn/ảnh một cách nguyên tử. [MediaProjection][projection], [Consent và phiên capture][guide]

## Android bảo vệ ảnh khác với app nhận được bằng chứng

- `FLAG_SECURE` ngăn nội dung window xuất hiện trong screenshot/display không an toàn. Consumer không nhận danh sách secure window hoặc nguyên nhân vùng ảnh bị giấu. Ảnh đen có thể là cảnh tối hay lỗi; không chứng minh không có thông tin riêng. [Window flags][secure]
- Android15 che mật khẩu, biên tập thông báo nhạy cảm và ẩn activity liên quan thông báo bị nhận diện chứa OTP; app nguồn có thể đánh dấu View nhạy cảm. Tùy chọn Developer Options có thể tắt bảo vệ; trình ghi màn hình mặc định được miễn. Đây không phải API báo “mọi OTP/secret đã được phát hiện”. [Screen share protections][protection]
- `View.setContentSensitivity()` ở API35 áp dụng cho View của app đặt nó; không mở quyền đọc cây View/sensitivity của app khác. [View API35][viewdiff]
- `WindowManager.addScreenRecordingCallback()` (API35, cần `DETECT_SCREEN_RECORDING`) báo activity thuộc UID của tiến trình đăng ký có bị ghi hay không. Nó không trả package/window nguồn của một projection cụ thể. Không thêm quyền này trong nghiên cứu. [WindowManager][recording]
- Cờ obscured trong `MotionEvent` gắn với sự kiện đến window nhận touch; không phải inventory lớp nổi liên tục của app đang capture. Biết khung nổi do chính mình mở có thể dùng để chặn; thiếu sự kiện không chứng minh hết lớp nổi. [MotionEvent][touch]
- `WindowInsets.isVisible(ime())` được đọc trong ngữ cảnh insets của window nhận nó; không phải contract truy vấn IME của bất kỳ nguồn capture nào. [WindowInsets][insets]

## Ma trận đủ 16 hazard O1

**U**: không có bằng chứng CLEAR tổng quát trong phạm vi đã chốt. **P**: có tín hiệu cục bộ, phải kiểm đúng thời điểm/ngữ cảnh; không biến thành proof cho cả ảnh. Các quy tắc cột cuối là đề xuất ánh xạ, chưa phải adapter đã chạy.

| Hazard | Tín hiệu có thể biết thật | Ánh xạ và phần phải giữ chưa xác minh |
|---|---|---|
| `PASSWORD_INPUT` | Android15 bảo vệ một số trường mật khẩu; biết input của chính app. [Bảo vệ][protection] | **U**. Không kiểm được mọi input của app nguồn; `UNKNOWN`, biết đang nhập mật khẩu thì `BLOCKED`. |
| `KEYBOARD` | Insets IME của window mình. [Insets][insets] | **U**. Không chứng minh bàn phím vắng mặt ở nguồn; `UNKNOWN` nếu chưa có bằng chứng đúng nguồn. |
| `FLAG_SECURE` | Biết flags window mình; OS loại nội dung được bảo vệ. [Flags][secure] | **U**. Không có callback secure của window nguồn; `UNKNOWN`, không dùng ảnh đen để suy CLEAR. |
| `OVERLAY` | Biết overlay của mình; touch obscured trong window nhận sự kiện. [Touch][touch] | **U**. Không có inventory đầy đủ; `UNKNOWN`, lớp nổi đã biết thì `BLOCKED`. |
| `NOTIFICATION` | System notification bị loại khi thực sự app-sharing. [Sharing][sharing] | **U**. Mode chưa có binding; không bao trùm banner trong app. Không suy CLEAR từ không thấy notification. |
| `DEVICE_LOCKED` | `isDeviceLocked()` API22 theo user của Context; `isKeyguardLocked()` API16 báo keyguard đang hiện. [Keyguard][lock] | **P**. Giá trị true dùng chặn; false mới là bằng chứng hẹp tại lúc đọc, phải xét đúng user/profile và kiểm lại. Không dùng `isDeviceSecure()` thay trạng thái khóa hiện tại. |
| `SOURCE_HIDDEN` | Visibility false = ẩn hết; true = còn thấy một phần. [Callback][callback] | **P**. False `BLOCKED`; chưa có callback đúng epoch `UNKNOWN`. True chỉ hỗ trợ “không ẩn hoàn toàn”, không CLEAR overlay. |
| `PROJECTION_REVOKED` | `onStop()` terminal; lỗi tạo/dừng display và trạng thái app quản lý. [Callback][callback] | **P**. Stop `BLOCKED`, bỏ toàn bộ ảnh thế hệ đó. Trạng thái active cục bộ không bảo đảm chưa có sự kiện dừng đang chờ dispatch. |
| `INVALID_CAPTURE` | Lỗi pipeline, pause/stop, null buffer, sai kích thước/format/decode hoặc bằng chứng thời gian thiếu. [VD callback][vdcallback], [Image][image] | **P**. Lỗi rõ thì chặn; chưa đủ dữ liệu `UNKNOWN`. Buffer hợp lệ/SHA đúng chỉ xác minh byte cục bộ, không xác minh nguồn/an toàn. |
| `LOGIN` | Không có bộ phân loại màn đăng nhập trong các API projection trên. | **U**. `UNKNOWN`; tự biết app mình đang đăng nhập thì `BLOCKED`, không suy app khác an toàn. |
| `OTP` | Android15 có bảo vệ dựa trên OTP nhận diện trong thông báo. [Bảo vệ][protection] | **U**. Không bao trùm mọi OTP trong pixels; `UNKNOWN`, không dùng vắng thông báo làm CLEAR. |
| `PAYMENT` | App nguồn có thể tự đánh dấu vùng nhạy cảm, không có payment detector cho consumer. [View API35][viewdiff] | **U**. `UNKNOWN`; nội dung thanh toán đã biết thì `BLOCKED`. |
| `BANKING` | Có thể có denylist chính sách, nhưng thiếu binding package nguồn. | **U**. Không tự gán packageClass GENERAL vì có allowlist; `UNKNOWN`, ngân hàng đã biết thì `BLOCKED`. |
| `PRIVATE_NOTE` | Biết màn ghi chú do app mình quản lý; không có metadata ngữ nghĩa app khác. | **U**. `UNKNOWN`; màn ghi chú riêng đã biết thì `BLOCKED`. |
| `API_KEY` | Biết màn key của chính mình; projection không xuất semantic field. | **U**. `UNKNOWN`; có key đã biết thì `BLOCKED`, không OCR/regex rồi suy đã quét hết. |
| `USER_PRIVATE` | Người dùng/app nguồn có thể chủ động đánh dấu riêng tư qua một cơ chế hợp tác mới. | **U**. Pipeline hiện tại không có cơ chế đó; `UNKNOWN`. Không đánh dấu không đồng nghĩa công khai. |

Các hàng semantic không có API riêng là **kết luận phân tích bề mặt API**, không phải Android cam kết nhận diện/chặn các loại đó. O1 thiếu bất kỳ CLEAR nào vẫn đóng; kể cả bốn hàng P có bằng chứng tốt hơn thì origin, scope, package/window và inventory vẫn thiếu.

## Binding ảnh, đồng hồ và khoảng trống mã capture hiện có

`Image.getTimestamp()` dùng nanosecond nhưng ý nghĩa/timebase tùy nguồn; tài liệu không cho phép mặc nhiên so với `SystemClock.elapsedRealtime()` của mọi nguồn. Cần contract/alignment được kiểm chứng trước khi tính tuổi ảnh ≤2000ms. Timestamp sau nhận ảnh hoặc encode JPEG không chứng minh ảnh vừa được chụp; buffer có thể đã nằm trong hàng đợi. [Image timestamp][image]

Một adapter tương lai có thể tự quản lý epoch/seq, hash JPEG, kích thước và vòng đời Surface. Các giá trị đó chỉ chứng minh pipeline giữ cùng byte; không tạo ra package/window, `windowsComplete`, phân loại GENERAL hay kết quả 16 detector. `inspectedMonoMs` không được gán “bây giờ” cho detector chưa hề kiểm. Callback và frame không có snapshot chung do API cung cấp; vẫn phải giải quyết thay nguồn/dừng/ẩn giữa lúc kiểm và dùng.

Đối chiếu nguồn ở nền main đã ghim, không sửa:

- [MainActivity.kt][localmain]: dùng `createConfigForUserChoice()`; lời nhắc người dùng chọn một app không thay bằng chứng máy đọc được.
- [ChupManHinhService.kt][localcapture]: `noiDungHien` khởi tạo true, nhận resize/visibility/stop; `KhungChup` lấy elapsedRealtime sau copy/encode, và `khungHienTai()` có thể trả ảnh cache khi không có frame mới.
- Vì vậy không lấy trạng thái mặc định true làm callback đầu, không coi mốc encode là capture time, không tái sử dụng ảnh cache làm bằng chứng nguồn O1. Đây là khoảng trống nếu nối O2, không phải sửa hành vi A3 trong lượt nghiên cứu.

## Hướng tiếp theo và bằng chứng còn thiếu

Giữ O2 tắt và runtime origin UNVERIFIED. Có thể làm thiết kế/test fixture cho invalidation/lifecycle độc lập, nhưng không có adapter live đạt nguyên contract O1 cho app bất kỳ từ API công khai34/35 đã khảo sát. Muốn đi tiếp cần thiết kế nguồn tin cậy mới (ví dụ app fixture hợp tác, binding và inventory được chứng minh); đề xuất này không tự đổi contract hoặc nâng runtime thành fixture.

Checklist đề xuất cho lượt A06 sau này, **UNRUN**, chỉ dữ liệu giả: ghi build/QPR; thử picker app/display; resize/xoay/che một phần/che hết/stop/khóa; thử secure window/IME/notification/overlay do fixture kiểm soát; đo frame age/timebase và sự kiện đến muộn. Kiểm thiết bị giúp phát hiện hành vi OEM, không tạo một getter package/window hay detector toàn cục còn thiếu trong SDK. Không thử bằng nội dung cá nhân.

## Cách đối chiếu và giới hạn bằng chứng

Đã liệt kê bề mặt SDK35 bằng lệnh đọc stub sau, không chạy Android:

```sh
/home/duckcy/Android/jdk-21/bin/javap \
  -classpath /home/duckcy/Android/Sdk/platforms/android-35/android.jar \
  android.media.projection.MediaProjection \
  android.media.projection.MediaProjectionManager \
  android.media.projection.MediaProjectionConfig \
  'android.media.projection.MediaProjection$Callback'
```

Kết quả: projection có createVirtualDisplay/register/unregister/stop; manager có hai overload tạo intent và getMediaProjection; config có hai factory nói trên, không getter danh tính; callback có ba sự kiện đã liệt kê. Đây là đối chiếu SDK35 cục bộ, không xác nhận firmware A06. SDK34 tham chiếu theo nhãn Added in API trên tài liệu; chưa liệt kê jar34 riêng.

Kiểm tài liệu: đủ16 enum hazard so với O1 pin; đường dẫn tương đối tồn tại; nguồn web đều Android Developers chính thức; `git diff --check`. Không chạy JVM/Gradle/adb/thiết bị trong nhiệm vụ này. Kết quả nghiên cứu không phải chứng nhận adapter hoặc an toàn runtime.

[projection]: https://developer.android.com/reference/android/media/projection/MediaProjection
[manager]: https://developer.android.com/reference/android/media/projection/MediaProjectionManager
[config]: https://developer.android.com/reference/android/media/projection/MediaProjectionConfig
[sharing]: https://developer.android.com/about/versions/14/features/app-screen-sharing
[callback]: https://developer.android.com/reference/android/media/projection/MediaProjection.Callback
[guide]: https://developer.android.com/media/grow/media-projection
[virtual]: https://developer.android.com/reference/android/hardware/display/VirtualDisplay#getDisplay()
[vdcallback]: https://developer.android.com/reference/android/hardware/display/VirtualDisplay.Callback
[protection]: https://developer.android.com/about/versions/15/behavior-changes-all#screen-share-protections
[secure]: https://developer.android.com/reference/android/view/WindowManager.LayoutParams#FLAG_SECURE
[viewdiff]: https://developer.android.com/sdk/api_diff/35-incr/changes/android.view.View
[recording]: https://developer.android.com/reference/android/view/WindowManager
[lock]: https://developer.android.com/reference/android/app/KeyguardManager#isDeviceLocked()
[image]: https://developer.android.com/reference/android/media/Image#getTimestamp()
[insets]: https://developer.android.com/reference/android/view/WindowInsets#isVisible(int)
[touch]: https://developer.android.com/reference/android/view/MotionEvent#FLAG_WINDOW_IS_OBSCURED
[tasks]: https://developer.android.com/reference/android/app/ActivityManager#getRunningTasks(int)
[localmain]: ../../android/app/src/main/java/vn/live/assistant/MainActivity.kt
[localcapture]: ../../android/app/src/main/java/vn/live/assistant/chup/ChupManHinhService.kt
