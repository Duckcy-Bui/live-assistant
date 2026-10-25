# Android a11y — bằng chứng nguồn/offline

Nguồn `bfc712cb9e735cfc4888d6ab3daa1ac4cf9e0cae`, nhánh `la-android-a11y`, nền main `fe76486e443fbd4a3daaf41e0f88304d2a0bcd88` đã có M2/M3/E-01/M4. Rebase các commit a11y của mình lên main, không pick tay ứng viên M3/M4. Không gộp main khi freeze Q11.

## Thay đổi

- Màn chính: chữ nút chính tương phản 3,2367→4,8121:1, viền nút ≥3:1; tiêu đề/trạng thái xếp dọc, heading/traversal group, inset/IME và cuộn hộp thoại.
- Cài đặt: nhóm chọn hồ sơ có vai trò radio, nhãn cả hàng và một điểm focus; hàng ≥48dp, heading và thông báo thao tác polite. Hộp xoá key cuộn, nút ≥48dp.
- Ghi chú M3/M4: công tắc có nhãn cả hàng và Role.Switch, bỏ semantics trùng của con; nút ≥48dp, trường ≥56dp/full width, heading, inset/IME, hộp xác nhận cuộn. Giữ giới hạn20, xác nhận, token, nguồn Tự ghi và điều kiện cờ của main.
- Khung nổi: nút native minHeight44→48/minWidth48; không đổi cử chỉ kéo.
- Không thêm copy. Nhãn chữ hiện có làm semantics; không thêm contentDescription trùng. So nguồn năm file UI: literal strings và31 thân handler đặt tên không đổi sau bỏ whitespace/comment (switch đổi tên tham số callback, cùng thân). `source-check.json` là đối chiếu lexical có phạm vi, không phải chứng minh mọi hành vi bằng AST/runtime.

## Kiểm

Từ `git archive` chỉ android+profiles tại `/tmp/la-frontend-a11y-bfc712cb`;9 file thay đổi khớp byte nguồn, manifest gốc không đổi. Lệnh đầy đủ trong `android/tools/TRO-NANG.md`, log kèm gzip.

- Clean assembleDebug + toàn bộ JVM + lintDebug: **SUCCESS72s;448 test/61 suite,0 failure/error/skip**. Có4 test contrast mới, kiểm các cặp màu thật và tham chiếu công thức; không dựng UI.
- Lint toàn app: **0error/9warning/1information**. Lint riêng4check accessibility qua init script: **SUCCESS24s;0error/3warning**. Bản lint đầy đủ được tái xuất52s vì task copy report của môi trường ghi đè tên mặc định sau lượt lint riêng; hai bộ XML cuối được lưu tách. Ba warning ClickableViewAccessibility ở KhungNoi:69/76 (TextView kéo dùng onTouch, thiếu performClick/override), đã tồn tại ở nền; chưa đổi gesture/cài click giả. Không tuyên bố lint sạch cảnh báo hay app đã đạt trợ năng.
- APK `9cc640b0884bf7066c3eb76da2315e2488a4f4a53dcce07fb1099d13334501f4`,23.966.710byte; đường dẫn trong validation.json. DEX có MauTroNang.7 quyền Android sản phẩm không đổi; permission receiver nội bộ do thư viện sinh giữ nguyên. Không cài thiết bị.
- Archive tar SHA `3606d73be691ed4ddeb651ac7bf1f54670be599c94a27a39e5d6ef04e5aa0688`. SHA256SUMS ghim toàn bộ artifact trong thư mục, trừ chính manifest checksum.

## Giới hạn

**UNRUN**: TalkBack thứ tự/focus/action thực, render chữ200% ở360dp/landscape/IME, kích thước chạm thực, tương phản render/pressed/disabled/highcontrast, privacy/recents/FLAG_SECURE/A06. Layout nguồn tạo điều kiện co giãn/cuộn, không được suy đã không vỡ từ JVM/lint. Cần slot thiết bị riêng theo lead.

APK này theo nềnfe764, **chưa chứa pin schema2/timestamp11820f87**; không tự ghép lane pin vào APK a11y. Pin11820f87+evidence8b503a16 và review PC pin ee616d31 đã báo riêng lead/voice.

Không API/key/adb/GPU/CPUhog/cài/runtime, không đổi GO/tiền/copy, không bật cờ theo L-67. Chờ QA/PO review trên nhánh; không yêu cầu gộp trong freeze.
