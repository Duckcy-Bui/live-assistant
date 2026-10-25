# Rà trợ năng Android — nguồn/offline

Phạm vi main `fe76486e` (đã gộp M3/E-01/M4): MainActivity, Cài đặt (kể hộp xóa key dùng chung), Ghi chú M3/E-01 và form M4 tự viết. Nhánh a11y rebase lên main sau khi phát hiện M4 đã gộp, không cherry-pick ứng viên M4. Xử lý conflict giữ nguồn M4/nhãn Tự ghi/cổng20/xác nhận, chỉ áp layout/semantics. Các thay đổi không đổi callback/luồng/GO/tiền/copy. Nhãn hiện có đủ để sửa nguồn, chưa cần câu mới PO.

- Nút có chữ dùng Text làm nhãn semantics, không thêm contentDescription trùng để TalkBack đọc hai lần. Không có nút chỉ icon ở ba màn. Dot trạng thái trang trí kèm nhãn chữ. Nhóm radio hồ sơ có selectableGroup; chỉ cả hàng là focus/action, radio con bỏ semantics trùng. Công tắc Ghi chú gắn caption sẵn có cho cả hàng toggleable Role.Switch; visual Switch không có action/focus riêng. Callback/giá trị/điều kiện bật tắt giữ nguyên.
- Bounds nút chính/phụ >=48dp theo chiều cao, nút dialog/Ghi chú >=48dp cả hai chiều; text field >=56dp. Radio row >=48dp; nút View khung nổi đổi min44→48dp (cử chỉ kéo giữ nguyên). Không height cố định/maxLines/ellipsis để cắt chữ. Đầu trang chính xếp dọc để tiêu đề và trạng thái không ép ngang khi chữ lớn; nội dung dài/dialog có cuộn, trường note full width; safeDrawing/IME padding giữ nội dung trong viewport. Không clamp fontScale hoặc đặt lại mật độ.
- Thứ tự đọc giữ thứ tự composition từ trên xuống: title/status → cài đặt → phiên/nghe/nhìn…; Cài đặt: title → hồ sơ → trần → giọng → key; Ghi chú: title → giải thích → hồ sơ → công tắc → danh sách/form → thao tác. Heading dùng chữ hiện hành; root traversal group. Chỉ thông báo trạng thái thao tác dùng liveRegion polite, không tự đọc nội dung note mới hoặc thêm mô tả ảnh/giọng.
- Chữ nút chính cũ E8EAED trên2F8F84 chỉ3,2367:1; nay101214 đạt4,8121:1. Viền nút68717D trên15181B đạt3,604:1 (viền cũ2A2F35 chỉ khoảng1,3). Không thay màu/trạng thái/luồng báo tiền. Unit kiểm công thức luminance/contrast đục bằng đen-trắng21, đối xứng, các cặp màu sản phẩm >=4,5 và viền >=3. Disabled/alpha/system theme không được giả là đã đo đạt bởi các con số này.

## Kiểm từ archive

Archive gồm android+profiles, tại android:

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 clean :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 --init-script tools/a11y-only.init.gradle :app:lintDebug
```

Lượt thứ hai chọn bốn check lint accessibility có sẵn: ContentDescription, LabelFor, ClickableViewAccessibility, KeyboardInaccessibleWidget; report riêng lint-a11y.xml/txt. Lượt này vẫn có ba cảnh báo ClickableViewAccessibility ở hai TextView kéo khung nổi: thiếu performClick/override khi onTouch. Đây là vùng kéo không có hành động click; không thêm click giả hoặc sửa cử chỉ trong lượt không đổi luồng. Cần kiểm riêng thao tác kéo với TalkBack trước khi đổi gesture. Lint tĩnh có giới hạn với Compose, không phải kiểm TalkBack/contrast/target bounds/render tự động trên máy. Unit chỉ kiểm palette thật với ngưỡng thiết kế, không dựng UI Android.

## Thiết bị chưa chạy

TalkBack focus thực, duplicate utterance, thao tác radio/switch/nút/hộp; fontScale2,0 ở360dp/landscape/IME, ngắt dòng và cuộn đến hành động cuối; target48dp thực, tương phản render/pressed/disabled/high-contrast/system bars; bảo vệ note/recents/FLAG_SECURE: **UNRUN trên A06**. Không ghi là chữ200% đã không vỡ hoặc trợ năng đã nghiệm thu khi mới source/JVM/lint/package. Không API/key/adb/GPU/CPUhog/cài, không mở cờ memory hay GO. Các kiểm thiết bị chỉ thực hiện khi lead giao slot riêng.
